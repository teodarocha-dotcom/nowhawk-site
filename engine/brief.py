"""NowHawk Morning Brief.

One short e-mail per sector, every working day at 07:00 (Brasília), for the
readers who said yes. The robot:

  1. gathers the headlines the radar showed in the last 24 hours (from the
     history of data/radar.json, so nothing new is stored);
  2. asks Claude to pick 3 to 5 signals per sector and write one line on why
     each matters, using only those headlines;
  3. adds the numbers of the day and the Focus survey straight from the data;
  4. schedules one Resend Broadcast per sector, to the readers of that sector.

Usage:
  python3 engine/brief.py build     write one version per sector to brief_out/ (no e-mail)
  python3 engine/brief.py preview   build and e-mail every version to BRIEF_TEST_TO
  python3 engine/brief.py send      build and schedule the broadcasts (only when enabled)
  python3 engine/brief.py due       exit 0 when today's brief is due now (radar chain)
  python3 engine/brief.py list      print the candidate headlines

Environment: ANTHROPIC_API_KEY, RESEND_API_KEY, BRIEF_TEST_TO, BRIEF_SECTORS
(comma list of slugs), BRIEF_MOCK (JSON with ready answers, for tests),
BRIEF_STATE (state file to read in `due`). Standard library only.
"""
import html
import json
import os
import re
import unicodedata
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
    BRT = ZoneInfo('America/Sao_Paulo')
except Exception:  # pragma: no cover
    BRT = timezone(timedelta(hours=-3))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RADAR = os.path.join(ROOT, 'data', 'radar.json')
CONFIG = os.path.join(ROOT, 'data', 'brief-config.json')
STATE = os.path.join(ROOT, 'data', 'brief-state.json')
OUT = os.path.join(ROOT, 'brief_out')
ARCHIVE = os.path.join(ROOT, 'data', 'briefs')  # text of each edition, for the site's sample pages
KEEP_DAYS = 800  # each edition becomes a permanent public page the day after it is sent
SITE = 'https://nowhawk.com'

# slug, name, short name for the subject, what the sector watches
SECTORS = [
    ('varejo', 'Varejo e consumo', 'Varejo',
     'consumo e renda das famílias, crédito ao consumidor, inflação de alimentos e serviços, emprego, juros, câmbio e '
     'importados, tarifas e comércio exterior, comércio eletrônico, impostos sobre consumo'),
    ('financas', 'Serviços financeiros', 'Finanças',
     'juros e decisões de bancos centrais, câmbio, inflação, contas públicas e dívida, crédito e inadimplência, '
     'regulação financeira, mercados de capitais, fusões e aquisições, risco país'),
    ('tecnologia', 'Tecnologia', 'Tecnologia',
     'inteligência artificial, chips e cadeias de suprimento, regulação de plataformas e dados, data centers e energia, '
     'investimentos em tecnologia, cibersegurança, disputas comerciais entre Estados Unidos e China'),
    ('energia', 'Energia e clima', 'Energia',
     'petróleo e gás, eletricidade e tarifas, renováveis, mineração, mudança climática e eventos extremos, '
     'acordos e metas climáticas, regulação ambiental, geopolítica de produtores de energia'),
    ('saude', 'Saúde e farma', 'Saúde',
     'sistema de saúde e SUS, planos de saúde, regulação de medicamentos, epidemias e vacinas, indústria farmacêutica, '
     'pesquisa médica, gastos públicos com saúde'),
    ('midia', 'Mídia e entretenimento', 'Mídia',
     'plataformas digitais e redes sociais, publicidade, regulação de conteúdo e de inteligência artificial, '
     'direitos autorais, imprensa e liberdade de expressão, streaming, eleições e desinformação'),
    ('industria', 'Indústria e logística', 'Indústria',
     'produção industrial, tarifas e comércio exterior, cadeias de suprimento, frete, portos e rotas marítimas, '
     'commodities e insumos, câmbio, infraestrutura, conflitos que afetam rotas'),
    ('agro', 'Agronegócio', 'Agro',
     'safra e clima no campo, preços de grãos, carnes, café, açúcar e etanol, exportações e acordos comerciais, câmbio, '
     'crédito rural e Plano Safra, juros, insumos e fertilizantes, frete e logística, regras ambientais e rastreabilidade, '
     'sanidade animal e vegetal, terras e biocombustíveis'),
    ('publico', 'Setor público', 'Setor público',
     'decisões do governo federal, Congresso e Judiciário, contas públicas e impostos, eleições, política externa, '
     'segurança pública, decisões de outros governos que afetam o Brasil'),
]
SECTOR = {s[0]: s for s in SECTORS}

WEEKDAYS = ['segunda-feira', 'terça-feira', 'quarta-feira', 'quinta-feira', 'sexta-feira', 'sábado', 'domingo']
MONTHS = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro',
          'novembro', 'dezembro']

DEFAULT_CONFIG = {
    'enabled': False,
    'from': 'NowHawk Morning Brief <brief@nowhawk.com>',
    'send_at': '07:00',
    'window': ['06:15', '09:30'],
    'model': 'claude-sonnet-5-5',
    'domain': {'name': 'nowhawk.com', 'region': 'sa-east-1', 'id': None, 'verified': False},
    'segment_id': None,
    'trial_segment_id': None,  # the free week (Semana grátis)
    'topics': {s[0]: None for s in SECTORS},
    'skip_dates': [],
    'destaque': False,  # extra block at the top of the e-mail: off until it is approved
}


# ---------------------------------------------------------------- small helpers
def now_brt():
    forced = os.environ.get('BRIEF_NOW')  # tests only, e.g. 2026-12-21T06:30
    if forced:
        return datetime.fromisoformat(forced).replace(tzinfo=BRT)
    return datetime.now(BRT)


def load(path, default):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(path, data):
    if path == CONFIG:  # the reply address comes from a secret and must never reach the public repository
        data = {k: v for k, v in data.items() if k != 'reply_to'}
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write('\n')


def config():
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    for k, v in load(CONFIG, {}).items():
        cfg[k] = v
    # replies go to the team's inbox, kept in a secret so the address is not published in the repository
    # replies go to the public contact address when there is one, else to the inbox kept in a secret
    cfg['reply_to'] = (cfg.get('reply_to_public') or os.environ.get('BRIEF_REPLY_TO', '').strip()
                       or os.environ.get('BRIEF_TEST_TO', '').strip() or None)
    return cfg


def num(v, d=2):
    return f'{v:,.{d}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


def long_date(d):
    return f'{WEEKDAYS[d.weekday()]}, {d.day} de {MONTHS[d.month - 1]}'


def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    month = (h + m - 7 * n + 114) // 31
    return date(y, month, (h + m - 7 * n + 114) % 31 + 1)


def no_send_days(y):
    """National holidays, Carnival and the two year-end eves: few people read e-mail."""
    e = easter(y)
    fixed = ['01-01', '04-21', '05-01', '09-07', '10-12', '11-02', '11-15', '11-20', '12-24', '12-25', '12-31']
    days = {date.fromisoformat(f'{y}-{md}') for md in fixed}
    days |= {e - timedelta(days=48), e - timedelta(days=47), e - timedelta(days=2), e + timedelta(days=60)}
    return days


def working_day(d, cfg):
    return d.weekday() < 5 and d not in no_send_days(d.year) and d.isoformat() not in cfg.get('skip_dates', [])


# ---------------------------------------------------------------- the day's material
def history_pool(hours=26):
    """Every headline the radar showed in the last hours, from the git history of radar.json."""
    try:
        shas = subprocess.run(['git', '-C', ROOT, 'log', f'--since={hours} hours ago', '--format=%H', '--',
                               'data/radar.json'], capture_output=True, text=True, timeout=60).stdout.split()
    except Exception:
        shas = []
    snapshots = []
    for sha in shas[:200]:
        try:
            raw = subprocess.run(['git', '-C', ROOT, 'show', f'{sha}:data/radar.json'], capture_output=True,
                                 text=True, timeout=30).stdout
            snapshots.append(json.loads(raw))
        except Exception:
            continue
    snapshots.append(load(RADAR, {}))
    by = {}
    for snap in snapshots:
        for sec in ('brasil', 'agro', 'brasil_no_mundo', 'mundo'):
            for it in snap.get(sec) or []:
                if it.get('url') and it.get('title') and it['url'] not in by:
                    by[it['url']] = dict(it, region=sec if sec in ('brasil', 'agro') else 'mundo')
    return list(by.values())


def candidates(now, max_world=110):
    since = (now - timedelta(hours=24)).astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    pool = [it for it in history_pool() if it.get('time', '') >= since]
    pool.sort(key=lambda x: x['time'], reverse=True)
    br = [it for it in pool if it['region'] == 'brasil'][:80]
    agro, per_agro = [], {}  # farm and agribusiness press, at most 20 per outlet and 40 in all
    for it in pool:
        if it['region'] != 'agro' or per_agro.get(it['source'], 0) >= 20:
            continue
        per_agro[it['source']] = per_agro.get(it['source'], 0) + 1
        agro.append(it)
        if len(agro) >= 40:
            break
    world, per = [], {}
    for it in pool:
        if it['region'] != 'mundo':
            continue
        if per.get(it['source'], 0) >= 18:
            continue
        per[it['source']] = per.get(it['source'], 0) + 1
        world.append(it)
        if len(world) >= max_world:
            break
    items = []
    for i, it in enumerate(br, 1):
        items.append(dict(it, id=f'B{i}'))
    for i, it in enumerate(agro, 1):
        items.append(dict(it, id=f'A{i}'))
    for i, it in enumerate(world, 1):
        items.append(dict(it, id=f'M{i}'))
    return items


def numbers(radar):
    ind = radar.get('indicadores') or {}
    rows = []
    s = ind.get('selic')
    if s:
        rows.append(('Selic', f'{num(s["value"])}%', f'ao ano · {s.get("date", "")[:5]}, Banco Central'))
    d = ind.get('dolar')
    if d:
        rows.append(('Dólar', f'R$ {num(d["value"])}', f'{d.get("date", "")[:5]}, Banco Central'))
    p = ind.get('ipca12')
    if p:
        ref = p.get('date', '')
        when = f'{MONTHS[int(ref[3:5]) - 1]} de {ref[6:]}' if len(ref) == 10 else ref
        rows.append(('IPCA em 12 meses', f'{num(p["value"])}%', f'{when}, IBGE'))
    return rows


def focus(radar):
    e = radar.get('expectativas') or {}
    years, an = e.get('years') or [], e.get('anuais') or {}
    if not years or not an:
        return None
    y = years[0]
    spec = [('Selic', f'Selic no fim de {y}', '%'), ('IPCA', f'IPCA de {y}', '%'),
            ('Câmbio', f'Dólar no fim de {y}', 'R$'), ('PIB Total', f'PIB de {y}', '%')]
    rows = []
    for key, label, unit in spec:
        v = (an.get(key) or {}).get(y)
        if not v or v.get('m') is None:
            continue
        fmt = (lambda x: f'R$ {num(x)}') if unit == 'R$' else (lambda x: f'{num(x)}%')
        before = fmt(v['prev']) if v.get('prev') is not None else ''
        rows.append((label, fmt(v['m']), before, (v['m'] > v['prev']) - (v['m'] < v['prev']) if before else 0))
    when = e.get('date', '')
    prev = e.get('prev_date', '')
    fmt_d = (lambda s: f'{s[8:10]}/{s[5:7]}' if len(s) == 10 else s)
    return {'year': y, 'rows': rows, 'date': fmt_d(when), 'prev_date': fmt_d(prev)}


# ---------------------------------------------------------------- the writer
SYSTEM = """Você é o editor do NowHawk Morning Brief, um e-mail lido às 7h por executivos brasileiros \
(presidentes, fundadores, diretores de estratégia, marketing e comunicação).

Regras, sem exceção:
- Escreva em português do Brasil, frases curtas e diretas, sem jargão, sem exclamações e sem adjetivos de propaganda.
- Use apenas as manchetes da lista. Não invente fatos, números, nomes, datas nem desdobramentos que não estejam na manchete. \
Quando a manchete não basta para afirmar um efeito, diga o que acompanhar, em vez de afirmar.
- Escolha de 3 a 5 manchetes que mais importam hoje para empresas do setor que atuam no Brasil. Prefira fatos com \
consequência concreta (decisões, números, regras, conflitos, mercados). Não escolha duas manchetes sobre o mesmo fato. \
Ignore crimes isolados, esportes, celebridades e curiosidades.
- Antes de incluir uma manchete, pergunte: um diretor de empresa deste setor mudaria algo nesta semana por causa dela? \
Se a ligação com o setor só se explica com "pode influenciar o debate" ou algo parecido, deixe de fora. \
Com poucas manchetes do setor, entregue só 3 sinais: um brief curto é melhor que um com assunto fora do setor.
- Peso de 1 a 5: 5 muda decisões desta semana; 3 merece atenção; 1 é contexto.
- Título: se a manchete está em português, copie exatamente. Se está em outra língua, traduza fiel e curta (até 14 palavras), \
sem acrescentar nada.
- Por que importa: até 25 palavras, sobre o efeito para empresas do setor no Brasil. Não repita o título e não comente a própria manchete (nada de "a manchete não diz"): diga o efeito ou o que acompanhar.
- Abertura: uma frase de até 30 palavras com o que mais importa hoje para o setor. Fale só dos sinais que você \
escolheu: nunca cite fato, lugar, empresa ou pessoa que não esteja neles.
- Nunca recomende comprar, vender ou investir em ativos, nem dê conselho jurídico, médico ou financeiro pessoal.
- Não diga que é uma inteligência artificial."""

SCHEMA = {  # structured output: Claude answers with JSON in this shape
    'type': 'object',
    'properties': {
        'abertura': {'type': 'string', 'description': 'Uma frase, até 30 palavras.'},
        'sinais': {
            'type': 'array',
            'description': 'De 3 a 5 sinais, do mais ao menos importante.',
            'items': {
                'type': 'object',
                'properties': {
                    'id': {'type': 'string', 'description': 'O código da manchete, por exemplo B3 ou M12.'},
                    'peso': {'type': 'integer', 'description': 'De 1 a 5.'},
                    'titulo': {'type': 'string'},
                    'por_que': {'type': 'string', 'description': 'Até 25 palavras.'},
                },
                'required': ['id', 'peso', 'titulo', 'por_que'],
                'additionalProperties': False,
            },
        },
    },
    'required': ['abertura', 'sinais'],
    'additionalProperties': False,
}

ADVICE = re.compile(r'\b(compre|comprem|venda|vendam|recomendamos|recomendo|invista|invistam|aposte|apostem)\b', re.I)
# "venda" is also a noun ("a venda da safra"): after an article or preposition it is not advice
NOUN_BEFORE = {'a', 'à', 'as', 'da', 'das', 'na', 'nas', 'de', 'pela', 'pelas', 'para', 'uma', 'sua', 'suas', 'em',
               'com', 'sem', 'cada', 'primeira', 'nova', 'própria', 'à', 'prévia', 'ponto'}


def advises(text):
    for m in ADVICE.finditer(text):
        if m.group(1).lower() == 'venda':
            before = re.findall(r'[\wÀ-ÿ]+', text[:m.start()].lower())
            if before and before[-1] in NOUN_BEFORE:
                continue
        return True
    return False


# the optional block at the top of the e-mail: every text comes from outside, never from this repository
FEATURED_MAX = {'rotulo': 40, 'nota': 140, 'aviso': 60, 'titulo': 120, 'fato': 340, 'leitura': 340, 'fonte': 90, 'url': 400}
OF_SECTOR = {'varejo': 'do varejo', 'financas': 'de finanças', 'tecnologia': 'de tecnologia', 'energia': 'de energia',
             'saude': 'de saúde', 'midia': 'de mídia', 'industria': 'da indústria', 'agro': 'do agro',
             'publico': 'do setor público'}


def featured(cfg, sector, today):
    """Today's extra block for one sector, or None. A bad entry is dropped and the brief goes out as usual.

    Needs both `destaque: true` in the settings and BRIEF_DESTAQUES (JSON: date -> sector -> texts) in the environment.
    """
    raw = os.environ.get('BRIEF_DESTAQUES', '').strip()
    if cfg.get('destaque') is not True or not raw:
        return None
    try:
        d = json.loads(raw)[today.isoformat()][sector[0]]
        d = {k: ' '.join(d[k].split()) for k in FEATURED_MAX}
    except KeyError:
        return None  # nothing for this sector today
    except (ValueError, TypeError, AttributeError):
        print(f'{sector[0]}: destaque ilegível, fica de fora', file=sys.stderr)
        return None
    texts = ' '.join(d[k] for k in FEATURED_MAX if k != 'url')
    if (any(not d[k] or len(d[k]) > n for k, n in FEATURED_MAX.items()) or not re.match(r'https://[^\s"<>]+$', d['url'])
            or advises(texts) or re.search('[!\u2014\u2013]', texts)):
        print(f'{sector[0]}: destaque fora das regras, fica de fora', file=sys.stderr)
        return None
    return d


def prompt(sector, items, nums, fx, today):
    slug, name, _, watch = sector
    lines = [f'Setor: {name}', f'O setor acompanha: {watch}.', f'Data do brief: {long_date(today)}.', '']
    if nums:
        lines.append('Números do dia (só para contexto, não repita): ' +
                     '; '.join(f'{a} {b}' for a, b, _ in nums) + '.')
    if fx and fx['rows']:
        lines.append(f'Boletim Focus de {fx["date"]} (só para contexto): ' +
                     '; '.join(f'{r[0]} {r[1]}' + (f' (antes {r[2]})' if r[2] else '') for r in fx['rows']) + '.')
    lines += ['', 'Manchetes das últimas 24 horas (código | fonte | hora UTC | manchete):']
    for it in items:
        tag = f' [{it["tag"]}]' if it.get('tag') else ''
        lines.append(f'{it["id"]} | {it["source"]}{tag} | {it["time"][5:16].replace("T", " ")} | {it["title"]}')
    lines += ['', 'Escolha de 3 a 5 sinais, só do foco do setor, e entregue o brief. A abertura fala só dos três sinais de maior peso.']
    return '\n'.join(lines)


def ask_claude(model, system, user, tries=4, schema=None):
    key = os.environ.get('ANTHROPIC_API_KEY', '').strip()
    if not key:
        raise RuntimeError('ANTHROPIC_API_KEY ausente')
    body = json.dumps({
        # Sonnet 5.5 thinks before answering (adaptive thinking); the thinking counts toward max_tokens
        'model': model, 'max_tokens': 12000, 'system': system,
        'messages': [{'role': 'user', 'content': user}],
        'output_config': {'effort': 'medium', 'format': {'type': 'json_schema', 'schema': schema or SCHEMA}},
    }).encode()
    last = None
    for attempt in range(tries):
        req = urllib.request.Request('https://api.anthropic.com/v1/messages', data=body, method='POST', headers={
            'Authorization': f'Bearer {key}', 'anthropic-version': '2026-10-21', 'content-type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                out = json.load(r)
            text = ''.join(b.get('text', '') for b in out.get('content', []) if b.get('type') == 'text')
            if not text.strip():
                raise RuntimeError(f'resposta sem o brief ({out.get("stop_reason")})')
            return json.loads(text), out.get('usage', {})
        except urllib.error.HTTPError as e:
            last = f'HTTP {e.code}: {e.read()[:300].decode("utf-8", "replace")}'
            if e.code not in (408, 409, 429, 500, 502, 503, 504, 529):
                break
        except (urllib.error.URLError, TimeoutError, ValueError, RuntimeError) as e:
            last = str(e)
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f'Claude: {last}')


OPENING_OK = {'brasil', 'selic', 'ipca', 'copom', 'focus', 'pib', 'banco', 'central', 'dolar'}
# Brazilian regions, states and biomes: an opening may sum up "Mato Grosso do Sul" as "Centro-Oeste"
OPENING_OK |= set('''norte nordeste sul sudeste centro oeste acre alagoas amapa amazonas bahia ceara distrito federal
espirito santo goias maranhao mato grosso minas gerais para paraiba parana pernambuco piaui rio janeiro grande do da
rondonia roraima catarina sao paulo sergipe tocantins matopiba amazonia cerrado pantanal caatinga'''.split())


def plain(w):
    return unicodedata.normalize('NFKD', w).encode('ascii', 'ignore').decode().lower()


def opening_strays(answer, items):
    """Names (capitalised words mid-sentence) in the opening that appear in none of the chosen signals."""
    by = {it['id']: it for it in items}
    known = set(OPENING_OK)
    for s in answer.get('sinais') or []:
        src = by.get(s.get('id'), {})
        for t in (s.get('titulo', ''), s.get('por_que', ''), src.get('title', ''), src.get('source', '')):
            known.update(plain(w) for w in re.findall(r'[\wÀ-ÿ]+', t))
    out, first = [], True
    for m in re.finditer(r'[\wÀ-ÿ]+|[.!?:;]', answer.get('abertura') or ''):
        w = m.group()
        if w in '.!?:;':
            first = True
            continue
        if not first and w[0].isupper() and not w.isdigit() and plain(w) not in known:
            out.append(w)
        first = False
    return out


EN_WORDS = {'the', 'of', 'and', 'as', 'will', 'with', 'for', 'says', 'after', 'over', 'from', 'to', 'in', 'on', 'through', 'amid', 'is', 'are'}
PT_WORDS = {'o', 'os', 'um', 'uma', 'de', 'do', 'da', 'dos', 'das', 'em', 'no', 'na', 'nos', 'nas', 'para', 'por', 'com', 'que', 'e', 'ao', 'até', 'após'}


def untranslated(title):
    """True when a headline was left in English: English function words and no Portuguese ones."""
    words = {w.lower() for w in re.findall(r'[A-Za-zÀ-ÿ]+', title or '')}
    return len(words & EN_WORDS) >= 2 and not words & PT_WORDS


def check(answer, items):
    by = {it['id']: it for it in items}
    problems = []
    sig = answer.get('sinais') or []
    if not 3 <= len(sig) <= 5:
        problems.append('escolha de 3 a 5 sinais')
    ids = [s.get('id') for s in sig]
    if len(set(ids)) != len(ids):
        problems.append('não repita códigos')
    for s in sig:
        if s.get('id') not in by:
            problems.append(f'o código {s.get("id")} não está na lista')
        if not isinstance(s.get('peso'), int) or not 1 <= s['peso'] <= 5:
            problems.append('peso deve ser de 1 a 5')
        if len((s.get('por_que') or '').split()) > 32:
            problems.append(f'"por que importa" de {s.get("id")} passou de 25 palavras')
        if not (s.get('titulo') or '').strip():
            problems.append(f'título vazio em {s.get("id")}')
        elif untranslated(s['titulo']):
            problems.append(f'o título de {s.get("id")} ficou em inglês: traduza para o português do Brasil')
    ab = answer.get('abertura') or ''
    if not ab.strip() or len(ab.split()) > 40:
        problems.append('a abertura deve ter uma frase de até 30 palavras')
    stray = opening_strays(answer, items)
    if stray:
        problems.append('a abertura cita ' + ', '.join(dict.fromkeys(stray)) + ', que não está nos sinais escolhidos: fale só deles')
    text = ab + ' ' + ' '.join(s.get('por_que', '') for s in sig)
    if advises(text):
        problems.append('não recomende comprar, vender ou investir')
    return problems


def write_sector(cfg, sector, items, nums, fx, today, mock=None):
    if mock is not None:
        answer = mock.get(sector[0])
        if not answer:
            raise RuntimeError('sem resposta simulada')
        problems = check(answer, items)
        if problems:
            raise RuntimeError('; '.join(problems))
        return answer, {}
    user = prompt(sector, items, nums, fx, today)
    answer, usage = ask_claude(cfg['model'], SYSTEM, user)
    problems = check(answer, items)
    if problems:  # one more try, telling the writer what to fix
        fix = user + '\n\nA resposta anterior tinha problemas: ' + '; '.join(problems) + '. Entregue de novo, corrigida.'
        answer, usage2 = ask_claude(cfg['model'], SYSTEM, fix)
        usage = {k: usage.get(k, 0) + usage2.get(k, 0) for k in set(usage) | set(usage2) if isinstance(usage.get(k, 0), int)}
        problems = check(answer, items)
        if problems and all(p.startswith('a abertura cita') for p in problems):
            top = sorted(answer['sinais'], key=lambda s: -s['peso'])[0]
            answer['abertura'] = 'O sinal mais forte de hoje: ' + top['titulo'].strip().rstrip('.') + '.'
            print(f'{sector[0]}: abertura trocada pela do sinal mais forte')
            problems = check(answer, items)
        if problems:
            raise RuntimeError('; '.join(problems))
    return answer, usage


# ---------------------------------------------------------------- the e-mail
def subject(sector, n, today, extra=None):
    if extra:
        return f'{extra["rotulo"]}: {extra["aviso"]}. E mais {n} sinais {OF_SECTOR[sector[0]]}'
    day = WEEKDAYS[today.weekday()].split('-')[0]
    return f'{sector[2]}: {n} sinais para {"esta" if today.weekday() < 5 else "este"} {day}'


CO, INK, MUTE, RULE, PALE, SIG = '#1534C9', '#0A0F24', '#5B6072', '#D4D0C6', '#C9D2FF', '#FF5B3A'
SANS = "'Instrument Sans',-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
SERIF = "'Instrument Serif',Georgia,'Times New Roman',serif"
FONTS = ''.join(
    "@font-face{font-family:'%s';font-style:%s;font-weight:%s;src:url(%s/assets/fonts/%s) format('woff2')}" % f
    for f in (('Instrument Serif', 'normal', '400', SITE, 'instrument-serif-400.woff2'),
              ('Instrument Serif', 'italic', '400', SITE, 'instrument-serif-400-italic.woff2'),
              ('Instrument Sans', 'normal', '400 700', SITE, 'instrument-sans-var.woff2')))
MOBILE = ('@media (max-width:480px){.px{padding-left:20px!important;padding-right:20px!important}'
          '.hero{font-size:36px!important}}')


def weight_dot(n):
    return SIG if n >= 4 else CO if n == 3 else '#9AA0B4'


EMAIL_SIGNALS = 3  # the free Morning Brief carries the three heaviest; the archive and the Termômetro keep all of them


def render(sector, answer, items, nums, fx, today, unsubscribe='{{{RESEND_UNSUBSCRIBE_URL}}}', extra=None):
    """The e-mail follows the site: cobalt opening, white sections with serif titles, dark footer."""
    by = {it['id']: it for it in items}
    sig = sorted(answer['sinais'], key=lambda s: -s['peso'])[:EMAIL_SIGNALS]
    e = html.escape
    subj = subject(sector, len(sig), today, extra)
    pre = answer['abertura'].strip()
    pad = 'padding-left:28px;padding-right:28px'

    def section(title, sub):
        return (f'<tr><td class="px" style="{pad};padding-top:40px">'
                f'<h2 style="margin:0;font:400 36px/1.05 {SERIF};color:{INK};letter-spacing:-.01em">{e(title)}</h2>'
                f'<p style="margin:8px 0 0;font:15px/1.45 {SANS};color:{MUTE}">{sub}</p>'
                f'<div style="height:1px;line-height:1px;font-size:1px;background:{INK};margin-top:18px">&nbsp;</div></td></tr>')

    def figure_rows(rows):
        out = []
        for label, value, meta in rows:
            out.append(
                f'<tr><td valign="top" style="padding:16px 0;border-bottom:1px solid {RULE}">'
                f'<div style="font:16px/1.35 {SANS};color:{INK}">{e(label)}</div>'
                f'<div style="margin-top:4px;font:13px/1.4 {SANS};color:{MUTE}">{meta}</div></td>'
                f'<td valign="top" align="right" style="padding:12px 0 16px 12px;border-bottom:1px solid {RULE};'
                f'font:400 32px/1 {SERIF};color:{CO};white-space:nowrap">{e(value)}</td></tr>')
        return (f'<tr><td class="px" style="{pad}"><table role="presentation" width="100%" cellpadding="0" '
                f'cellspacing="0">{"".join(out)}</table></td></tr>')

    signals = []
    for s in sig:
        it = by[s['id']]
        signals.append(
            f'<tr><td class="px" style="{pad}"><div style="padding:22px 0 24px;border-bottom:1px solid {RULE}">'
            f'<div style="font:14px/1.4 {SANS};color:{MUTE}"><span style="color:{weight_dot(s["peso"])};'
            f'font-size:13px">&#9679;</span>&nbsp; Peso {s["peso"]} de 5 &middot; {e(it["source"])}</div>'
            f'<a href="{e(it["url"])}" style="display:block;margin-top:8px;font:400 25px/1.15 {SERIF};color:{INK};'
            f'text-decoration:none">{e(s["titulo"].strip())}</a>'
            f'<p style="margin:12px 0 0;font:16px/1.5 {SANS};color:{INK}"><span style="font-weight:600">'
            f'Por que importa:</span> {e(s["por_que"].strip())}</p>'
            f'<p style="margin:10px 0 0;font:14px/1.4 {SANS}"><a href="{e(it["url"])}" style="color:{CO};'
            f'text-decoration:underline">Ler na fonte</a></p></div></td></tr>')

    nums_block = ''
    if nums:
        nums_block = section('Números do dia.', 'Banco Central do Brasil e IBGE') + \
            figure_rows([(a, b, e(c)) for a, b, c in nums])
    fx_block = ''
    if fx and fx['rows']:
        arrow = {1: '&#9650; ', -1: '&#9660; ', 0: ''}
        fx_block = (section('O que o mercado espera.', f'Boletim Focus de {e(fx["date"])}, do Banco Central: '
                            f'a mediana das projeções para {e(fx["year"])}')
                    + figure_rows([(r[0], r[1], (arrow[r[3]] + 'há 4 semanas: ' + e(r[2])) if r[2] else '')
                                   for r in fx['rows']])
                    + f'<tr><td class="px" style="{pad};padding-top:18px"><a href="{SITE}/expectativas/?ref=brief" '
                      f'style="font:600 16px/1.4 {SANS};color:{CO};text-decoration:underline">'
                      f'Todas as projeções do mercado</a></td></tr>')

    extra_block = ''
    if extra:
        x = {k: e(v) for k, v in extra.items()}
        extra_block = (
            f'<tr><td class="px" bgcolor="{PALE}" style="background:{PALE};{pad};padding-top:34px;padding-bottom:36px">'
            f'<h2 style="margin:0;font:400 36px/1.05 {SERIF};color:{INK};letter-spacing:-.01em">{x["rotulo"]}.</h2>'
            f'<p style="margin:8px 0 0;font:15px/1.45 {SANS};color:#3A4160">{x["nota"]}</p>'
            f'<div style="height:1px;line-height:1px;font-size:1px;background:{INK};margin-top:18px">&nbsp;</div>'
            f'<p style="margin:20px 0 0;font:400 30px/1.12 {SERIF};color:{CO}">{x["titulo"]}</p>'
            + ''.join(f'<p style="margin:14px 0 0;font:16px/1.5 {SANS};color:{INK}"><span style="font-weight:600">'
                      f'{a}</span> {b}</p>' for a, b in (('O fato:', x['fato']), ('Nossa leitura:', x['leitura'])))
            + f'<p style="margin:14px 0 0;font:14px/1.4 {SANS}"><a href="{x["url"]}" style="color:{CO};'
              f'text-decoration:underline">{x["fonte"]}</a></p></td></tr>\n')

    logo = (f'<img src="{SITE}/assets/email/nowhawk-white.png" width="%d" height="%d" alt="NowHawk" '
            f'style="display:block;border:0;font:700 19px {SANS};color:#FFFFFF">')
    intro = (f'Escolhidos para {e(sector[1].lower()) if sector[0] != "publico" else "o setor público"} entre as '
             f'manchetes das últimas 24 horas. Cada linha leva à sua fonte.')
    body = (
        '<!doctype html>\n<html lang="pt-BR"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta name="color-scheme" content="light only"><meta name="supported-color-schemes" content="light only">'
        f'<title>{e(subj)}</title><style>{FONTS}{MOBILE}</style></head>\n'
        f'<body style="margin:0;padding:0;background:{CO}">\n'
        f'<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:{CO}">{e(extra["titulo"] if extra else pre)}'
        f'{"&#8199;&#847;" * 40}</div>\n'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="{CO}" '
        f'style="background:{CO}"><tr><td align="center">\n'
        '<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:100%;max-width:600px">\n'
        # top bar: the site's logo, and the product name
        f'<tr><td class="px" style="{pad};padding-top:26px;padding-bottom:6px">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>'
        f'<td><a href="{SITE}/?ref=brief" style="text-decoration:none">{logo % (144, 28)}</a></td>'
        f'<td align="right" style="font:italic 400 20px/1 {SERIF};color:{PALE}">Morning Brief</td>'
        '</tr></table></td></tr>\n'
        # opening, like the site's hero
        f'<tr><td class="px" style="{pad};padding-top:34px;padding-bottom:40px">'
        f'<p style="margin:0;font:15px/1.45 {SANS};color:{PALE}">{e(sector[1])} &middot; {e(long_date(today))}</p>'
        f'<h1 class="hero" style="margin:12px 0 0;font:400 42px/1.04 {SERIF};color:#FFFFFF;letter-spacing:-.015em">'
        f'{e(pre)}</h1></td></tr>\n'
        # white sections, like the radar
        '<tr><td bgcolor="#FFFFFF" style="background:#FFFFFF;padding-bottom:44px">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0">\n'
        + extra_block + section('Os sinais de hoje.', intro) + ''.join(signals) + nums_block + fx_block +
        '</table></td></tr>\n'
        # reply invitation, like the site's closing call
        f'<tr><td class="px" bgcolor="{CO}" style="{pad};padding-top:40px;padding-bottom:42px">'
        f'<p style="margin:0;font:400 36px/1.05 {SERIF};color:#FFFFFF">Algo ficou de fora?</p>'
        f'<p style="margin:12px 0 0;font:16px/1.5 {SANS};color:#FFFFFF">Responda este e-mail. Lemos todas as '
        'respostas, e é com elas que o brief melhora.</p>'
        '<table role="presentation" cellpadding="0" cellspacing="0" style="margin-top:22px"><tr>'
        '<td bgcolor="#FFFFFF" style="border-radius:999px">'
        f'<a href="{SITE}/?ref=brief" style="display:inline-block;padding:14px 24px;font:600 16px/1 {SANS};'
        f'color:{CO};text-decoration:none;border-radius:999px">Ver o radar ao vivo</a></td></tr></table>'
        '</td></tr>\n'
        # footer, like the site's
        f'<tr><td class="px" bgcolor="{INK}" style="background:{INK};{pad};padding-top:32px;padding-bottom:34px">'
        + logo % (124, 24) +
        f'<p style="margin:10px 0 0;font:italic 400 20px/1.2 {SERIF};color:#FFFFFF">Saiba antes da reunião.</p>'
        f'<p style="margin:20px 0 0;font:14px/1.6 {SANS};color:{PALE}">Você recebe este e-mail porque pediu o '
        'Morning Brief do NowHawk.</p>'
        f'<p style="margin:12px 0 0;font:14px/1.9 {SANS}"><a href="{unsubscribe}" style="color:#FFFFFF;'
        'text-decoration:underline">Trocar de setor ou parar de receber</a><br>'
        f'<a href="{SITE}/privacidade/?ref=brief" style="color:#FFFFFF;text-decoration:underline">Privacidade</a></p>'
        f'<p style="margin:16px 0 0;font:13px/1.6 {SANS};color:#8F97B8">Informação e análise, não recomendação de '
        'investimento.<br>NowHawk, um produto NeuroplianceLAB.</p></td></tr>\n'
        '</table></td></tr></table>\n</body></html>')

    text = [subj, '', sector[1] + ' · ' + long_date(today), '', pre, '']
    if extra:
        text += [extra['rotulo'].upper(), extra['nota'], '', extra['titulo'], f'O fato: {extra["fato"]}',
                 f'Nossa leitura: {extra["leitura"]}', f'{extra["fonte"]}: {extra["url"]}', '']
    text += ['OS SINAIS DE HOJE', '']
    for s in sig:
        it = by[s['id']]
        text += [s['titulo'].strip(), f'Peso {s["peso"]} de 5 · {it["source"]}',
                 f'Por que importa: {s["por_que"].strip()}', f'Ler na fonte: {it["url"]}', '']
    text += ['NÚMEROS DO DIA'] + [f'- {a}: {b} ({c})' for a, b, c in nums] + ['']
    if fx and fx['rows']:
        text += [f'O QUE O MERCADO ESPERA PARA {fx["year"]} (Focus de {fx["date"]})']
        text += [f'- {r[0]}: {r[1]}' + (f' (há 4 semanas: {r[2]})' if r[2] else '') for r in fx['rows']]
        text += [f'Todas as projeções: {SITE}/expectativas/?ref=brief', '']
    text += ['Algo ficou de fora? Responda este e-mail.', '',
             f'Trocar de setor ou parar de receber: {unsubscribe}',
             'Informação e análise, não recomendação de investimento. NowHawk, um produto NeuroplianceLAB.']
    return subj, body, '\n'.join(text)


# ---------------------------------------------------------------- Resend
def resend(method, path, payload=None, tries=4):
    key = os.environ.get('RESEND_API_KEY', '').strip()
    if not key:
        raise RuntimeError('RESEND_API_KEY ausente')
    data = json.dumps(payload).encode() if payload is not None else None
    last = None
    for attempt in range(tries):
        req = urllib.request.Request('https://api.resend.com' + path, data=data, method=method, headers={
            'Authorization': f'Bearer {key}', 'Content-Type': 'application/json', 'User-Agent': 'NowHawkBrief/1.0'})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
            time.sleep(0.6)  # stay under the API rate limit
            return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            last = f'HTTP {e.code}: {e.read()[:300].decode("utf-8", "replace")}'
            if e.code not in (429, 500, 502, 503, 504):
                break
        except (urllib.error.URLError, TimeoutError) as e:
            last = str(e)
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f'Resend {method} {path}: {last}')


# ---------------------------------------------------------------- modes
def archive(today, sector, answer, items, nums, fx, kind):
    """Keep the text of one edition (headlines, why they matter, sources; no reader data) for /exemplo/ and /setores/.

    kind: 'edicao' for a real edition, 'exemplo' for a hand-made sample, which never replaces a real edition.
    Only when BRIEF_ARCHIVE=1 (set in the workflow), so local tests never write here.
    """
    if os.environ.get('BRIEF_ARCHIVE') != '1' or os.environ.get('BRIEF_MOCK'):
        return
    by = {it['id']: it for it in items}
    sig = sorted(answer['sinais'], key=lambda s: -s['peso'])
    rec = {'date': today.isoformat(), 'kind': kind, 'sector': sector[0], 'name': sector[1],
           'subject': subject(sector, len(sig), today), 'abertura': answer['abertura'].strip(),
           'sinais': [{'peso': s['peso'], 'titulo': s['titulo'].strip(), 'por_que': s['por_que'].strip(),
                       'fonte': by[s['id']].get('source', ''), 'url': by[s['id']].get('url', ''),
                       'hora': by[s['id']].get('time', '')} for s in sig],
           'numeros': [list(r) for r in nums or []], 'focus': fx or None}
    folder = os.path.join(ARCHIVE, today.isoformat())
    path = os.path.join(folder, sector[0] + '.json')
    if kind == 'exemplo' and load(path, {}).get('kind') == 'edicao':
        return
    os.makedirs(folder, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    days = sorted(d for d in os.listdir(ARCHIVE) if re.match(r'^\d{4}-\d{2}-\d{2}$', d))
    for d in days[:-KEEP_DAYS]:
        shutil.rmtree(os.path.join(ARCHIVE, d), ignore_errors=True)


def chosen_sectors():
    want = [s.strip() for s in os.environ.get('BRIEF_SECTORS', '').split(',') if s.strip()]
    return [SECTOR[s] for s in want if s in SECTOR] or SECTORS


def build(cfg, today, now, sectors, kind=None):
    radar = load(RADAR, {})
    items = candidates(now)
    if len(items) < 8:
        raise RuntimeError(f'poucas manchetes nas últimas 24 horas ({len(items)})')
    nums, fx = numbers(radar), focus(radar)
    mock = load(os.environ['BRIEF_MOCK'], {}) if os.environ.get('BRIEF_MOCK') else None
    os.makedirs(OUT, exist_ok=True)
    done, failed, usage = {}, {}, {'input_tokens': 0, 'output_tokens': 0}
    from concurrent.futures import ThreadPoolExecutor

    def one(sector):
        try:
            return sector, write_sector(cfg, sector, items, nums, fx, today, mock), None
        except Exception as e:
            return sector, None, e

    with ThreadPoolExecutor(max_workers=4) as pool:  # four sectors at a time keeps the run short
        results = list(pool.map(one, sectors))
    for sector, got, err in results:
        if err is not None:
            failed[sector[0]] = str(err)[:300]
            print(f'{sector[0]}: falhou: {err}', file=sys.stderr)
            continue
        answer, u = got
        for k in usage:
            usage[k] += u.get(k, 0) or 0
        subj, body, text = render(sector, answer, items, nums, fx, today, extra=featured(cfg, sector, today))
        done[sector[0]] = {'subject': subj, 'html': body, 'text': text, 'answer': answer}
        if kind:
            archive(today, sector, answer, items, nums, fx, kind)
        for ext, content in (('html', body), ('txt', text)):
            with open(os.path.join(OUT, f'{sector[0]}.{ext}'), 'w', encoding='utf-8') as f:
                f.write(content)
        print(f'{sector[0]}: "{subj}"')
    print(f'{len(items)} manchetes; {len(done)} versões prontas; tokens {usage}')
    return done, failed


def domain_ready(cfg):
    return bool((cfg.get('domain') or {}).get('verified'))


def mode_due(cfg):
    now = now_brt()
    state = load(os.environ.get('BRIEF_STATE') or STATE, {})
    start, end = cfg['window']
    hm = now.strftime('%H:%M')
    reasons = []
    if not cfg.get('enabled'):
        reasons.append('envio desligado')
    if not working_day(now.date(), cfg):
        reasons.append('não é dia útil')
    if not start <= hm <= end:
        reasons.append(f'fora da janela {start}-{end}')
    if state.get('date') == now.date().isoformat() and state.get('complete'):
        reasons.append('já enviado hoje')
    if not cfg.get('segment_id') or not domain_ready(cfg):
        reasons.append('Resend ainda não configurada')
    print('brief: ' + ('na hora de enviar' if not reasons else '; '.join(reasons)))
    return 0 if not reasons else 1


def mode_preview(cfg):
    to = os.environ.get('BRIEF_TEST_TO', '').strip()
    if not to:
        raise SystemExit('Falta o segredo BRIEF_TEST_TO com o e-mail que recebe os testes.')
    now = now_brt()
    done, failed = build(cfg, now.date(), now, chosen_sectors())
    sender = cfg['from'] if domain_ready(cfg) else 'NowHawk Morning Brief <onboarding@resend.dev>'
    for slug, b in done.items():
        page = SITE + '/?ref=brief-teste'
        resend('POST', '/emails', {
            'from': sender, 'to': [to], 'reply_to': cfg['reply_to'] or to, 'subject': '[Teste] ' + b['subject'],
            'html': b['html'].replace('{{{RESEND_UNSUBSCRIBE_URL}}}', page),
            'text': b['text'].replace('{{{RESEND_UNSUBSCRIBE_URL}}}', page)})
        print(f'{slug}: teste enviado')
    return 0 if done and not failed else 1


def mode_send(cfg):
    now = now_brt()
    today = now.date()
    if mode_due(cfg) != 0 and not os.environ.get('BRIEF_FORCE'):
        return 0
    state = load(STATE, {})
    if state.get('date') != today.isoformat():
        state = {'date': today.isoformat(), 'sent': {}, 'complete': False}
    topics = cfg.get('topics') or {}
    active = set(cfg.get('active') or [s[0] for s in SECTORS])  # sectors that have readers
    todo = [s for s in chosen_sectors() if topics.get(s[0]) and s[0] in active and s[0] not in state['sent']]
    if not todo:
        state['complete'] = True
        save(STATE, state)
        print('nada a enviar')
        return 0
    state['tries'] = state.get('tries', 0) + 1
    save(STATE, state)
    done, failed = build(cfg, today, now, todo, kind='edicao')
    hh, mm = map(int, cfg['send_at'].split(':'))
    at = datetime(today.year, today.month, today.day, hh, mm, tzinfo=BRT)
    for slug, b in done.items():
        payload = {'segment_id': cfg['segment_id'], 'topic_id': topics[slug], 'from': cfg['from'],
                   'subject': b['subject'], 'html': b['html'], 'text': b['text'],
                   'name': f'Morning Brief {today.isoformat()} {slug}', 'send': True}
        if cfg.get('reply_to'):
            payload['reply_to'] = cfg['reply_to']
        if now < at - timedelta(minutes=3):
            payload['scheduled_at'] = at.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        try:
            out = resend('POST', '/broadcasts', payload)
        except Exception as e:
            if 'has no contacts' in str(e):  # nobody reads this sector yet: nothing to send, not an error
                # The state file and this log are public: both say the same for every sector,
                # so they never show which sectors have readers.
                state['sent'][slug] = 'ok'
                save(STATE, state)
                print(f'{slug}: pronto')
                continue
            failed[slug] = str(e)[:300]
            print(f'{slug}: envio falhou: {e}', file=sys.stderr)
            if 'HTTP 4' in str(e) and 'HTTP 429' not in str(e):
                state['sent'][slug] = 'recusado'  # a request Resend refuses will not work on a retry either
            continue
        state['sent'][slug] = 'ok'  # the broadcast id stays out of the public file; the private dashboard finds it by name
        state['at'] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        save(STATE, state)  # saved after every sector, so a retry never sends one twice
        print(f'{slug}: pronto')
    # three attempts a day at most: after that, the rest waits for tomorrow
    state['complete'] = all(s[0] in state['sent'] for s in SECTORS if topics.get(s[0]) and s[0] in active) \
        or state['tries'] >= 3
    state['failed'] = failed
    save(STATE, state)
    return 0 if not failed else 1


def mode_list(cfg):
    for it in candidates(now_brt()):
        print(f'{it["id"]:>4} {it["source"][:14]:<14} {it["time"][5:16]} {it["title"][:110]}')
    return 0


def main(argv):
    mode = argv[1] if len(argv) > 1 else 'build'
    cfg = config()
    if mode == 'due':
        return mode_due(cfg)
    if mode == 'list':
        return mode_list(cfg)
    if mode == 'build':
        now = now_brt()
        done, failed = build(cfg, now.date(), now, chosen_sectors(), kind='exemplo')
        for slug, b in done.items():  # the log shows the full text, to review the writing
            print('\n' + '=' * 60 + '\n' + b['text'].split('Algo ficou de fora?')[0])
        print('RESPOSTAS ' + json.dumps({k: v['answer'] for k, v in done.items()}, ensure_ascii=False))
        return 0 if done and not failed else 1
    if mode == 'preview':
        return mode_preview(cfg)
    if mode == 'send':
        return mode_send(cfg)
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
