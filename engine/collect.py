"""NowHawk radar collector.

Runs every 15 minutes in GitHub Actions. Reads open sources only and writes
data/radar.json, which the site reads. A source that fails keeps its last good
data, so one outage never empties the page. Standard library only.
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'radar.json')
UA = 'NowHawkRadar/1.0 (+https://nowhawk.com)'
NOW = datetime.now(timezone.utc)
MAX_BYTES = 20_000_000


def get(url, timeout=25, accept='*/*', tries=3):
    """Fetch a URL, retrying politely when a source is busy."""
    import urllib.error
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': accept, 'Cache-Control': 'no-cache'})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read(MAX_BYTES + 1)  # a source that sends too much is refused, not trusted
                if len(body) > MAX_BYTES:
                    raise ValueError(f'response larger than {MAX_BYTES} bytes')
                return body
        except urllib.error.HTTPError as e:
            if e.code in (304, 429, 500, 502, 503, 504) and i < tries - 1:
                time.sleep(10 * (i + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            if i < tries - 1:
                time.sleep(5 * (i + 1))
                continue
            raise


def iso(dt):
    return dt.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def clean(text, limit=180):
    text = unescape(re.sub(r'<[^>]+>', ' ', text or ''))
    text = re.sub(r'\s+', ' ', text).strip()
    return text if len(text) <= limit else text[:limit - 1].rsplit(' ', 1)[0] + '…'


# ---------------------------------------------------------------- Relevance
# A small AI model reads only the headline (and the agency's section) and says which ones matter to people who run
# companies. It never rewrites anything: headlines stay exactly as the source published them. Verdicts are kept in
# data/relevancia.json, so each headline is judged once. If the model is unavailable, every headline is kept.
REL_FILE = os.path.join(ROOT, 'data', 'relevancia.json')
REL_MODEL = 'claude-haiku-5-5'
REL_VERSION = 2  # change it when the rule changes: older verdicts are then ignored
REL_SYSTEM = (
    'Você é o editor do NowHawk, um serviço de inteligência para executivos que decidem sobre empresas no Brasil. '
    'Leia as manchetes numeradas e aponte as que NÃO interessam a esse leitor.\n'
    'DESCARTE: esportes; cultura, artes, música, cinema e programação de TV e rádio; celebridades e realeza; vida pessoal, '
    'família ou declarações sobre a vida pessoal de figuras públicas, inclusive de políticos; crimes, acidentes, julgamentos '
    'e processos sobre pessoas ou casos isolados; histórias humanas e curiosidades; previsão do tempo e alertas de chuva; '
    'estilo de vida e dicas.\n'
    'NÃO DESCARTE: economia, mercados, consumo e varejo, empresas e setores, comércio exterior, energia, commodities, agro, '
    'tecnologia como negócio, leis e regulação, decisões de governo, decisões de tribunais superiores com efeito geral, '
    'eleições e política institucional, bancos centrais, geopolítica, guerras, conflitos, sanções, diplomacia, desastres '
    'com efeito econômico amplo e políticas de saúde pública.\n'
    'Exemplos de descarte: "Time vence a final do campeonato"; "Cantora lança novo álbum"; "Primeira-dama diz que '
    'acusações sobre ela são mentira"; "Tribunal suspende procuração da esposa de explorador"; "Quatro presos pela morte de '
    'adolescente em acampamento"; "Defesa Civil alerta para chuva forte na capital".\n'
    'Responda só com JSON: {"descartar": [números das manchetes a descartar]}')
REL = {}


def rel_load():
    try:
        with open(REL_FILE, encoding='utf-8') as f:
            saved = json.load(f)
        if saved.get('versao') == REL_VERSION:
            REL.update({k: bool(v) for k, v in (saved.get('veredictos') or {}).items()})
    except (OSError, ValueError, AttributeError):
        pass


def rel_save(data):
    shown = {it['url'] for k in ('brasil', 'mundo', 'brasil_no_mundo') for it in (data.get(k) or [])}
    keep = list(REL.items())[-800:]
    out = dict(keep)
    out.update({u: REL[u] for u in shown if u in REL})
    with open(REL_FILE, 'w', encoding='utf-8') as f:
        json.dump({'versao': REL_VERSION, 'veredictos': out}, f, ensure_ascii=False, indent=0)


REL_SCHEMA = {'type': 'object', 'properties': {'descartar': {'type': 'array', 'items': {'type': 'integer'}}},
              'required': ['descartar'], 'additionalProperties': False}


def judge(items):
    import urllib.error
    key = os.environ.get('ANTHROPIC_API_KEY', '').strip()
    new = [it for it in items if it['url'] not in REL][:60]
    if not key or not new:
        return
    lines = '\n'.join(f'{i}. {it["title"]}' + (f' [{it["tag"]}]' if it.get('tag') else '') for i, it in enumerate(new))
    base = {'model': REL_MODEL, 'max_tokens': 4000, 'system': REL_SYSTEM,
            'messages': [{'role': 'user', 'content': 'Manchetes:\n' + lines}]}
    # first with a fixed JSON shape and little thinking; if the API refuses those options, plain text
    variants = [dict(base, output_config={'effort': 'low', 'format': {'type': 'json_schema', 'schema': REL_SCHEMA}}), base]
    err, v = 'no attempt', 0
    for attempt in range(3):
        req = urllib.request.Request('https://api.anthropic.com/v1/messages', data=json.dumps(variants[v]).encode(),
                                     method='POST', headers={'Authorization': f'Bearer {key}', 'anthropic-version': '2026-10-21',
                                                             'content-type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                out = json.load(r)
            text = ''.join(b.get('text', '') for b in out.get('content', []) if b.get('type') == 'text')
            m = re.search(r'\{.*\}', text, re.S)
            drop = json.loads(m.group(0)).get('descartar') if m else None
            if not isinstance(drop, list):
                raise ValueError(f'unexpected answer (stop: {out.get("stop_reason")}, text: {text[:80]!r})')
            drop = {int(i) for i in drop if str(i).strip().isdigit() and 0 <= int(i) < len(new)}
            for i, it in enumerate(new):
                REL[it['url']] = i not in drop
            ex = '; '.join(new[i]['title'][:60] for i in sorted(drop)[:3])
            print(f'relevance: {len(new) - len(drop)} of {len(new)} new headlines kept' + (f' (dropped e.g.: {ex})' if ex else ''),
                  file=sys.stderr)
            return
        except urllib.error.HTTPError as e:
            err = f'HTTP {e.code}: {e.read()[:160].decode("utf-8", "replace")}'
            if e.code == 400 and v == 0:
                v = 1
                continue
            if e.code not in (408, 429, 500, 502, 503, 504, 529):
                break
        except Exception as e:
            err = str(e)[:200]
        time.sleep(4)
    print(f'relevance check skipped ({err}); all headlines kept', file=sys.stderr)


def relevant(items, floor=4):
    """Drop what the model judged irrelevant, but never leave a column almost empty."""
    judge(items)
    kept = [it for it in items if REL.get(it['url'], True)]
    return kept if len(kept) >= min(floor, len(items)) else items


# ---------------------------------------------------------------- Brazil
# Agência Brasil, the public news agency (content may be reproduced with credit). Each feed holds its last 10 items,
# so the latest-news feed alone fills up with sport and culture on quiet days: read the sections that matter too.
BR_FEEDS = ['ultimasnoticias', 'economia', 'politica', 'justica', 'saude', 'meio-ambiente']
BR_KEEP = {'Economia', 'Política', 'Justiça', 'Saúde', 'Meio Ambiente'}
BR_SKIP_TITLE = re.compile(r'^(TV Brasil|Rádio Nacional|Rádio MEC|Canal Gov)\b', re.I)


def brasil():
    items, errors, seen = [], [], set()
    for sec in BR_FEEDS:
        try:
            root = ET.fromstring(get(f'https://agenciabrasil.ebc.com.br/rss/{sec}/feed.xml'))
        except Exception as e:
            errors.append(f'{sec}: {e}')
            continue
        for it in root.iter('item'):
            title = clean(it.findtext('title'))
            link = (it.findtext('link') or '').strip()
            cat = clean(it.findtext('category') or '', 40)
            if not title or not link.startswith('http') or link in seen or cat not in BR_KEEP or BR_SKIP_TITLE.search(title):
                continue
            try:
                t = parsedate_to_datetime(it.findtext('pubDate'))
            except Exception:
                continue
            if iso(t) > iso(NOW):
                continue
            seen.add(link)
            items.append({'title': title, 'url': link, 'source': 'Agência Brasil', 'time': iso(t), 'tag': cat})
    if not items:
        raise RuntimeError('; '.join(errors)[:200] or 'no items')
    if errors:
        print('Agência Brasil feeds with problems: ' + '; '.join(errors), file=sys.stderr)
    items.sort(key=lambda x: x['time'], reverse=True)
    return relevant(items[:30])[:12]


# ---------------------------------------------------------------- World
# Public RSS feeds of major international outlets: headline, link and time only.
WORLD_FEEDS = [
    ('BBC', 'https://feeds.bbci.co.uk/news/world/rss.xml'),
    ('BBC', 'https://feeds.bbci.co.uk/news/business/rss.xml'),
    ('Al Jazeera', 'https://www.aljazeera.com/xml/rss/all.xml'),
    ('DW', 'https://rss.dw.com/rdf/rss-en-all'),
    ('France 24', 'https://www.france24.com/en/rss'),
    ('The Guardian', 'https://www.theguardian.com/world/rss'),
    ('The Guardian', 'https://www.theguardian.com/business/rss'),
    ('NPR', 'https://feeds.npr.org/1004/rss.xml'),
    ('UN News', 'https://news.un.org/feed/subscribe/en/news/all/rss.xml'),
    ('CNBC', 'https://www.cnbc.com/id/20910258/device/rss/rss.html'),
    ('The New York Times', 'https://rss.nytimes.com/services/xml/rss/nyt/World.xml'),
]
SKIP = re.compile(r'/(sport|sports|football|soccer|cricket|tennis|golf|entertainment|culture|lifestyle|style|travel|food|'
                  r'fashion|music|film|tv|arts|books|horoscope|puzzles|crosswords|games|obituaries|video|videos|live|podcasts?|'
                  r'newsletters?|wellness|briefing|crosswords?|well|magazine|t-magazine|interactive)/', re.I)
SKIP_TITLE = re.compile(r'\b(quiz|crossword|horoscope|recipe|review:|watch:|live:|in pictures|photos of the|podcast|short story|'
                        r'books we loved|best books|gift guide|what to watch|week in pictures)\b', re.I)
BRAZIL = re.compile(r'\b(brazil|brazilian|brasil|lula|são paulo|sao paulo|rio de janeiro|brasília|brasilia|bolsonaro|amazon rainforest)\b', re.I)


def local(tag):
    return tag.rsplit('}', 1)[-1]


def feed_items(source, url):
    root = ET.fromstring(get(url, accept='application/rss+xml, application/xml, text/xml'))
    out = []
    for el in root.iter():
        if local(el.tag) not in ('item', 'entry'):
            continue
        f = {local(c.tag): c for c in el}
        title = clean(f['title'].text if 'title' in f else '')
        link = ''
        if 'link' in f:
            link = (f['link'].text or f['link'].get('href') or '').strip()
        when = None
        for k in ('pubDate', 'date', 'published', 'updated'):
            if k in f and f[k].text:
                txt = f[k].text.strip()
                try:
                    when = parsedate_to_datetime(txt)
                except Exception:
                    try:
                        when = datetime.fromisoformat(txt.replace('Z', '+00:00'))
                    except ValueError:
                        when = None
                if when:
                    break
        if (not title or len(title.split()) < 5 or not link.startswith('http') or not when
                or SKIP.search(link) or SKIP_TITLE.search(title)):
            continue
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        out.append({'title': title, 'url': link, 'source': source, 'time': iso(when)})
    return out


WORLD_POOL = []

# Brazilian farm and agribusiness press, for the Agronegócio brief: headline, link and time only.
AGRO_FEEDS = [
    ('Canal Rural', 'https://www.canalrural.com.br/feed/'),
    ('AgFeed', 'https://agfeed.com.br/feed/'),
]


def agro():
    pool, errors = [], []
    for source, url in AGRO_FEEDS:
        try:
            pool += feed_items(source, url)
        except Exception as e:
            errors.append(f'{source}: {e}')
    if not pool:
        raise RuntimeError('; '.join(errors)[:200])
    if errors:
        print('agro feeds with problems: ' + '; '.join(errors), file=sys.stderr)
    seen, out, per = set(), [], {}
    for it in sorted(pool, key=lambda x: x['time'], reverse=True):
        key = re.sub(r'[^a-z0-9]', '', it['title'].lower())[:60]
        if key in seen or it['time'] > iso(NOW) or per.get(it['source'], 0) >= 8:
            continue
        seen.add(key)
        per[it['source']] = per.get(it['source'], 0) + 1
        out.append(it)
    return out[:16]


def mundo():
    pool, errors = [], []
    for source, url in WORLD_FEEDS:
        try:
            pool += feed_items(source, url)
        except Exception as e:
            errors.append(f'{source}: {e}')
    if not pool:
        raise RuntimeError('; '.join(errors)[:200])
    seen, items = set(), []
    for it in sorted(pool, key=lambda x: x['time'], reverse=True):
        key = re.sub(r'[^a-z0-9]', '', it['title'].lower())[:60]
        if key in seen or it['time'] > iso(NOW):
            continue
        seen.add(key)
        items.append(it)
    items = relevant(items[:60]) + items[60:]
    WORLD_POOL[:] = items
    if errors:
        print('world feeds with problems: ' + '; '.join(errors), file=sys.stderr)
    # at most three headlines per outlet, so no single source dominates
    out, per = [], {}
    for it in items:
        if per.get(it['source'], 0) >= 3:
            continue
        per[it['source']] = per.get(it['source'], 0) + 1
        out.append(it)
        if len(out) >= 12:
            break
    return out


def brasil_no_mundo():
    return [it for it in WORLD_POOL if BRAZIL.search(it['title'])][:6]


# ---------------------------------------------------------------- Brazil in numbers
def sgs(code, n=1):
    raw = get(f'https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados/ultimos/{n}?formato=json', accept='application/json', tries=2)
    rows = json.loads(raw)
    return [{'date': r['data'], 'value': float(r['valor'])} for r in rows]


def sgs_range(code, days=20):
    from datetime import timedelta
    a, b = (NOW - timedelta(days=days)).strftime('%d/%m/%Y'), NOW.strftime('%d/%m/%Y')
    raw = get(f'https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados?formato=json&dataInicial={a}&dataFinal={b}',
              accept='application/json', tries=2)
    rows = [{'date': r['data'], 'value': float(r['valor'])} for r in json.loads(raw)]
    today = NOW.strftime('%Y%m%d')
    past = [r for r in rows if r['date'][6:] + r['date'][3:5] + r['date'][:2] <= today]
    return past or rows


def indicadores():
    out = {}
    try:
        try:
            selic = sgs(432)[-1]
        except Exception as e:
            print(f'selic (latest): {e}', file=sys.stderr)
            selic = sgs_range(432)[-1]
        d = selic['date']
        if d[6:] + d[3:5] + d[:2] > NOW.strftime('%Y%m%d'):
            d = NOW.strftime('%d/%m/%Y')  # the series lists the rate in force until the next meeting
        out['selic'] = {'label': 'Selic meta', 'value': selic['value'], 'unit': '% a.a.', 'date': d, 'source': 'Banco Central do Brasil'}
    except Exception as e:
        print(f'selic: {e}', file=sys.stderr)
    try:
        usd = sgs(1, 2)
        out['dolar'] = {'label': 'Dólar comercial', 'value': usd[-1]['value'], 'prev': usd[0]['value'] if len(usd) > 1 else None,
                        'unit': 'R$', 'date': usd[-1]['date'], 'source': 'Banco Central do Brasil'}
    except Exception as e:
        print(f'dolar via BCB: {e}', file=sys.stderr)
        try:  # euro-system reference rate, published by the European Central Bank
            fx = json.loads(get('https://api.frankfurter.app/latest?from=USD&to=BRL', accept='application/json'))
            d = datetime.strptime(fx['date'], '%Y-%m-%d').strftime('%d/%m/%Y')
            out['dolar'] = {'label': 'Dólar', 'value': float(fx['rates']['BRL']), 'prev': None, 'unit': 'R$', 'date': d,
                            'source': 'Banco Central Europeu, via Frankfurter'}
        except Exception as e2:
            print(f'dolar via Frankfurter: {e2}', file=sys.stderr)
    try:
        rows = json.loads(get('https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/2265/p/last%201', accept='application/json'))
        row = rows[1]
        period = row.get('D3C', '')  # e.g. 202611
        out['ipca12'] = {'label': 'IPCA em 12 meses', 'value': float(row['V']), 'unit': '%',
                         'date': f'01/{period[4:6]}/{period[:4]}' if len(period) == 6 else '', 'source': 'IBGE'}
    except Exception as e:
        print(f'ipca: {e}', file=sys.stderr)
    if not out:
        raise RuntimeError('no indicator could be read')
    return out


# ---------------------------------------------------------------- Prediction markets
ECON = re.compile(r'\b(fed|fomc|interest rates?|rates?|inflation|cpi|recession|gdp|tariffs?|unemployment|jobs|payrolls|'
                  r'oil|opec|ecb|treasury|yield|s&p|nasdaq|dollar|debt|shutdown|gas prices)\b', re.I)
NOT_ECON = re.compile(r'\b(bitcoin|ethereum|solana|crypto|nba|nfl|mlb|nhl|soccer|football|ufc|oscars?|grammy|tweets?|'
                      r'elon|album|movie|box office|weather|temperature|snow|rain)\b', re.I)


def price(m):
    for k in ('last_price_dollars', 'yes_bid_dollars'):
        if m.get(k) not in (None, ''):
            try:
                return float(m[k])
            except (TypeError, ValueError):
                pass
    for k in ('last_price', 'yes_bid'):
        if isinstance(m.get(k), (int, float)) and m[k] > 0:
            return m[k] / 100.0
    return None


PRIORITY = re.compile(r'\b(fed|fomc|interest rates?|rate cuts?|recession|cpi|inflation|oil|opec|tariffs?|china|gdp|'
                      r'unemployment|payrolls|treasury|ecb|dollar|shutdown|debt ceiling)\b', re.I)


def num(m, *keys):
    for k in keys:
        try:
            if m.get(k) not in (None, ''):
                return float(m[k])
        except (TypeError, ValueError):
            pass
    return 0.0


def closes(m):
    for k in ('close_time', 'expected_expiration_time', 'expiration_time'):
        v = m.get(k)
        if v:
            try:
                return datetime.fromisoformat(v.replace('Z', '+00:00'))
            except ValueError:
                pass
    return None


# Macro series of most interest to Brazilian decision-makers, asked for by name first.
SERIES = ['KXFED', 'KXFEDDECISION', 'KXRATECUTCOUNT', 'KXCPIYOY', 'KXCPI', 'KXRECSSNBER', 'KXGDP', 'KXPAYROLLS',
          'KXU3', 'KXWTI', 'KXTARIFF', 'KXECBRATE', 'KXCHINAGDP']


def kalshi(url):
    return json.loads(get(url, accept='application/json'))


MESES = {'jan': 'jan', 'feb': 'fev', 'mar': 'mar', 'apr': 'abr', 'may': 'mai', 'jun': 'jun', 'jul': 'jul', 'aug': 'ago',
         'sep': 'set', 'oct': 'out', 'nov': 'nov', 'dec': 'dez'}


def pp(bps):
    return f'{int(bps) / 100:.2f}'.replace('.', ',') + ' p.p.'


def pt_title(t):
    """Portuguese wording for the market questions we show most often; others keep Kalshi's English."""
    m = re.match(r'^Fed (?:rate )?decision in (\w{3})\w* (\d{4})\?$', t, re.I)
    if m and m.group(1).lower() in MESES:
        return f'Decisão de juros do Fed em {MESES[m.group(1).lower()]}/{m.group(2)}?'
    m = re.match(r'^Number of rate cuts in (\d{4})\?$', t, re.I)
    if m:
        return f'Quantos cortes de juros o Fed fará em {m.group(1)}?'
    m = re.match(r'^(?:US )?recession (?:this year|in (\d{4}))\?$', t, re.I)
    if m:
        return f'Recessão nos EUA em {m.group(1)}?' if m.group(1) else 'Recessão nos EUA neste ano?'
    return None


def pt_leader(t):
    m = re.match(r'^(Hike|Cut) (\d+) ?bps?$', t, re.I)
    if m:
        return ('Alta de ' if m.group(1).lower() == 'hike' else 'Corte de ') + pp(m.group(2))
    if re.match(r'^Fed maintains (?:the )?rates?$', t, re.I) or t.lower() in ('hold', 'no change'):
        return 'Fed mantém os juros'
    m = re.match(r'^Exactly (\d+) cuts?$', t, re.I)
    if m:
        n = int(m.group(1))
        return 'Nenhum corte' if n == 0 else f'Exatamente {n} corte' + ('s' if n > 1 else '')
    m = re.match(r'^(Above|Below) ([\d.]+)%$', t, re.I)
    if m:
        return ('Acima de ' if m.group(1).lower() == 'above' else 'Abaixo de ') + m.group(2).replace('.', ',') + '%'
    return None


def mercados():
    """Kalshi, a US exchange regulated by the CFTC. Public market data, no key."""
    from datetime import timedelta
    base = 'https://api.elections.kalshi.com/trade-api/v2/events?status=open&with_nested_markets=true'
    events, seen = [], set()
    for st in SERIES:
        try:
            for ev in kalshi(f'{base}&limit=5&series_ticker={st}').get('events') or []:
                if ev.get('event_ticker') not in seen:
                    seen.add(ev.get('event_ticker'))
                    events.append(ev)
        except Exception as e:
            print(f'kalshi {st}: {e}', file=sys.stderr)
    cursor = ''
    for _ in range(5):
        page = kalshi(f'{base}&limit=200' + ('&cursor=' + urllib.parse.quote(cursor) if cursor else ''))
        for ev in page.get('events') or []:
            if ev.get('event_ticker') not in seen:
                seen.add(ev.get('event_ticker'))
                events.append(ev)
        cursor = page.get('cursor') or ''
        if not cursor:
            break
    sample = next((m for ev in events for m in (ev.get('markets') or [])), None)
    if sample:
        print('kalshi market fields: ' + ','.join(sorted(sample.keys())), file=sys.stderr)
    horizon = NOW + timedelta(days=400)
    out = []
    for ev in events:
        title = clean(ev.get('title', ''), 120)
        cat = (ev.get('category') or '')
        if cat not in ('Economics', 'Financials') and not ECON.search(title):
            continue
        if NOT_ECON.search(title) or re.search(r'\b20[3-9]\d\b', title) or title.lower().startswith('when will'):
            continue
        markets = [m for m in (ev.get('markets') or []) if (m.get('status') or 'active') in ('active', 'open')]
        if len(markets) > 1 and ev.get('mutually_exclusive') is False:
            continue  # ladders such as "above 1%, above 2%" have no single leading answer
        ends = [c for c in (closes(m) for m in markets) if c]
        if ends and min(ends) > horizon:
            continue  # resolves too far away to matter this week
        priced = [(m, price(m)) for m in markets]
        priced = [(m, p) for m, p in priced if p is not None]
        if not priced:
            continue
        m, p = max(priced, key=lambda x: x[1])
        if p >= 0.97 and len(markets) > 1:
            continue  # a near-certain bucket says little
        vol24 = sum(num(x, 'volume_24h_fp', 'volume_24h', 'volume_24h_dollars') for x in markets)
        vol = sum(num(x, 'volume_fp', 'volume', 'open_interest_fp', 'open_interest', 'liquidity_dollars', 'liquidity') for x in markets)
        label = 'Yes' if len(markets) == 1 else clean(m.get('yes_sub_title') or m.get('subtitle') or m.get('title') or '', 80)
        series = (ev.get('series_ticker') or ev.get('event_ticker') or '').lower()
        out.append({'series': series, 'title': title, 'leader': label, 'prob': round(p * 100), 'volume24h': round(vol24),
                    'url': 'https://kalshi.com/markets/' + series if series else 'https://kalshi.com', 'source': 'Kalshi',
                    'closes': iso(min(ends)) if ends else None,
                    '_rank': (1 if PRIORITY.search(title) else 0, vol24, vol)})
    out.sort(key=lambda x: x['_rank'], reverse=True)
    picked, used = [], set()
    for x in out:  # one question per series, so a single topic does not fill the card
        if x['series'] and x['series'] in used:
            continue
        used.add(x['series'])
        x.pop('_rank')
        x.pop('series')
        tp, lp = pt_title(x['title']), (None if x['leader'] == 'Yes' else pt_leader(x['leader']))
        if tp:
            x['title_pt'] = tp
        if lp:
            x['leader_pt'] = lp
        picked.append(x)
    return picked[:6]


# Boletim Focus: the Central Bank's weekly survey of market forecasts (about 100+ banks and asset managers).
FOCUS = ['IPCA', 'Selic', 'Câmbio', 'PIB Total', 'IGP-M', 'Taxa de desocupação', 'Dívida líquida do setor público', 'Resultado primário']
OLINDA = 'https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/'


def olinda(path, params):
    q = urllib.parse.urlencode(dict(params, **{'$format': 'json'}), quote_via=urllib.parse.quote)
    return json.loads(get(OLINDA + path + '?' + q, timeout=40, accept='application/json')).get('value') or []


def expectativas():
    """Median forecasts from the Boletim Focus. Public OData API of the Banco Central do Brasil, no key."""
    from datetime import timedelta
    since = (NOW - timedelta(days=45)).strftime('%Y-%m-%d')
    flt = ' or '.join(f"Indicador eq '{n}'" for n in FOCUS)
    rows = olinda('ExpectativasMercadoAnuais', {
        '$filter': f"baseCalculo eq 0 and Data ge '{since}' and ({flt})",
        '$select': 'Indicador,IndicadorDetalhe,Data,DataReferencia,Mediana,numeroRespondentes', '$top': '6000'})
    rows = [r for r in rows if not r.get('IndicadorDetalhe') and r.get('Mediana') is not None]
    if not rows:
        raise RuntimeError('no Focus data')
    dates = sorted({r['Data'] for r in rows})
    fridays = [d for d in dates if datetime.strptime(d, '%Y-%m-%d').weekday() == 4]
    last = (fridays or dates)[-1]  # the published weekly report uses Friday's data
    target = (datetime.strptime(last, '%Y-%m-%d') - timedelta(days=28)).strftime('%Y-%m-%d')
    prev = max([d for d in dates if d <= target] or [dates[0]])
    y0 = NOW.year + (1 if NOW.month >= 11 else 0)
    years = [str(y) for y in (y0, y0 + 1, y0 + 2)]
    anuais = {}
    for r in rows:
        if r['DataReferencia'] not in years or r['Data'] not in (last, prev):
            continue
        cell = anuais.setdefault(r['Indicador'], {}).setdefault(r['DataReferencia'], {})
        if r['Data'] == last:
            cell['m'], cell['n'] = round(float(r['Mediana']), 4), int(r.get('numeroRespondentes') or 0)
        else:
            cell['prev'] = round(float(r['Mediana']), 4)
    selic = olinda('ExpectativasMercadoSelic', {'$filter': f"baseCalculo eq 0 and Data eq '{last}'",
                                                '$select': 'Reuniao,Mediana,numeroRespondentes', '$top': '40'})
    def key(r):
        m = re.match(r'R(\d+)/(\d{4})', r.get('Reuniao') or '')
        return (int(m.group(2)), int(m.group(1))) if m else (9999, 99)
    reunioes = [{'reuniao': r['Reuniao'], 'm': round(float(r['Mediana']), 4), 'n': int(r.get('numeroRespondentes') or 0)}
                for r in sorted(selic, key=key) if r.get('Mediana') is not None][:8]
    return {'date': last, 'prev_date': prev, 'years': years, 'anuais': anuais, 'selic_reunioes': reunioes,
            'source': 'Banco Central do Brasil, Boletim Focus', 'url': 'https://www.bcb.gov.br/publicacoes/focus'}


# ---------------------------------------------------------------- Main
# Kalshi (mercados) was dropped in Dec 2026: Brazil blocks prediction markets as unlicensed betting.
SOURCES = [('brasil', brasil), ('agro', agro), ('mundo', mundo), ('brasil_no_mundo', brasil_no_mundo),
           ('indicadores', indicadores), ('expectativas', expectativas)]


def focus_monday(exp):
    """Monday 11:00-15:00 UTC while the stored Focus still predates last Friday: skip the 3-hour cache."""
    from datetime import timedelta
    if NOW.weekday() != 0 or not 11 <= NOW.hour < 15:
        return False
    friday = (NOW - timedelta(days=3)).strftime('%Y-%m-%d')
    return (exp or {}).get('date', '') < friday


def main():
    try:
        with open(OUT, encoding='utf-8') as f:
            last = json.load(f)
    except (OSError, ValueError):
        last = {}
    rel_load()
    data = {'updated': iso(NOW), 'status': {}}
    for name, fn in SOURCES:
        started = time.time()
        st_last = (last.get('status') or {}).get(name) or {}
        if name == 'expectativas' and last.get(name) and st_last.get('ok') and st_last.get('at') and \
                (NOW - datetime.fromisoformat(st_last['at'].replace('Z', '+00:00'))).total_seconds() < 3 * 3600 and \
                not focus_monday(last.get(name)):
            data[name], data['status'][name] = last[name], st_last
            continue
        try:
            value = fn()
            if not value:
                raise RuntimeError('empty result')
            if name == 'indicadores':  # one series failing should not blank its card
                for k, v in (last.get('indicadores') or {}).items():
                    value.setdefault(k, v)
            data[name] = value
            data['status'][name] = {'ok': True, 'at': iso(NOW), 'seconds': round(time.time() - started, 1)}
        except Exception as e:  # keep the last good data for this source
            data[name] = last.get(name, {} if name in ('indicadores', 'expectativas') else [])
            prev = (last.get('status') or {}).get(name, {})
            data['status'][name] = {'ok': False, 'at': prev.get('at'), 'error': str(e)[:200]}
            print(f'{name}: {e}', file=sys.stderr)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    try:
        rel_save(data)
    except OSError as e:
        print(f'relevance file: {e}', file=sys.stderr)
    ok = sum(1 for s in data['status'].values() if s['ok'])
    print(f'radar updated {data["updated"]}: {ok}/{len(SOURCES)} sources ok')


if __name__ == '__main__':
    main()
