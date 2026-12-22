"""Pages for the releases people search for every week and every month, built at every deploy.

- /boletim-focus/ and /boletim-focus/AAAA-MM-DD/: each weekly Boletim Focus (Banco Central), with what changed in a week
  and in four weeks, written from the numbers alone (no AI, so nothing can be invented).
- /ipca/ and /ipca/AAAA-MM/: each monthly IPCA (IBGE): in the month, in the year and in 12 months.
- /copom/: the Selic in force, the next meeting, every meeting's decision and what the market expects for each one.
- /agenda/: this week's and next week's official releases (IBGE calendar, Boletim Focus, Copom).
- /quadro/ and /seu-site/: a free box with Selic, dollar and IPCA that any site can embed, and the page that explains it.

Reads data/focus/, data/ipca.json, data/selic.json and data/agenda.json (written by engine/historico.py)
and data/radar.json. Standard library only.
"""
import json
import os
import re
from datetime import date, datetime, timedelta, timezone

import arquivo
import brief
import setores
from pages import BRT, ENDERECO_CARTAO, SITE, br, esc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro']
DIAS = ['segunda-feira', 'terça-feira', 'quarta-feira', 'quinta-feira', 'sexta-feira', 'sábado', 'domingo']

# Copom ordinary meetings (Banco Central do Brasil calendar). Decision on the second day, after the market closes.
COPOM = [
    ('2026-08-04', '2026-08-05', 'R5/2026'), ('2026-09-15', '2026-09-16', 'R6/2026'), ('2026-11-03', '2026-11-04', 'R7/2026'),
    ('2026-12-08', '2026-12-09', 'R8/2026'),
    ('2027-01-26', '2027-01-27', 'R1/2027'), ('2027-03-16', '2027-03-17', 'R2/2027'), ('2027-04-27', '2027-04-28', 'R3/2027'),
    ('2027-06-15', '2027-06-16', 'R4/2027'), ('2027-08-03', '2027-08-04', 'R5/2027'), ('2027-09-21', '2027-09-22', 'R6/2027'),
    ('2027-10-26', '2027-10-27', 'R7/2027'), ('2027-12-07', '2027-12-08', 'R8/2027'),
]
# The minutes come out on the Tuesday after the meeting, except when the Banco Central says otherwise (02/11/2027 is a holiday).
ATA_FORA_DA_TERCA = {'2027-10-27': '2027-11-03'}


def ata_do(decisao):
    x = ATA_FORA_DA_TERCA.get(decisao.isoformat())
    return date.fromisoformat(x) if x else decisao + timedelta(days=(1 - decisao.weekday()) % 7 or 7)


FOCUS_ROWS = [('IPCA', 'IPCA (inflação)', 'pct'), ('Selic', 'Selic no fim do ano', 'pct'), ('Câmbio', 'Dólar no fim do ano', 'brl'),
              ('PIB Total', 'PIB (crescimento)', 'pct')]
FOCUS_SHORT = {'IPCA': 'o IPCA', 'Selic': 'a Selic do fim do ano', 'Câmbio': 'o dólar do fim do ano', 'PIB Total': 'o PIB'}

CSS = """
.bio{display:grid;gap:22px;align-items:center;margin:8px 0 10px}
.bio picture,.bio img{display:block;width:100%;max-width:300px;height:auto;border-radius:3px}
.bio h1{margin-top:0}
@media (min-width:760px){.bio{grid-template-columns:260px 1fr;gap:40px}}
.big3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:30px 0 0}
.big3 div{background:#fff;border-radius:18px;padding:20px 20px 18px}
.big3 b{display:block;font:400 clamp(34px,5vw,48px)/1 var(--serif);color:var(--co)}
.big3 span{display:block;margin-top:8px;font-size:15px;color:#3B4056}
.chg{list-style:none;margin:16px 0 0;padding:0}
.chg li{padding:12px 0;border-top:1px solid var(--rule);max-width:64ch}
.scroll{overflow-x:auto;margin:18px 0 0;-webkit-overflow-scrolling:touch}
.tbl{border-collapse:collapse;width:100%;background:#fff;border-radius:16px;overflow:hidden;font-size:16px}
.tbl th,.tbl td{padding:13px 16px;text-align:right;border-bottom:1px solid var(--rule)}
.tbl.wide{min-width:480px}.tbl.wide td,.tbl.nw td{white-space:nowrap}
.tbl th:first-child,.tbl td:first-child{text-align:left}
.tbl th a{display:inline-block;padding:9px 0;margin:-9px 0}
.tbl thead th{font-size:14px;color:var(--mute);font-weight:600}
.tbl tbody tr:last-child th,.tbl tbody tr:last-child td{border-bottom:0}
.tbl small{display:block;font-size:13px;color:var(--mute);font-weight:400}
.tbl .now{background:rgba(21,52,201,.06)}
.cal{list-style:none;margin:18px 0 0;padding:0}
.cal>li{display:grid;grid-template-columns:150px minmax(0,1fr);gap:6px 18px;padding:16px 0;border-top:1px solid var(--rule)}
.cal>li>b{font:400 22px/1.15 var(--serif);color:var(--co)}
.cal ul{list-style:none;margin:0;padding:0}.cal ul li{padding:0 0 8px}.cal ul li:last-child{padding:0}
.cal small{color:var(--mute);font-size:14px}
.cal a{color:inherit}
.src2{font-size:14px;color:var(--mute);margin:12px 0 0;max-width:66ch}
.embed{display:block;width:100%;min-height:150px;font:14px/1.5 ui-monospace,Menlo,Consolas,monospace;padding:14px;border-radius:14px;border:1.5px solid var(--rule);background:#fff;color:var(--ink);resize:vertical}
.prev{margin:18px 0 0;max-width:560px}
.cite{list-style:none;margin:16px 0 0;padding:0}
.cite li{padding:16px 0;border-top:1px solid var(--rule);max-width:66ch}
.cite li p{margin:0}.cite .src{font-size:14px;color:var(--mute);margin-top:6px}.cite .src a{color:inherit}
@media(max-width:620px){.big3{grid-template-columns:1fr}.cal>li{grid-template-columns:1fr}.tbl th,.tbl td{padding:12px 10px}}
"""


# ---------------------------------------------------------------- helpers
def load(path, default):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def fv(v, kind):
    if v is None:
        return '-'
    return f'R$ {br(v, 2)}' if kind == 'brl' else f'{br(v, 2)}%'


def dshort(d):
    return f'{d.day} de {MESES[d.month - 1]} de {d.year}'


def dmy(d):
    return d.strftime('%d/%m/%Y')


def page(title, desc, url, ld, icon_tag, body, kind='website', robots=None):
    h = arquivo.head('pt', title, desc, url, None, ld, icon_tag, kind, CSS,
                     **({'robots': robots} if robots else {}))
    return h + '<main class="w">\n' + body + arquivo.tail('pt')


def crumbs(trail):
    parts = [f'<a href="{u}">{esc(n)}</a>' for n, u in trail[:-1]] + [esc(trail[-1][0])]
    return '<nav class="crumbs" aria-label="Você está em">' + ' / '.join(parts) + '</nav>'


def article_ld(url, headline, desc, published, modified, trail, cites, about):
    return {'@context': 'https://schema.org', '@graph': [
        {'@type': 'Article', '@id': url + '#article', 'url': url, 'mainEntityOfPage': url, 'headline': headline,
         'description': desc, 'inLanguage': 'pt-BR', 'datePublished': published, 'dateModified': modified,
         'author': arquivo.ORG, 'publisher': arquivo.ORG, 'isPartOf': {'@id': SITE + '#website'},
         'image': SITE + 'assets/og-pt-3.png', 'isAccessibleForFree': True, 'about': about, 'citation': cites,
         'breadcrumb': {'@id': url + '#crumbs'}},
        setores.crumbs_ld(url, trail)]}


def pn(prev, hub, nxt):
    out = []
    if prev:
        out.append(f'<a href="{prev[1]}" rel="prev">← {esc(prev[0])}</a>')
    out.append(f'<a href="{hub[1]}">{esc(hub[0])}</a>')
    if nxt:
        out.append(f'<a href="{nxt[1]}" rel="next">{esc(nxt[0])} →</a>')
    return '<nav class="pn" aria-label="Outras edições">' + ''.join(out) + '</nav>'


def z(t):
    return t.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def morning(d, hour=8):
    """A Brasília morning time as UTC, for release dates."""
    return z(datetime(d.year, d.month, d.day, hour, 30, tzinfo=BRT))


def selic_at(changes, d):
    v = None
    for c in changes:
        if c['desde'] <= d.isoformat():
            v = c['valor']
    return v


def meeting_of(code):
    return next(((date.fromisoformat(a), date.fromisoformat(b)) for a, b, c in COPOM if c == code), None)


def meeting_txt(a, b):
    if a.month == b.month:
        return f'{a.day} e {b.day} de {MESES[b.month - 1]} de {b.year}'
    return f'{a.day} de {MESES[a.month - 1]} e {b.day} de {MESES[b.month - 1]} de {b.year}'


# ---------------------------------------------------------------- Boletim Focus
def focus_files():
    folder = os.path.join(DATA, 'focus')
    out = []
    if os.path.isdir(folder):
        for f in sorted(os.listdir(folder)):
            if re.match(r'^\d{4}-\d{2}-\d{2}\.json$', f):
                r = load(os.path.join(folder, f), None)
                if r and r.get('anuais'):
                    out.append(r)
    return out  # oldest first


def cell(rec, ind, y):
    return ((rec or {}).get('anuais') or {}).get(ind, {}).get(y) or {}


def changes(rec, base, label):
    """Sentences about what moved between base and rec, for the first two years."""
    moved, same = [], []
    for ind, name, kind in FOCUS_ROWS:
        for y in rec['years'][:2]:
            a, b = cell(base, ind, y).get('m'), cell(rec, ind, y).get('m')
            if a is None or b is None:
                continue
            if round(a, 2) == round(b, 2):
                same.append(f'{FOCUS_SHORT[ind]} de {y}')
            else:
                verb = 'subiu' if round(b, 2) > round(a, 2) else 'caiu'
                moved.append(f'A projeção para {FOCUS_SHORT[ind]} de {y} {verb} de {fv(a, kind)} para {fv(b, kind)}.')
    if not moved and not same:
        return ''
    lis = ''.join(f'<li>{esc(s)}</li>' for s in moved)
    if same:
        lis += f'<li>Ficaram iguais: {esc(", ".join(same))}.</li>'
    return f'<ul class="chg">{lis}</ul>'


def focus_url(rec):
    return f'{SITE}boletim-focus/{rec["publicado"]}/'


def build_focus_page(recs, i, out_dir, icon_tag):
    rec = recs[i]
    pub, col = date.fromisoformat(rec['publicado']), date.fromisoformat(rec['coleta'])
    y0, years = rec['years'][0], rec['years']
    url = focus_url(rec)
    ds = dshort(pub)
    c = {ind: cell(rec, ind, y0).get('m') for ind, _, _ in FOCUS_ROWS}
    title = f'Boletim Focus de {dmy(pub)}: Selic, IPCA, dólar e PIB | NowHawk'
    bits = []
    if c['IPCA'] is not None:
        bits.append(f'IPCA de {fv(c["IPCA"], "pct")} em {y0}')
    if c['Selic'] is not None:
        bits.append(f'Selic de {fv(c["Selic"], "pct")} no fim de {y0}')
    if c['Câmbio'] is not None:
        bits.append(f'dólar a {fv(c["Câmbio"], "brl")}')
    if c['PIB Total'] is not None:
        bits.append(f'crescimento de {fv(c["PIB Total"], "pct")} do PIB')
    summary = ', '.join(bits[:-1]) + (' e ' + bits[-1] if len(bits) > 1 else (bits[0] if bits else ''))
    desc = f'Boletim Focus de {dmy(pub)}: o mercado espera {summary}. O que mudou em uma semana e em quatro.'
    prev = recs[i - 1] if i > 0 else None
    four = next((r for r in reversed(recs[:i]) if date.fromisoformat(r['publicado']) <= pub - timedelta(days=27)), None)
    wk = changes(rec, prev, 'semana') if prev else ''
    fw = changes(rec, four, '4 semanas') if four else ''
    head = ''.join(f'<th scope="col">{esc(y)}</th>' for y in years)
    body = ''
    for ind, name, kind in FOCUS_ROWS:
        if ind not in rec['anuais']:
            continue
        tds = ''
        for y in years:
            m = cell(rec, ind, y).get('m')
            p = cell(prev, ind, y).get('m') if prev else None
            note = ''
            if m is not None and p is not None:
                note = '<small>igual</small>' if round(m, 2) == round(p, 2) else f'<small>{"▲" if round(m, 2) > round(p, 2) else "▼"} era {esc(fv(p, kind))}</small>'
            tds += f'<td>{esc(fv(m, kind))}{note}</td>'
        body += f'<tr><th scope="row">{esc(name)}</th>{tds}</tr>'
    reun = ''
    if rec.get('selic_reunioes'):
        rows = ''
        for r in rec['selic_reunioes']:
            mt = meeting_of(r['reuniao'])
            lbl = meeting_txt(*mt) if mt else r['reuniao']
            rows += f'<tr><th scope="row">{esc(lbl)}</th><td>{esc(fv(r["m"], "pct"))}</td></tr>'
        reun = ('<section class="sec" aria-labelledby="r-t"><h2 id="r-t">A Selic esperada depois de cada reunião do Copom</h2>'
                '<div class="scroll"><table class="tbl"><thead><tr><th scope="col">Reunião</th><th scope="col">Selic esperada</th></tr></thead>'
                f'<tbody>{rows}</tbody></table></div><p class="src2">Veja as datas e as decisões na página do <a href="/copom/">Copom</a>.</p></section>')
    prev_l = (f'Focus de {dmy(date.fromisoformat(prev["publicado"]))}', focus_url(prev)) if prev else None
    nxt = recs[i + 1] if i + 1 < len(recs) else None
    next_l = (f'Focus de {dmy(date.fromisoformat(nxt["publicado"]))}', focus_url(nxt)) if nxt else None
    trail = [('Início', SITE), ('Boletim Focus', SITE + 'boletim-focus/'), (ds, url)]
    ld = article_ld(url, f'Boletim Focus de {ds}', desc, morning(pub), morning(pub), trail,
                    [rec.get('url') or 'https://www.bcb.gov.br/publicacoes/focus'], 'Boletim Focus, expectativas de mercado')
    html = f'''{crumbs(trail)}
<h1>Boletim Focus de {esc(ds)}.</h1>
<p class="lead">O mercado espera {esc(summary)}. É a mediana das projeções que o Banco Central colheu até {DIAS[col.weekday()]}, {dmy(col)}.</p>
<div class="big3"><div><b>{esc(fv(c['IPCA'], 'pct'))}</b><span>IPCA em {esc(y0)}</span></div><div><b>{esc(fv(c['Selic'], 'pct'))}</b><span>Selic no fim de {esc(y0)}</span></div><div><b>{esc(fv(c['Câmbio'], 'brl'))}</b><span>Dólar no fim de {esc(y0)}</span></div></div>
{f'<section class="sec" aria-labelledby="w-t"><h2 id="w-t">O que mudou em uma semana</h2>{wk}</section>' if wk else ''}
{f'<section class="sec" aria-labelledby="f-t"><h2 id="f-t">O que mudou em quatro semanas</h2>{fw}</section>' if fw else ''}
<section class="sec" aria-labelledby="t-t"><h2 id="t-t">Todas as projeções, ano a ano</h2>
<div class="scroll"><table class="tbl wide"><thead><tr><th scope="col">Indicador</th>{head}</tr></thead><tbody>{body}</tbody></table></div>
<p class="src2">Mediana das projeções do Boletim Focus, do Banco Central do Brasil, coletadas até {dmy(col)}.{' Abaixo de cada número, a comparação com a semana anterior.' if prev else ''} <a href="{esc(rec.get('url') or 'https://www.bcb.gov.br/publicacoes/focus')}" target="_blank" rel="noopener">Relatório no site do Banco Central</a>.</p></section>
{reun}
<section class="sec" aria-labelledby="q-t"><h2 id="q-t">O que é o Boletim Focus</h2>
<p>Toda segunda-feira, o Banco Central publica a mediana das projeções de mais de cem bancos, gestoras e consultorias para a inflação, a Selic, o dólar e o crescimento da economia. É o termômetro mais usado do que o mercado espera. Veja as <a href="/expectativas/">projeções de hoje</a> e <a href="/boletim-focus/">todas as edições</a>.</p></section>
{pn(prev_l, ('Todas as edições', SITE + 'boletim-focus/'), next_l)}
'''
    setores.write(out_dir, f'boletim-focus/{rec["publicado"]}', page(title, desc, url, ld, icon_tag, html, 'article'))
    return url, morning(pub)


def build_focus_hub(recs, out_dir, icon_tag):
    url = SITE + 'boletim-focus/'
    last = recs[-1]
    title = 'Boletim Focus: todas as edições, semana a semana | NowHawk'
    desc = ('Cada Boletim Focus do Banco Central, semana a semana: o que o mercado espera para a Selic, o IPCA, o dólar e o PIB, '
            'e o que mudou em relação à semana anterior.')
    lis = ''
    for r in reversed(recs):
        y = r['years'][0]
        bits = [f'{lbl} {fv(cell(r, ind, y).get("m"), kind)}' for ind, lbl, kind in
                (('IPCA', 'IPCA', 'pct'), ('Selic', 'Selic', 'pct'), ('Câmbio', 'dólar', 'brl'), ('PIB Total', 'PIB', 'pct'))
                if cell(r, ind, y).get('m') is not None]
        lis += (f'<li><a href="{focus_url(r)}"><b>Boletim Focus de {esc(dshort(date.fromisoformat(r["publicado"])))}</b>'
                f'<span>Para {esc(y)}: {esc(", ".join(bits))}.</span></a></li>')
    trail = [('Início', SITE), ('Boletim Focus', url)]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'CollectionPage', '@id': url + '#page', 'url': url, 'name': title, 'description': desc, 'inLanguage': 'pt-BR',
         'isPartOf': {'@id': SITE + '#website'}, 'publisher': arquivo.ORG, 'dateModified': morning(date.fromisoformat(last['publicado'])),
         'breadcrumb': {'@id': url + '#crumbs'},
         'mainEntity': {'@type': 'ItemList', 'itemListElement': [
             {'@type': 'ListItem', 'position': k + 1, 'url': focus_url(r)} for k, r in enumerate(reversed(recs[-40:]))]}},
        setores.crumbs_ld(url, trail)]}
    html = f'''{crumbs(trail)}
<h1>Boletim Focus, semana a semana.</h1>
<p class="lead">Toda segunda-feira, o Banco Central publica o que bancos e consultorias esperam para a inflação, a Selic, o dólar e o PIB. Aqui fica cada edição, com o que mudou.</p>
<p class="note">A edição mais recente também está em <a href="/expectativas/">O que o mercado espera</a>, com o caminho da Selic reunião a reunião.</p>
<ul class="days">{lis}</ul>
'''
    setores.write(out_dir, 'boletim-focus', page(title, desc, url, ld, icon_tag, html))
    return url, morning(date.fromisoformat(last['publicado']))


# ---------------------------------------------------------------- IPCA
def ipca_months():
    meses = (load(os.path.join(DATA, 'ipca.json'), {}).get('meses') or {})
    out = []
    for p, m in sorted(meses.items()):
        if all(m.get(k) is not None for k in ('mes', 'ano', 'doze')):
            out.append((date(int(p[:4]), int(p[4:]), 1), m))
    return out


def ipca_url(d):
    return f'{SITE}ipca/{d.strftime("%Y-%m")}/'


def mname(d):
    return f'{MESES[d.month - 1]} de {d.year}'


def next_release(nome_prefix, after):
    ag = load(os.path.join(DATA, 'agenda.json'), {}).get('ibge') or []
    for it in ag:
        if it['nome'].startswith(nome_prefix) and it['data'] > after.isoformat():
            return date.fromisoformat(it['data'])
    return None


def build_ipca_page(months, i, out_dir, icon_tag, today):
    d, m = months[i]
    url = ipca_url(d)
    prev = months[i - 1] if i > 0 else None
    title = f'IPCA de {mname(d)}: {br(m["mes"], 2)}% no mês e {br(m["doze"], 2)}% em 12 meses | NowHawk'
    desc = (f'A inflação oficial de {mname(d)}, medida pelo IBGE: {br(m["mes"], 2)}% no mês, {br(m["ano"], 2)}% no ano '
            f'e {br(m["doze"], 2)}% em 12 meses.')
    lines = []
    if prev:
        pd_, pm = prev
        if abs(m['mes'] - pm['mes']) >= 0.005:
            lines.append(f'A taxa do mês ficou {"acima" if m["mes"] > pm["mes"] else "abaixo"} da de {MESES[pd_.month - 1]}, '
                         f'que foi de {br(pm["mes"], 2)}%.')
        else:
            lines.append(f'A taxa do mês repetiu a de {MESES[pd_.month - 1]}: {br(pm["mes"], 2)}%.')
        if abs(m['doze'] - pm['doze']) >= 0.005:
            lines.append(f'Em 12 meses, a inflação {"subiu" if m["doze"] > pm["doze"] else "caiu"} de {br(pm["doze"], 2)}% '
                         f'para {br(m["doze"], 2)}%.')
        else:
            lines.append(f'Em 12 meses, a inflação ficou em {br(m["doze"], 2)}%, como no mês anterior.')
    nr = next_release('IPCA,', today) if i == len(months) - 1 else None
    if nr:
        lines.append(f'O IBGE divulga o próximo IPCA em {DIAS[nr.weekday()]}, {dmy(nr)}.')
    rows = ''
    for dd, mm in reversed(months[max(0, i - 11):i + 1]):
        cls = ' class="now"' if dd == d else ''
        rows += (f'<tr{cls}><th scope="row"><a href="{ipca_url(dd)}">{esc(MESES[dd.month - 1].capitalize())} de {dd.year}</a></th>'
                 f'<td>{br(mm["mes"], 2)}%</td><td>{br(mm["ano"], 2)}%</td><td>{br(mm["doze"], 2)}%</td></tr>')
    seen = m.get('visto')
    published = seen if seen else morning(date(d.year + (d.month // 12), d.month % 12 + 1, 10), 9)
    trail = [('Início', SITE), ('IPCA', SITE + 'ipca/'), (mname(d).capitalize(), url)]
    ld = article_ld(url, f'IPCA de {mname(d)}', desc, published, published, trail,
                    ['https://www.ibge.gov.br/explica/inflacao.php'], 'IPCA, inflação no Brasil')
    nxt = months[i + 1][0] if i + 1 < len(months) else None
    html = f'''{crumbs(trail)}
<h1>IPCA de {esc(mname(d))}.</h1>
<p class="lead">A inflação oficial do Brasil foi de {br(m['mes'], 2)}% em {esc(MESES[d.month - 1])}. Em 12 meses, chegou a {br(m['doze'], 2)}%.</p>
<div class="big3"><div><b>{br(m['mes'], 2)}%</b><span>no mês</span></div><div><b>{br(m['ano'], 2)}%</b><span>no ano de {d.year}</span></div><div><b>{br(m['doze'], 2)}%</b><span>em 12 meses</span></div></div>
{('<ul class="chg">' + ''.join(f'<li>{esc(t)}</li>' for t in lines) + '</ul>') if lines else ''}
<section class="sec" aria-labelledby="t-t"><h2 id="t-t">Os últimos 12 meses</h2>
<div class="scroll"><table class="tbl nw"><thead><tr><th scope="col">Mês</th><th scope="col">No mês</th><th scope="col">No ano</th><th scope="col">Em 12 meses</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="src2">Fonte: IBGE, IPCA (tabela 1737 do Sidra). <a href="https://www.ibge.gov.br/explica/inflacao.php" target="_blank" rel="noopener">O IPCA no site do IBGE</a>.</p></section>
<section class="sec" aria-labelledby="q-t"><h2 id="q-t">O que é o IPCA</h2>
<p>O IPCA é a inflação oficial do Brasil. O IBGE mede todo mês quanto subiram os preços de uma cesta de produtos e serviços comprados pelas famílias. É o índice que o Banco Central usa como referência para a meta de inflação, e por isso pesa nas decisões do <a href="/copom/">Copom</a> sobre a Selic. Veja também <a href="/indicadores/">Selic, dólar e IPCA hoje</a>.</p></section>
{pn((mname(months[i - 1][0]).capitalize(), ipca_url(months[i - 1][0])) if i > 0 else None, ('Todos os meses', SITE + 'ipca/'), (mname(nxt).capitalize(), ipca_url(nxt)) if nxt else None)}
'''
    setores.write(out_dir, f'ipca/{d.strftime("%Y-%m")}', page(title, desc, url, ld, icon_tag, html, 'article'))
    return url, published


def build_ipca_hub(months, out_dir, icon_tag):
    url = SITE + 'ipca/'
    d, m = months[-1]
    title = f'IPCA hoje: inflação de {mname(d)} e de todos os meses | NowHawk'
    desc = (f'A inflação oficial do Brasil, mês a mês. Em {mname(d)}, o IPCA foi de {br(m["mes"], 2)}% no mês e '
            f'{br(m["doze"], 2)}% em 12 meses, segundo o IBGE.')
    lis = ''.join(f'<li><a href="{ipca_url(dd)}"><b>IPCA de {esc(mname(dd))}</b><span>{br(mm["mes"], 2)}% no mês, '
                  f'{br(mm["doze"], 2)}% em 12 meses.</span></a></li>' for dd, mm in reversed(months))
    trail = [('Início', SITE), ('IPCA', url)]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'CollectionPage', '@id': url + '#page', 'url': url, 'name': title, 'description': desc, 'inLanguage': 'pt-BR',
         'isPartOf': {'@id': SITE + '#website'}, 'publisher': arquivo.ORG, 'breadcrumb': {'@id': url + '#crumbs'}},
        setores.crumbs_ld(url, trail),
        {'@type': 'FAQPage', '@id': url + '#faq', 'inLanguage': 'pt-BR', 'mainEntity': [
            {'@type': 'Question', 'name': 'Qual foi o último IPCA?', 'acceptedAnswer': {'@type': 'Answer', 'text':
             f'O IPCA de {mname(d)} foi de {br(m["mes"], 2)}% no mês e de {br(m["doze"], 2)}% em 12 meses, segundo o IBGE.'}}]}]}
    html = f'''{crumbs(trail)}
<h1>IPCA, mês a mês.</h1>
<p class="lead">O último IPCA, de {esc(mname(d))}, foi de {br(m['mes'], 2)}% no mês e de {br(m['doze'], 2)}% em 12 meses.</p>
<div class="big3"><div><b>{br(m['mes'], 2)}%</b><span>no mês</span></div><div><b>{br(m['ano'], 2)}%</b><span>no ano de {d.year}</span></div><div><b>{br(m['doze'], 2)}%</b><span>em 12 meses</span></div></div>
<p class="src2">Fonte: IBGE. A data da próxima divulgação está na <a href="/agenda/">agenda econômica da semana</a>.</p>
<section class="sec" aria-labelledby="m-t"><h2 id="m-t">Todos os meses</h2><ul class="days">{lis}</ul></section>
'''
    setores.write(out_dir, 'ipca', page(title, desc, url, ld, icon_tag, html))
    return url, m.get('visto')


# ---------------------------------------------------------------- Copom
def calendario_link(today):
    """Link to the calendar of the year, only when that page exists."""
    import calendario
    y = calendario.ano_do(today)
    if not any(e[3] == 'IBGE' for e in calendario.eventos(y)):
        return ''
    return f' As datas do ano estão no <a href="/calendario-economico/">calendário econômico de {y}</a>.'


def build_copom(out_dir, icon_tag, today, focus_last, data):
    sel = load(os.path.join(DATA, 'selic.json'), {})
    ch = sel.get('mudancas') or []
    ind = (data.get('indicadores') or {}).get('selic') or {}
    now_v = ind.get('value') if ind.get('value') is not None else selic_at(ch, today)
    url = SITE + 'copom/'
    nxt = next(((date.fromisoformat(a), date.fromisoformat(b), c) for a, b, c in COPOM if date.fromisoformat(b) >= today), None)
    exp = {r['reuniao']: r['m'] for r in (focus_last or {}).get('selic_reunioes') or []}
    since = None
    for c in ch:
        if now_v is not None and c['valor'] == now_v:
            since = c['desde']
    rows = ''
    for a, b, code in COPOM:
        a, b = date.fromisoformat(a), date.fromisoformat(b)
        if b < today:
            before, after = selic_at(ch, b), selic_at(ch, b + timedelta(days=1))
            known = sel.get('ultimo_dia', '') > b.isoformat()
            if before is None or after is None or not known:
                res = 'decisão já tomada'
            elif abs(after - before) < 0.001:
                res = f'manteve em {br(after, 2)}%'
            else:
                res = f'{"subiu" if after > before else "cortou"} de {br(before, 2)}% para {br(after, 2)}%'
            rows += f'<tr><th scope="row">{esc(meeting_txt(a, b))}</th><td>{esc(res)}</td></tr>'
        else:
            e = exp.get(code)
            cls = ' class="now"' if nxt and b == nxt[1] else ''
            rows += (f'<tr{cls}><th scope="row">{esc(meeting_txt(a, b))}</th>'
                     f'<td>{"mercado espera " + esc(br(e, 2)) + "%" if e is not None else "a decidir"}</td></tr>')
    v_txt = f'{br(now_v, 2)}% ao ano' if now_v is not None else ''
    since_txt = f', em vigor desde {dmy(date.fromisoformat(since))}' if since else ''
    nxt_txt = (f'A próxima reunião do Copom é em {meeting_txt(nxt[0], nxt[1])}. A decisão sai no fim da tarde de '
               f'{DIAS[nxt[1].weekday()]}, {dmy(nxt[1])}.') if nxt else ''
    e_next = exp.get(nxt[2]) if nxt else None
    exp_txt = (f' Pelo Boletim Focus, o mercado espera a Selic em {br(e_next, 2)}% depois dessa reunião.' if e_next is not None else '')
    title = 'Copom: próxima reunião, Selic hoje e o calendário de 2027 | NowHawk'
    desc = (f'A Selic está em {v_txt}. {nxt_txt}{exp_txt} Calendário completo das reuniões do Copom e o resultado de cada uma.').strip()
    hist = ''
    recent = [c for c in ch[1:] if c['desde'] >= '2025-01-02']  # the first point is where the series starts, not a change
    if len(recent) > 1:
        lis = ''.join(f'<li><b>{dmy(date.fromisoformat(c["desde"]))}</b> <span>{br(c["valor"], 2)}% ao ano</span></li>'
                      for c in reversed(recent))
        hist = (f'<section class="sec" aria-labelledby="h-t"><h2 id="h-t">Cada mudança da Selic desde 2025</h2>'
                f'<ul class="chg">{lis}</ul><p class="src2">A data é o dia em que a nova taxa passou a valer, um dia depois da decisão. '
                f'Fonte: {esc(sel.get("fonte") or "Banco Central do Brasil")}.</p></section>')
    faq = [('Quando é a próxima reunião do Copom?', nxt_txt or 'O calendário do ano seguinte ainda não foi publicado.'),
           ('Qual é a Selic hoje?', f'A meta da Selic está em {v_txt}{since_txt}, segundo o Banco Central do Brasil.' if v_txt else ''),
           ('A que horas sai a decisão do Copom?', 'O Copom se reúne em dois dias seguidos. A decisão é divulgada no fim da tarde do '
            'segundo dia, depois do fechamento do mercado, no site do Banco Central. A ata sai na terça-feira seguinte, de manhã.')]
    faq = [(q, a) for q, a in faq if a]
    trail = [('Início', SITE), ('Copom', url)]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', '@id': url + '#page', 'url': url, 'name': title, 'description': desc, 'inLanguage': 'pt-BR',
         'isPartOf': {'@id': SITE + '#website'}, 'publisher': arquivo.ORG, 'breadcrumb': {'@id': url + '#crumbs'},
         'dateModified': z(datetime.now(timezone.utc))},
        setores.crumbs_ld(url, trail),
        {'@type': 'FAQPage', '@id': url + '#faq', 'inLanguage': 'pt-BR', 'mainEntity': [
            {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]}]}
    html = f'''{crumbs(trail)}
<h1>Copom: a próxima reunião e a Selic.</h1>
<p class="lead">{esc(nxt_txt)}{esc(exp_txt)}</p>
<div class="big3"><div><b>{esc(br(now_v, 2) + '%' if now_v is not None else '-')}</b><span>Selic hoje{esc(since_txt)}</span></div>{f'<div><b>{nxt[1].day:02d}/{nxt[1].month:02d}</b><span>dia da próxima decisão</span></div>' if nxt else ''}{f'<div><b>{esc(br(e_next, 2))}%</b><span>o que o mercado espera</span></div>' if e_next is not None else ''}</div>
<section class="sec" aria-labelledby="c-t"><h2 id="c-t">Calendário das reuniões</h2>
<div class="scroll"><table class="tbl"><thead><tr><th scope="col">Reunião</th><th scope="col">Decisão</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="src2">Datas: calendário oficial do Banco Central do Brasil. Decisões: série 432 do SGS, do Banco Central. O que o mercado espera: Boletim Focus{(' de ' + dmy(date.fromisoformat(focus_last['publicado']))) if focus_last else ''}. O Banco Central pode mudar as datas ou convocar reuniões extraordinárias.</p></section>
{hist}
<section class="sec qa" aria-labelledby="qa-t"><h2 id="qa-t">Perguntas</h2>
{''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in faq)}</section>
<p class="note">Veja também <a href="/boletim-focus/">o Boletim Focus semana a semana</a>, <a href="/ipca/">o IPCA mês a mês</a> e a <a href="/agenda/">agenda econômica da semana</a>.{calendario_link(today)}</p>
'''
    setores.write(out_dir, 'copom', page(title, desc, url, ld, icon_tag, html))
    return url


# ---------------------------------------------------------------- Agenda
def agenda_events(start, end):
    ev = []
    for it in load(os.path.join(DATA, 'agenda.json'), {}).get('ibge') or []:
        d = date.fromisoformat(it['data'])
        if start <= d <= end:
            ref = f' (referência: {it["ref"]})' if it.get('ref') else ''
            ev.append((d, it.get('hora') or '', f'{it["nome"]}{ref}', 'IBGE', it.get('url') or 'https://www.ibge.gov.br/calendario-de-divulgacoes.html'))
    d = start
    while d <= end:
        if d.weekday() == 0:
            ev.append((d, 'manhã', 'Boletim Focus: o que o mercado espera para inflação, Selic, dólar e PIB', 'Banco Central',
                       SITE + 'boletim-focus/'))
        d += timedelta(days=1)
    for a, b, code in COPOM:
        a, b = date.fromisoformat(a), date.fromisoformat(b)
        if start <= a <= end:
            ev.append((a, '', 'Copom: primeiro dia da reunião', 'Banco Central', SITE + 'copom/'))
        if start <= b <= end:
            ev.append((b, 'fim da tarde', 'Copom: decisão sobre a Selic', 'Banco Central', SITE + 'copom/'))
        ata = ata_do(b)
        if start <= ata <= end:
            ev.append((ata, '08:00', 'Ata do Copom: os motivos da decisão', 'Banco Central', SITE + 'copom/'))
    order = lambda h: {'manhã': '08:00', 'fim da tarde': '18:30'}.get(h, h or '99')
    return sorted(ev, key=lambda e: (e[0], order(e[1]), e[2]))


def week_html(start, label, today):
    end = start + timedelta(days=6)
    ev = agenda_events(start, end)
    days = {}
    for e in ev:
        days.setdefault(e[0], []).append(e)
    if not days:
        inner = '<p class="note">Nenhuma divulgação importante marcada.</p>'
    else:
        def item(h, t, s, u):
            ext = '' if u.startswith(SITE) else ' target="_blank" rel="noopener"'
            hh = f'<small>{esc(h)}</small> ' if h else ''
            return f'<li>{hh}<a href="{esc(u)}"{ext}>{esc(t)}</a> <small>({esc(s)})</small></li>'
        inner = '<ul class="cal">' + ''.join(
            f'<li><b>{DIAS[d.weekday()].split("-")[0].capitalize()}, {d.day:02d}/{d.month:02d}</b><ul>'
            + ''.join(item(h, t, s, u) for _, h, t, s, u in items) + '</ul></li>' for d, items in sorted(days.items())) + '</ul>'
    return (f'<section class="sec" aria-labelledby="w{start:%m%d}"><h2 id="w{start:%m%d}">{label}: {start.day} a {end.day} de {MESES[end.month - 1]}</h2>'
            f'{inner}</section>'), ev


def build_agenda(out_dir, icon_tag, today):
    url = SITE + 'agenda/'
    mon = today - timedelta(days=today.weekday())
    if today.weekday() >= 5:  # on weekends, this week is over: start with the next one
        first, second = (mon + timedelta(days=7), 'Próxima semana'), (mon + timedelta(days=14), 'Depois')
    else:
        first, second = (mon, 'Esta semana'), (mon + timedelta(days=7), 'Próxima semana')
    h1, ev1 = week_html(first[0], first[1], today)
    h2, ev2 = week_html(second[0], second[1], today)
    top = [e[2] for e in ev1 if e[2].startswith(('IPCA', 'PIB', 'PNAD', 'Copom: decisão'))]
    desc = ('A agenda econômica da semana no Brasil: IPCA, PIB, desemprego, Boletim Focus e Copom, com dia e hora de cada divulgação '
            'do IBGE e do Banco Central.')
    title = 'Agenda econômica da semana: IPCA, Copom, Focus e IBGE | NowHawk'
    trail = [('Início', SITE), ('Agenda econômica', url)]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', '@id': url + '#page', 'url': url, 'name': title, 'description': desc, 'inLanguage': 'pt-BR',
         'isPartOf': {'@id': SITE + '#website'}, 'publisher': arquivo.ORG, 'breadcrumb': {'@id': url + '#crumbs'},
         'dateModified': z(datetime.now(timezone.utc))},
        setores.crumbs_ld(url, trail)]}
    html = f'''{crumbs(trail)}
<h1>Agenda econômica da semana.</h1>
<p class="lead">As divulgações do IBGE e do Banco Central que movem as decisões no Brasil, com o dia de cada uma.{(' Destaque: ' + esc(top[0].split(' (')[0]) + '.') if top else ''}</p>
{h1}
{h2}
<p class="src2">IBGE: calendário oficial de divulgações. Banco Central: o Boletim Focus sai às segundas de manhã; a decisão do Copom, no fim da tarde do segundo dia de reunião; a ata, na terça-feira seguinte. As datas podem mudar; confira sempre a fonte.</p>
<p class="note">Veja também o <a href="/copom/">calendário do Copom</a>, o <a href="/boletim-focus/">Boletim Focus semana a semana</a> e o <a href="/ipca/">IPCA mês a mês</a>.{calendario_link(today)}</p>
'''
    setores.write(out_dir, 'agenda', page(title, desc, url, ld, icon_tag, html))
    return url


# ---------------------------------------------------------------- the free box for other sites
QUADRO_CSS = """*{box-sizing:border-box}html,body{margin:0;background:transparent}
body{font-family:'Instrument Sans',system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#0A0F24}
@font-face{font-family:'Instrument Sans';src:url(/assets/fonts/instrument-sans-var.woff2) format('woff2');font-weight:400 700;font-display:swap}
@font-face{font-family:'Instrument Serif';src:url(/assets/fonts/instrument-serif-400.woff2) format('woff2');font-display:swap}
.q{border:1.5px solid #E2E4EC;border-radius:16px;background:#fff;padding:14px 16px 12px;max-width:560px}
.q ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
.q li span{display:block;font-size:13px;color:#5A6180}
.q li b{display:block;font:400 26px/1.15 'Instrument Serif',Georgia,serif;color:#1534C9;margin-top:2px}
.q li small{display:block;font-size:12.5px;color:#737C9E;margin-top:2px}
.q p{display:flex;justify-content:space-between;gap:4px 10px;flex-wrap:wrap;margin:10px 0 0;padding-top:8px;border-top:1px solid #E2E4EC;font-size:12.5px;color:#5A6180}
.q a{color:#1534C9;font-weight:600;text-decoration:none}.q a:hover{text-decoration:underline}
@media(max-width:380px){.q{padding:12px 12px 10px}.q ul{gap:6px}.q li b{font-size:21px}.q li span{font-size:12px}.q p{font-size:11.5px}}"""


def quadro_cells(data):
    ind = data.get('indicadores') or {}
    out = []
    s, d, i = ind.get('selic'), ind.get('dolar'), ind.get('ipca12')
    if s:
        out.append(('Selic', f'{br(s["value"], 2)}%', 'ao ano'))
    if d:
        out.append(('Dólar', f'R$ {br(d["value"], 2)}', f'em {d["date"][:5]}'))
    if i:
        out.append(('IPCA 12 meses', f'{br(i["value"], 2)}%', 'IBGE'))
    return out


def build_quadro(out_dir, data):
    cells = quadro_cells(data)
    upd = datetime.fromisoformat(data['updated'].replace('Z', '+00:00')).astimezone(BRT).strftime('%d/%m, %H:%M')
    lis = ''.join(f'<li><span>{esc(a)}</span><b>{esc(b)}</b><small>{esc(c)}</small></li>' for a, b, c in cells)
    page_html = f'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; font-src 'self'; base-uri 'none'; form-action 'none'; object-src 'none'">
<meta name="robots" content="noindex, follow">
<meta name="referrer" content="strict-origin-when-cross-origin">
<title>Selic, dólar e IPCA hoje | NowHawk</title>
<link rel="canonical" href="{SITE}indicadores/">
<style>{QUADRO_CSS}</style>
</head>
<body>
<div class="q" role="group" aria-label="Selic, dólar e IPCA hoje">
<ul>{lis}</ul>
<p><span>Atualizado {esc(upd)}. Fontes: Banco Central e IBGE.</span><a href="{SITE}indicadores/?ref=quadro" target="_blank" rel="noopener">NowHawk</a></p>
</div>
</body>
</html>
'''
    folder = os.path.join(out_dir, 'quadro')
    os.makedirs(folder, exist_ok=True)
    open(os.path.join(folder, 'index.html'), 'w', encoding='utf-8').write(page_html)
    print('built', SITE + 'quadro/')


EMBED = ('<iframe src="https://nowhawk.com/quadro/" title="Selic, dólar e IPCA hoje" width="100%" height="160" '
         'style="border:0;max-width:560px" loading="lazy"></iframe>\n'
         '<p style="font:13px sans-serif;margin:4px 0 0">Indicadores: <a href="https://nowhawk.com/indicadores/" rel="nofollow">NowHawk</a></p>')


def build_seu_site(out_dir, icon_tag, data):
    url = SITE + 'seu-site/'
    title = 'Selic, dólar e IPCA no seu site, de graça | NowHawk'
    desc = ('Coloque no seu site ou blog um quadro com a Selic, o dólar e o IPCA de hoje, atualizado sozinho a cada 15 minutos '
            'com os dados do Banco Central e do IBGE. Grátis, sem cadastro.')
    trail = [('Início', SITE), ('No seu site', url)]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', '@id': url + '#page', 'url': url, 'name': title, 'description': desc, 'inLanguage': 'pt-BR',
         'isPartOf': {'@id': SITE + '#website'}, 'publisher': arquivo.ORG, 'breadcrumb': {'@id': url + '#crumbs'}},
        setores.crumbs_ld(url, trail)]}
    cells = quadro_cells(data)
    preview = ('<div class="q" role="img" aria-label="Exemplo do quadro"><ul>' +
               ''.join(f'<li><span>{esc(a)}</span><b>{esc(b)}</b><small>{esc(c)}</small></li>' for a, b, c in cells) +
               '</ul><p><span>Atualizado a cada 15 minutos. Fontes: Banco Central e IBGE.</span><a href="/indicadores/">NowHawk</a></p></div>')
    html = f'''{crumbs(trail)}
<h1>Selic, dólar e IPCA no seu site, de graça.</h1>
<p class="lead">Um quadro pequeno com os três números que todo mundo procura, atualizado sozinho a cada 15 minutos com os dados do Banco Central e do IBGE. Sem cadastro e sem custo.</p>
<section class="sec" aria-labelledby="p-t"><h2 id="p-t">Como ele aparece</h2>
<div class="prev">{preview}</div></section>
<section class="sec" aria-labelledby="c-t"><h2 id="c-t">Como colocar</h2>
<p>Copie o código abaixo e cole no seu site, onde quiser que o quadro apareça. Funciona em WordPress (bloco HTML personalizado), Wix, Blogger e em qualquer página HTML.</p>
<label for="code" class="src2" style="display:block;margin-top:14px">Código para copiar</label>
<textarea id="code" class="embed" readonly rows="5">{esc(EMBED)}</textarea>
<p class="src2">O quadro não usa cookies, não rastreia visitantes e não carrega nada de fora do NowHawk. A linha "Indicadores: NowHawk" é opcional, mas ajuda outras pessoas a encontrar a fonte.</p></section>
<section class="sec qa" aria-labelledby="qa-t"><h2 id="qa-t">Perguntas</h2>
<details><summary>É de graça mesmo?</summary><p>Sim. Pode usar em sites pessoais, de empresas, de associações e de imprensa.</p></details>
<details><summary>De onde vêm os números?</summary><p>A Selic e o dólar vêm do Banco Central do Brasil, e o IPCA, do IBGE. O quadro mostra o mesmo que a página <a href="/indicadores/">Selic, dólar e IPCA hoje</a>.</p></details>
<details><summary>Posso mudar o tamanho?</summary><p>A largura se ajusta sozinha ao espaço, até 560 pixels. Se o quadro aparecer cortado, aumente a altura no código (height).</p></details>
</section>
'''
    css = CSS + '\n' + '\n'.join(x for x in QUADRO_CSS.split('\n') if x.startswith('.q'))
    h = arquivo.head('pt', title, desc, url, None, ld, icon_tag, 'website', css)
    setores.write(out_dir, 'seu-site', h + '<main class="w">\n' + html + arquivo.tail('pt'))
    return url


# ---------------------------------------------------------------- method
def build_metodo(out_dir, icon_tag):
    url = SITE + 'metodo/'
    title = 'Nossos padrões: fontes, regras e correções | NowHawk'
    desc = ('Os compromissos do NowHawk com quem decide: fontes públicas e citadas, só o que a fonte publicou, '
            'nenhuma recomendação de investimento, nenhum lado político e correção de erros.')
    trail = [('Início', SITE), ('Nossos padrões', url)]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'AboutPage', '@id': url + '#page', 'url': url, 'name': title, 'description': desc, 'inLanguage': 'pt-BR',
         'isPartOf': {'@id': SITE + '#website'}, 'about': arquivo.ORG, 'publisher': arquivo.ORG,
         'breadcrumb': {'@id': url + '#crumbs'}, 'dateModified': '2026-12-20'},
        setores.crumbs_ld(url, trail)]}
    html = f"""{crumbs(trail)}
<h1>Nossos padrões.</h1>
<p class="lead">Quem decide precisa confiar no que lê. Estes são os compromissos que o NowHawk cumpre no radar ao vivo, em cada Morning Brief e em cada resumo da conjuntura.</p>
<section class="sec" aria-labelledby="m1"><h2 id="m1">Cada linha mostra a fonte</h2>
<p>Lemos fontes públicas e confiáveis, e cada informação leva à fonte, onde está o texto completo:</p>
<ul class="chg">
<li><b>Brasil:</b> Agência Brasil, a agência pública de notícias.</li>
<li><b>Agronegócio:</b> Canal Rural e AgFeed.</li>
<li><b>Mundo:</b> BBC, Al Jazeera, DW, France 24, The Guardian, NPR, ONU News, CNBC e The New York Times.</li>
<li><b>Números:</b> Selic e dólar do Banco Central do Brasil, IPCA do IBGE e as projeções do mercado do Boletim Focus.</li>
</ul>
<p class="src2">Usamos o título e o link que cada fonte publica nos seus canais abertos, na língua original. Não copiamos as matérias.</p></section>
<section class="sec" aria-labelledby="m2"><h2 id="m2">Só o que a fonte publicou</h2>
<p>Nenhum fato, número, nome ou data além do que a fonte publicou. Quando a notícia não basta para afirmar um efeito, dizemos o que acompanhar, em vez de adivinhar. Manchetes em outra língua são traduzidas de forma fiel.</p></section>
<section class="sec" aria-labelledby="m3"><h2 id="m3">Só o que muda decisões</h2>
<p>Cada Morning Brief traz de 3 a 5 sinais que importam para empresas do <a href="/setores/">seu setor</a>, nunca dois sobre o mesmo fato. Crimes isolados, esportes, celebridades e curiosidades ficam de fora.</p>
<p>Cada sinal tem um peso de 1 a 5: <b>5</b> muda decisões desta semana, <b>3</b> merece atenção e <b>1</b> é contexto que vale saber. Os pesos de todos os setores, dia a dia, formam o <a href="/termometro/">Termômetro NowHawk</a>.</p></section>
<section class="sec" aria-labelledby="m4"><h2 id="m4">Inteligência artificial, com regras e checagem</h2>
<p>Usamos inteligência artificial para ler as fontes e escrever os sinais, sempre com regras fixas. Antes de cada envio, uma checagem automática confere se cada sinal corresponde a uma notícia real, com a fonte e o link, e se nenhum texto recomenda investimento. O que não passa na checagem não é enviado.</p></section>
<section class="sec" aria-labelledby="m5"><h2 id="m5">No horário, todo dia</h2>
<ul class="chg">
<li>O <a href="/">radar ao vivo</a> se atualiza a cada 15 minutos.</li>
<li>O Morning Brief chega todo dia útil, antes das 7h.</li>
<li>O <a href="/conjuntura/">resumo da conjuntura</a> sai de hora em hora, das 6h às 22h.</li>
<li>Selic, dólar, IPCA e o <a href="/expectativas/">Boletim Focus</a> vêm direto do Banco Central e do IBGE, sempre com a data a que se referem.</li>
</ul></section>
<section class="sec" aria-labelledby="m6"><h2 id="m6">O que não fazemos</h2>
<ul class="chg">
<li>Não recomendamos comprar, vender ou manter investimentos. É informação e análise.</li>
<li>Não tomamos lado político. Descrevemos posições.</li>
<li>Não inventamos fatos, números ou nomes.</li>
<li>Não vendemos nem alugamos dados de leitores. Veja a <a href="/privacidade/">privacidade</a>.</li>
</ul></section>
<section class="sec" aria-labelledby="m7"><h2 id="m7">Erros e correções</h2>
<p>Erros podem acontecer, e a própria fonte pode se corrigir depois. Por isso cada linha leva à fonte: confira antes de decidir. Se você achar um erro, responda o Morning Brief ou escreva para contato@nowhawk.com, e a gente corrige.</p></section>
<section class="sec" aria-labelledby="m8"><h2 id="m8">Quem presta o serviço</h2>
<p>O NowHawk é um produto da NeuroplianceLAB: 70.473.856 (MEI), CNPJ 70.473.856/0001-60. Para falar com a gente, escreva para contato@nowhawk.com ou responda qualquer e-mail do Morning Brief.</p>
""" + ENDERECO_CARTAO + """</section>
"""
    setores.write(out_dir, 'metodo', page(title, desc, url, ld, icon_tag, html))
    return url

# ---------------------------------------------------------------- who makes it
FOUNDER_BIO = ('Tenório Rocha é estrategista de marcas, escritor e criador de produtos de inovação pensados a partir das pessoas. '
               'Em 22 anos de carreira, trabalhou para diversas marcas nacionais e multinacionais. '
               'Fundou a Psemente Saúde Mental e criou o NowHawk para que quem decide chegue às reuniões sabendo o que mudou, '
               'sem gastar a manhã garimpando notícias.')


def build_quem_faz(out_dir, icon_tag):
    url = SITE + 'quem-faz/'
    title = 'Quem faz o NowHawk: Tenório Rocha | NowHawk'
    desc = ('Tenório Rocha, estrategista de marcas e escritor, trabalhou para marcas nacionais e multinacionais '
            'em 22 anos de carreira. Criou o NowHawk e a Psemente Saúde Mental.')
    trail = [('Início', SITE), ('Quem faz', url)]
    person = {'@type': 'Person', '@id': url + '#tenorio', 'name': 'Tenório Rocha', 'url': url,
              'jobTitle': 'Fundador do NowHawk', 'description': FOUNDER_BIO,
              'knowsAbout': ['estratégia de marca', 'inovação', 'escrita', 'saúde mental'],
              'image': SITE + 'assets/tenorio-rocha.jpg', 'worksFor': arquivo.ORG}
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'ProfilePage', '@id': url + '#page', 'url': url, 'name': title, 'description': desc, 'inLanguage': 'pt-BR',
         'isPartOf': {'@id': SITE + '#website'}, 'mainEntity': {'@id': url + '#tenorio'}, 'publisher': arquivo.ORG,
         'breadcrumb': {'@id': url + '#crumbs'}, 'dateModified': '2026-12-20'},
        person, setores.crumbs_ld(url, trail)]}
    html = f"""{crumbs(trail)}
<div class="bio">
<picture><source srcset="/assets/tenorio-rocha.webp" type="image/webp"><img src="/assets/tenorio-rocha.jpg" width="640" height="800" alt="Retrato em preto e branco de Tenório Rocha, de óculos, barba e jaqueta escura, olhando para a câmera."></picture>
<div><h1>Quem faz o NowHawk.</h1>
<p class="lead">{esc(FOUNDER_BIO)} Responde pelos <a href="/metodo/">padrões do NowHawk</a>.</p></div>
</div>
<section class="sec" aria-labelledby="q1"><h2 id="q1">Fale com a gente</h2>
<p>Escreva para contato@nowhawk.com ou responda qualquer Morning Brief. No Instagram, o NowHawk está em <a href="https://www.instagram.com/nowhawkintelligence/" rel="noopener">@nowhawkintelligence</a>.</p>
{ENDERECO_CARTAO}</section>
"""
    setores.write(out_dir, 'quem-faz', page(title, desc, url, ld, icon_tag, html))
    return url


# ---------------------------------------------------------------- the NowHawk thermometer
TERMO_START = date(2026, 12, 21)
TERMO_CSS = """
.tm{list-style:none;margin:22px 0 0;padding:0}
.tm li{display:grid;grid-template-columns:minmax(0,190px) minmax(0,1fr);gap:6px 18px;padding:14px 0;border-top:1px solid var(--rule)}
.tm .nm{font:400 22px/1.2 var(--serif)}.tm .nm a{color:inherit}
.tm .bx{height:14px;border-radius:7px;background:rgba(21,52,201,.1);overflow:hidden;margin-top:6px}
.tm .bx i{display:block;height:100%;border-radius:7px;background:var(--co)}
.tm .nb{font-size:15px;color:#3B4056;margin-top:6px}.tm .nb b{color:var(--ink)}
.tm .hd{grid-column:2;font-size:15px;color:#3B4056;max-width:62ch}.tm .hd a{color:inherit}
@media(max-width:620px){.tm li{grid-template-columns:1fr}.tm .hd{grid-column:1}}
"""


def nfortes(n):
    return f'{n} sinal forte' if n == 1 else f'{n} sinais fortes'


def termometro_top(rows):
    """The latest day and its sectors, heaviest first."""
    last = max(r['data'] for r in rows)
    return last, sorted([r for r in rows if r['data'] == last], key=lambda r: (-r['peso_total'], -r['sinais_fortes'], r['nome']))


def termometro_rows():
    """One row per real Morning Brief edition (never the hand-made samples), oldest first."""
    folder = os.path.join(DATA, 'briefs')
    out = []
    if not os.path.isdir(folder):
        return out
    for d in sorted(os.listdir(folder)):
        if not re.match(r'^\d{4}-\d{2}-\d{2}$', d) or date.fromisoformat(d) < TERMO_START:
            continue
        for f in sorted(os.listdir(os.path.join(folder, d))):
            b = load(os.path.join(folder, d, f), None) if f.endswith('.json') else None
            if not b or b.get('kind') != 'edicao' or not b.get('sinais'):
                continue
            sig = b['sinais']
            ws = [int(s.get('peso') or 0) for s in sig]
            top = max(sig, key=lambda s: int(s.get('peso') or 0))
            slug = b.get('sector') or f[:-5]
            out.append({'data': d, 'setor': slug, 'nome': (brief.SECTOR.get(slug) or (slug, b.get('name') or slug))[1],
                        'sinais': len(ws), 'sinais_fortes': sum(w >= 4 for w in ws), 'peso_total': sum(ws),
                        'peso_maximo': max(ws), 'destaque': top.get('titulo', ''), 'fonte': top.get('fonte', ''),
                        'link': top.get('url', '')})
    return out


def build_termometro(out_dir, icon_tag):
    """Returns (url, lastmod or None, has_data)."""
    url = SITE + 'termometro/'
    rows = termometro_rows()
    title = 'Termômetro NowHawk: quanto o noticiário pesou em cada setor | NowHawk'
    desc = ('Todo dia útil, quantos sinais fortes cada setor da economia brasileira teve no noticiário, pelos pesos de 1 a 5 do '
            'Morning Brief. Com histórico e dados abertos para baixar.')
    trail = [('Início', SITE), ('Termômetro NowHawk', url)]
    days = sorted({r['data'] for r in rows})
    os.makedirs(os.path.join(out_dir, 'data'), exist_ok=True)
    cols = ['data', 'setor', 'nome', 'sinais', 'sinais_fortes', 'peso_total', 'peso_maximo', 'destaque', 'fonte', 'link']
    import csv
    with open(os.path.join(out_dir, 'data', 'termometro.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([r[c] for c in cols])
    with open(os.path.join(out_dir, 'data', 'termometro.json'), 'w', encoding='utf-8') as f:
        json.dump({'nome': 'Termômetro NowHawk', 'fonte': url, 'licenca': 'CC BY 4.0', 'linhas': rows}, f, ensure_ascii=False)
    graph = [{'@type': 'WebPage', '@id': url + '#page', 'url': url, 'name': title, 'description': desc, 'inLanguage': 'pt-BR',
              'isPartOf': {'@id': SITE + '#website'}, 'publisher': arquivo.ORG, 'breadcrumb': {'@id': url + '#crumbs'}},
             setores.crumbs_ld(url, trail)]
    if rows:
        graph.append({'@type': 'Dataset', '@id': url + '#dataset', 'name': 'Termômetro NowHawk', 'url': url,
                      'description': ('Para cada setor da economia brasileira e cada dia útil, o número de sinais do Morning Brief do NowHawk, '
                                      'quantos tiveram peso 4 ou 5 e a soma dos pesos de 1 a 5.'),
                      'inLanguage': 'pt-BR', 'creator': arquivo.ORG, 'publisher': arquivo.ORG, 'isAccessibleForFree': True,
                      'license': 'https://creativecommons.org/licenses/by/4.0/', 'temporalCoverage': f'{days[0]}/{days[-1]}',
                      'spatialCoverage': 'Brasil', 'dateModified': days[-1],
                      'keywords': ['termômetro setorial', 'noticiário econômico', 'setores da economia', 'Brasil'],
                      'variableMeasured': ['sinais', 'sinais_fortes', 'peso_total', 'peso_maximo'],
                      'distribution': [{'@type': 'DataDownload', 'encodingFormat': 'text/csv', 'contentUrl': SITE + 'data/termometro.csv'},
                                       {'@type': 'DataDownload', 'encodingFormat': 'application/json', 'contentUrl': SITE + 'data/termometro.json'}]})
    ld = {'@context': 'https://schema.org', '@graph': graph}
    if rows:
        last = days[-1]
        today_rows = sorted([r for r in rows if r['data'] == last], key=lambda r: (-r['peso_total'], -r['sinais_fortes'], r['nome']))
        lead_txt = (f'Em {dshort(date.fromisoformat(last))}, o setor com o noticiário mais pesado foi <b>{esc(today_rows[0]["nome"])}</b>: '
                    f'{nfortes(today_rows[0]["sinais_fortes"])} e peso total {today_rows[0]["peso_total"]} de 25.')
        items = ''.join(
            f'<li><div class="nm"><a href="/setores/{esc(r["setor"])}/">{esc(r["nome"])}</a></div><div>'
            f'<div class="bx" aria-hidden="true"><i style="width:{min(100, round(r["peso_total"] / 25 * 100))}%"></i></div>'
            f'<div class="nb"><b>Peso {r["peso_total"]}</b> · {r["sinais_fortes"]} {"sinal forte" if r["sinais_fortes"] == 1 else "sinais fortes"} '
            f'de {r["sinais"]}</div></div>'
            f'<div class="hd">Mais forte: <a href="{esc(r["link"])}" rel="noopener">{esc(r["destaque"])}</a> ({esc(r["fonte"])})</div></li>'
            for r in today_rows)
        week = days[-5:]
        by = {(r['data'], r['setor']): r for r in rows}
        secs = [s for s in brief.SECTORS if any((d, s[0]) in by for d in week)]
        head = ''.join(f'<th scope="col">{date.fromisoformat(d).strftime("%d/%m")}</th>' for d in week)
        body = ''
        for s in secs:
            vals = [by[(d, s[0])]['peso_total'] if (d, s[0]) in by else None for d in week]
            got = [v for v in vals if v is not None]
            body += (f'<tr><th scope="row">{esc(s[1])}</th>' + ''.join(f'<td>{v if v is not None else "–"}</td>' for v in vals)
                     + f'<td><b>{sum(got) / len(got):.1f}</b></td></tr>'.replace('.', ','))
        table = (f'<div class="scroll"><table class="tbl wide"><caption class="src2" style="caption-side:bottom;text-align:left">'
                 f'Peso total de cada setor por dia útil (de 0 a 25).</caption><thead><tr><th scope="col">Setor</th>{head}'
                 f'<th scope="col">Média</th></tr></thead><tbody>{body}</tbody></table></div>')
        now_html = f"""<section class="sec" aria-labelledby="t1"><h2 id="t1">Em {esc(dshort(date.fromisoformat(last)))}</h2>
<ul class="tm">{items}</ul></section>
<section class="sec" aria-labelledby="t2"><h2 id="t2">Nos últimos dias úteis</h2>{table}</section>"""
        lastmod = last + 'T10:30:00Z'
    else:
        lead_txt = 'A medição começa em 21 de dezembro de 2026, com a primeira edição do Morning Brief. Volte depois das 7h.'
        now_html = ''
        lastmod = None
    html = f"""{crumbs(trail)}
<h1>Termômetro NowHawk.</h1>
<p class="lead">Quanto o noticiário pesou em cada setor da economia, todo dia útil. {lead_txt}</p>
{now_html}
<section class="sec" aria-labelledby="t3"><h2 id="t3">Como é medido</h2>
<p>Todo dia útil, o Morning Brief de cada setor escolhe de 3 a 5 sinais nas manchetes mais recentes e dá a cada um um peso de 1 a 5: <b>5</b> muda decisões desta semana, <b>3</b> merece atenção e <b>1</b> é contexto. Os <a href="/metodo/">nossos padrões</a> explicam as regras.</p>
<ul class="chg">
<li><b>Peso total:</b> a soma dos pesos dos sinais do dia, de 0 a 25. Quanto maior, mais coisa relevante para o setor apareceu no noticiário.</li>
<li><b>Sinais fortes:</b> quantos sinais tiveram peso 4 ou 5.</li>
</ul>
<p class="src2">O Termômetro mede a intensidade do noticiário relevante para cada setor, segundo os pesos que a inteligência artificial do NowHawk dá aos sinais. Não é indicador econômico nem previsão. Depende das manchetes publicadas nas fontes abertas que o NowHawk lê, e só conta edições reais, nunca exemplos.</p></section>
<section class="sec" aria-labelledby="t4"><h2 id="t4">Dados abertos</h2>
<p>O histórico completo pode ser baixado e usado livremente, com crédito ao NowHawk (licença CC BY 4.0): <a href="/data/termometro.csv">termometro.csv</a> e <a href="/data/termometro.json">termometro.json</a>.</p>
<p class="src2">Como citar: Termômetro NowHawk, nowhawk.com/termometro, com a data consultada. Números prontos para citar e contato para imprensa em <a href="/imprensa/">NowHawk para imprensa</a>.</p></section>
"""
    css = CSS + TERMO_CSS
    h = arquivo.head('pt', title, desc, url, None, ld, icon_tag, 'website', css,
                     **({} if rows else {'robots': 'noindex, follow'}))
    setores.write(out_dir, 'termometro', h + '<main class="w">\n' + html + arquivo.tail('pt'))
    return url, lastmod, bool(rows)


# ---------------------------------------------------------------- press and citation page
def build_imprensa(out_dir, icon_tag, data, today):
    """Numbers ready to quote, how to cite, open data and contact. Rebuilt with every radar update."""
    url = SITE + 'imprensa/'
    title = 'NowHawk para imprensa: números prontos para citar | NowHawk'
    desc = ('Selic, dólar, IPCA, Boletim Focus e o Termômetro NowHawk em frases prontas para citar, com a fonte de cada número, '
            'dados abertos e contato para jornalistas, criadores e pesquisadores.')
    ind = data.get('indicadores') or {}
    facts = []
    s = ind.get('selic') or {}
    if s.get('value') is not None:
        facts.append((f'A Selic meta está em {br(s["value"], 2)}% ao ano (Banco Central do Brasil, {s.get("date", "")}).',
                      '/indicadores/', 'Selic, dólar e IPCA hoje'))
    d = ind.get('dolar') or {}
    if d.get('value') is not None:
        facts.append((f'O dólar comercial fechou em R$ {br(d["value"], 2)} em {d.get("date", "")} (Banco Central do Brasil).',
                      '/indicadores/', 'Selic, dólar e IPCA hoje'))
    months = ipca_months()
    if months:
        md, m = months[-1]
        facts.append((f'O IPCA de {MESES[md.month - 1]} de {md.year} foi de {br(float(m["mes"]), 2)}% no mês '
                      f'e de {br(float(m["doze"]), 2)}% em 12 meses (IBGE).',
                      ipca_url(md).replace(SITE, '/'), 'IPCA, mês a mês'))
    recs = focus_files()
    if recs:
        r = recs[-1]
        y = r['years'][0]
        bits = [f'{lbl} em {fv(cell(r, k, y).get("m"), kind)}' for k, lbl, kind in
                (('Selic', 'a Selic', 'pct'), ('IPCA', 'o IPCA', 'pct'), ('Câmbio', 'o dólar', 'brl'), ('PIB Total', 'o PIB', 'pct'))
                if cell(r, k, y).get('m') is not None]
        if bits:
            joined = bits[0] if len(bits) == 1 else ', '.join(bits[:-1]) + ' e ' + bits[-1]
            facts.append((f'Para o fim de {y}, o mercado espera {joined} '
                          f'(Boletim Focus do Banco Central de {dshort(date.fromisoformat(r["publicado"]))}).',
                          focus_url(r).replace(SITE, '/'), 'Boletim Focus desta semana'))
    nxt = next(((date.fromisoformat(a), date.fromisoformat(b)) for a, b, c in COPOM if date.fromisoformat(b) >= today), None)
    if nxt:
        facts.append((f'A próxima reunião do Copom é em {meeting_txt(*nxt)}, com a decisão no fim da tarde de {dmy(nxt[1])}.',
                      '/copom/', 'Copom: próxima reunião'))
    rows = termometro_rows()
    if rows:
        last, top = termometro_top(rows)
        t0 = top[0]
        facts.append((f'Segundo o Termômetro NowHawk, em {dshort(date.fromisoformat(last))} o setor com o noticiário mais pesado foi '
                      f'{t0["nome"]}: peso {t0["peso_total"]} de 25 e {nfortes(t0["sinais_fortes"])}.',
                      '/termometro/', 'Termômetro NowHawk'))
    lis = ''.join(f'<li><p>{esc(t).replace("R$ ", "R$&nbsp;")}</p><p class="src"><a href="{h}">{esc(lbl)}</a></p></li>' for t, h, lbl in facts)
    trail = [('Início', SITE), ('Imprensa', url)]
    stamp = datetime.now(BRT)
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', '@id': url + '#page', 'url': url, 'name': title, 'description': desc, 'inLanguage': 'pt-BR',
         'isPartOf': {'@id': SITE + '#website'}, 'about': arquivo.ORG, 'publisher': arquivo.ORG,
         'dateModified': z(stamp), 'breadcrumb': {'@id': url + '#crumbs'}},
        setores.crumbs_ld(url, trail)]}
    html = f"""{crumbs(trail)}
<h1>Para imprensa, criadores e pesquisadores.</h1>
<p class="lead">O NowHawk é um serviço de inteligência para quem decide: lê fontes públicas do Brasil e do mundo a cada 15 minutos e publica números e dados abertos com a fonte de cada linha. Pode citar à vontade.</p>
<p class="note">Atualizado em {esc(stamp.strftime('%d/%m/%Y, %H:%M'))} (horário de Brasília).</p>
<section class="sec" aria-labelledby="p1"><h2 id="p1">Números de hoje, prontos para citar</h2>
<ul class="cite">{lis}</ul></section>
<section class="sec" aria-labelledby="p2"><h2 id="p2">Como citar</h2>
<p>Para os indicadores: <b>Fonte: NowHawk (nowhawk.com), com dados do Banco Central do Brasil e do IBGE.</b></p>
<p>Para o Termômetro: <b>Fonte: Termômetro NowHawk (nowhawk.com/termometro).</b> Os dados do Termômetro são abertos, sob a licença CC BY 4.0: basta citar a fonte.</p></section>
<section class="sec" aria-labelledby="p3"><h2 id="p3">Dados abertos e ferramentas grátis</h2>
<ul>
<li><a href="/data/termometro.csv">Termômetro NowHawk em CSV</a> e <a href="/data/termometro.json">em JSON</a>: um registro por setor e por dia útil.</li>
<li><a href="/data/radar.json">Radar ao vivo em JSON</a>: manchetes e indicadores com fonte, link e horário, a cada 15 minutos.</li>
<li><a href="/seu-site/">Quadro grátis com Selic, dólar e IPCA</a> para colocar em qualquer site.</li>
<li><a href="/boletim-focus/">Todas as edições do Boletim Focus</a> e <a href="/ipca/">todos os IPCAs</a>, uma página para cada.</li>
</ul></section>
<section class="sec" aria-labelledby="p4"><h2 id="p4">Sobre o NowHawk</h2>
<p>Todo dia útil, antes das 7h, o Morning Brief chega por e-mail com os 3 a 5 fatos que podem mudar decisões em um de nove setores, cada um com peso de 1 a 5, o motivo e a fonte. Criado por <a href="/quem-faz/">Tenório Rocha</a>. Os compromissos editoriais estão em <a href="/metodo/">Nossos padrões</a>. O NowHawk não faz recomendação de investimento e não toma lado político.</p>
<p><a href="/assets/logo.png">Baixar o logo (PNG)</a></p></section>
<section class="sec" aria-labelledby="p5"><h2 id="p5">Fale com a gente</h2>
<p>Pedidos de entrevista, dados ou esclarecimentos: contato@nowhawk.com.</p></section>
"""
    setores.write(out_dir, 'imprensa', page(title, desc, url, ld, icon_tag, html))
    return url, z(stamp)


# ---------------------------------------------------------------- all
def build_all(out_dir, home_html, data):
    """Returns sitemap rows [(url, changefreq, priority, lastmod, None)] and the urls new or changed today."""
    icon_tag, mark = setores.brand(home_html)
    setores.brand_mark[0] = mark
    now = datetime.now(BRT)
    today = now.date()
    rows, fresh = [], []
    recs = focus_files()
    if recs:
        u, lm = build_focus_hub(recs, out_dir, icon_tag)
        rows.append((u, 'weekly', '0.8', lm, None))
        for i in range(len(recs)):
            u, lm = build_focus_page(recs, i, out_dir, icon_tag)
            rows.append((u, 'yearly', '0.6', lm, None))
            if (today - date.fromisoformat(recs[i]['publicado'])).days <= 2:
                fresh += [u, SITE + 'boletim-focus/']
    months = [m for m in ipca_months() if m[0] >= date(today.year - 1, today.month, 1)]
    if months:
        u, lm = build_ipca_hub(months, out_dir, icon_tag)
        rows.append((u, 'monthly', '0.8', lm, None))
        for i in range(len(months)):
            u, lm = build_ipca_page(months, i, out_dir, icon_tag, today)
            rows.append((u, 'yearly', '0.6', lm, None))
            seen = months[i][1].get('visto')
            if seen and (now - datetime.fromisoformat(seen.replace('Z', '+00:00'))).days <= 2:
                fresh += [u, SITE + 'ipca/']
    u = build_copom(out_dir, icon_tag, today, recs[-1] if recs else None, data)
    rows.append((u, 'daily', '0.9', z(datetime(today.year, today.month, today.day, 3, tzinfo=timezone.utc)), None))
    u = build_agenda(out_dir, icon_tag, today)
    rows.append((u, 'daily', '0.8', z(datetime(today.year, today.month, today.day, 3, tzinfo=timezone.utc)), None))
    if today.weekday() == 0:
        fresh.append(u)
    try:
        import calendario
        u = calendario.build(out_dir, icon_tag, today)
        if u:
            rows.append((u, 'weekly', '0.9', z(datetime(today.year, today.month, today.day, 3, tzinfo=timezone.utc)), None))
    except Exception as e:  # never stop the site build
        print(f'calendario: {e}')
    try:
        import reforma
        u = reforma.build(out_dir, icon_tag, today)
        rows.append((u, 'weekly', '0.9', reforma.ATUALIZADO, None))
        if (today - date.fromisoformat(reforma.ATUALIZADO)).days <= 2:
            fresh.append(u)
    except Exception as e:  # never stop the site build
        print(f'reforma: {e}')
    build_quadro(out_dir, data)
    u = build_seu_site(out_dir, icon_tag, data)
    rows.append((u, 'monthly', '0.6', '2026-12-20', None))
    u = build_metodo(out_dir, icon_tag)
    rows.append((u, 'monthly', '0.7', '2026-12-20', None))
    u = build_quem_faz(out_dir, icon_tag)
    rows.append((u, 'monthly', '0.6', '2026-12-20', None))
    u, lm = build_imprensa(out_dir, icon_tag, data, today)
    rows.append((u, 'daily', '0.7', lm, None))
    u, lm, has = build_termometro(out_dir, icon_tag)
    if has:
        rows.append((u, 'daily', '0.8', lm, None))
        if lm[:10] == today.isoformat():
            fresh.append(u)
    return rows, sorted(set(fresh))


def llms_extra(today, data):
    """Plain-text lines for llms-full.txt: the next Copom meeting, the latest IPCA and the latest Focus."""
    L = []
    nxt = next(((date.fromisoformat(a), date.fromisoformat(b), c) for a, b, c in COPOM if date.fromisoformat(b) >= today), None)
    if nxt:
        L.append(f'- Next Copom meeting: {nxt[0].isoformat()} and {nxt[1].isoformat()}, decision late afternoon of the second day. '
                 f'More: {SITE}copom/')
    months = ipca_months()
    if months:
        d, m = months[-1]
        L.append(f'- Latest IPCA (IBGE), {d.strftime("%Y-%m")}: {m["mes"]}% in the month, {m["ano"]}% in the year, {m["doze"]}% in 12 months. '
                 f'More: {ipca_url(d)}')
    recs = focus_files()
    if recs:
        L.append(f'- Latest Boletim Focus: published {recs[-1]["publicado"]}. More: {focus_url(recs[-1])}')
    rows = termometro_rows()
    if rows:
        last = max(r['data'] for r in rows)
        top = sorted([r for r in rows if r['data'] == last], key=lambda r: (-r['peso_total'], -r['sinais_fortes']))[:3]
        L.append(f'- Termômetro NowHawk, {last} (how heavy the news was for each sector, sum of signal weights 0-25): '
                 + '; '.join(f"{r['nome']} {r['peso_total']} ({r['sinais_fortes']} strong signals)" for r in top)
                 + f'. Open data: {SITE}data/termometro.csv. More: {SITE}termometro/')
    return ('\n## Calendar and latest releases\n\n' + '\n'.join(L) + '\n') if L else ''
