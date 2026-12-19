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


def get(url, timeout=25, accept='*/*', tries=3):
    """Fetch a URL, retrying politely when a source is busy."""
    import urllib.error
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': accept, 'Cache-Control': 'no-cache'})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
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


# ---------------------------------------------------------------- Brazil
def brasil():
    """Agência Brasil, the public news agency. Its content may be reproduced with credit."""
    raw = get('https://agenciabrasil.ebc.com.br/feed/ultimasnoticias/feed.xml')
    root = ET.fromstring(raw)
    items = []
    for it in root.iter('item'):
        title = clean(it.findtext('title'))
        link = (it.findtext('link') or '').strip()
        when = it.findtext('pubDate')
        if not title or not link.startswith('http'):
            continue
        try:
            t = parsedate_to_datetime(when)
        except Exception:
            continue
        cat = clean(it.findtext('category') or '', 40)
        items.append({'title': title, 'url': link, 'source': 'Agência Brasil', 'time': iso(t), 'tag': cat})
    items.sort(key=lambda x: x['time'], reverse=True)
    return items[:12]


# ---------------------------------------------------------------- World
WORLD_DOMAINS = ['reuters.com', 'apnews.com', 'bbc.com', 'bbc.co.uk', 'theguardian.com', 'aljazeera.com', 'dw.com',
                 'france24.com', 'cnbc.com', 'ft.com', 'bloomberg.com', 'wsj.com', 'nytimes.com', 'economist.com',
                 'scmp.com', 'nikkei.com', 'politico.eu', 'politico.com', 'lemonde.fr', 'elpais.com']
NAMES = {'reuters.com': 'Reuters', 'apnews.com': 'AP', 'bbc.com': 'BBC', 'bbc.co.uk': 'BBC', 'theguardian.com': 'The Guardian',
         'aljazeera.com': 'Al Jazeera', 'dw.com': 'DW', 'france24.com': 'France 24', 'cnbc.com': 'CNBC', 'ft.com': 'Financial Times',
         'bloomberg.com': 'Bloomberg', 'wsj.com': 'The Wall Street Journal', 'nytimes.com': 'The New York Times',
         'economist.com': 'The Economist', 'scmp.com': 'South China Morning Post', 'nikkei.com': 'Nikkei Asia',
         'politico.eu': 'Politico Europe', 'politico.com': 'Politico', 'lemonde.fr': 'Le Monde', 'elpais.com': 'El País'}
SKIP = re.compile(r'/(sport|sports|football|soccer|cricket|tennis|golf|entertainment|culture|lifestyle|style|travel|food|'
                  r'fashion|music|film|tv|arts|books|horoscope|puzzles|crosswords|games|obituaries|video|live)/', re.I)
SKIP_TITLE = re.compile(r'\b(quiz|crossword|horoscope|recipe|review:|watch:|live:|in pictures|photos of the)\b', re.I)


def gdelt(query, timespan, maxrecords):
    params = {'query': query, 'mode': 'ArtList', 'format': 'json', 'maxrecords': str(maxrecords),
              'timespan': timespan, 'sort': 'DateDesc'}
    url = 'https://api.gdeltproject.org/api/v2/doc/doc?' + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
    raw = get(url, timeout=40, accept='application/json').decode('utf-8', 'replace').strip()
    if not raw.startswith('{'):
        raise RuntimeError('GDELT answered: ' + raw[:120])
    return json.loads(raw).get('articles', [])


def world_items(arts, limit):
    seen, out = set(), []
    for a in arts:
        url, title = a.get('url', ''), clean(a.get('title', ''))
        dom = (a.get('domain') or '').lower().removeprefix('www.')
        if not title or len(title) < 25 or SKIP.search(url) or SKIP_TITLE.search(title):
            continue
        key = re.sub(r'[^a-z0-9]', '', title.lower())[:60]
        if key in seen:
            continue
        seen.add(key)
        try:
            t = datetime.strptime(a.get('seendate', ''), '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        out.append({'title': title, 'url': url, 'source': NAMES.get(dom, dom), 'time': iso(t),
                    'lang': (a.get('language') or '').lower()})
        if len(out) >= limit:
            break
    return out


GROUP_A = ['reuters.com', 'apnews.com', 'bbc.com', 'aljazeera.com', 'dw.com', 'france24.com', 'theguardian.com']
GROUP_B = ['ft.com', 'bloomberg.com', 'wsj.com', 'cnbc.com', 'nytimes.com', 'economist.com', 'scmp.com']


def group(domains):
    return '(' + ' OR '.join('domainis:' + d for d in domains) + ')'


def mundo():
    arts = gdelt(group(GROUP_A), '3h', 75)
    time.sleep(8)  # GDELT asks for about one request every five seconds
    arts += gdelt(group(GROUP_B), '3h', 75)
    arts.sort(key=lambda a: a.get('seendate', ''), reverse=True)
    return world_items(arts, 12)


def brasil_no_mundo():
    arts = gdelt('(brazil OR brazilian) ' + group(GROUP_A[:4] + GROUP_B[:3]), '2d', 60)
    return world_items(arts, 6)


# ---------------------------------------------------------------- Central bank
def sgs(code, n=1):
    raw = get(f'https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados/ultimos/{n}?formato=json&_={int(time.time())}', accept='application/json')
    rows = json.loads(raw)
    return [{'date': r['data'], 'value': float(r['valor'])} for r in rows]


def indicadores():
    out = {}
    selic = sgs(432)[-1]
    out['selic'] = {'label': 'Selic meta', 'value': selic['value'], 'unit': '% a.a.', 'date': selic['date'], 'source': 'Banco Central do Brasil'}
    usd = sgs(1, 2)
    out['dolar'] = {'label': 'Dólar comercial', 'value': usd[-1]['value'], 'prev': usd[0]['value'] if len(usd) > 1 else None,
                    'unit': 'R$', 'date': usd[-1]['date'], 'source': 'Banco Central do Brasil'}
    ipca = sgs(13522)[-1]
    out['ipca12'] = {'label': 'IPCA em 12 meses', 'value': ipca['value'], 'unit': '%', 'date': ipca['date'], 'source': 'IBGE, via Banco Central'}
    return out


# ---------------------------------------------------------------- Prediction markets
ECON = re.compile(r'\b(fed|fomc|interest rate|rates?|inflation|cpi|recession|gdp|tariffs?|unemployment|jobs report|'
                  r'oil|opec|ecb|bank of england|boj|treasury|yield|s&p 500|nasdaq|dollar|debt ceiling|shutdown)\b', re.I)
NOT_ECON = re.compile(r'\b(bitcoin|ethereum|solana|crypto|memecoin|nba|nfl|mlb|nhl|soccer|football|ufc|oscars?|grammy|'
                      r'tweets?|elon|mrbeast|taylor swift|album|movie|box office)\b', re.I)


def mercados():
    url = 'https://gamma-api.polymarket.com/events?active=true&closed=false&order=volume24hr&ascending=false&limit=200'
    events = json.loads(get(url, accept='application/json'))
    out = []
    for ev in events:
        title = clean(ev.get('title', ''), 120)
        if not title or not ECON.search(title) or NOT_ECON.search(title):
            continue
        best = None
        live = [m for m in (ev.get('markets') or []) if not m.get('closed')]
        for m in live:
            try:
                outcomes = json.loads(m.get('outcomes') or '[]')
                prices = [float(p) for p in json.loads(m.get('outcomePrices') or '[]')]
            except (ValueError, TypeError):
                continue
            if len(outcomes) != len(prices) or not prices:
                continue
            if outcomes[:2] == ['Yes', 'No']:
                label = 'Yes' if len(live) == 1 else (m.get('groupItemTitle') or m.get('question') or '').strip()
                p = prices[0]
            else:
                i = max(range(len(prices)), key=lambda k: prices[k])
                label, p = outcomes[i], prices[i]
            if best is None or p > best[1]:
                best = (clean(label, 80), p)
        if not best or not best[0]:
            continue
        slug = ev.get('slug') or ''
        out.append({'title': title, 'leader': best[0], 'prob': round(best[1] * 100),
                    'volume24h': round(float(ev.get('volume24hr') or 0)),
                    'url': 'https://polymarket.com/event/' + slug if slug else 'https://polymarket.com',
                    'source': 'Polymarket'})
        if len(out) >= 6:
            break
    return out


# ---------------------------------------------------------------- Main
SOURCES = [('brasil', brasil), ('mundo', mundo), ('brasil_no_mundo', brasil_no_mundo),
           ('indicadores', indicadores), ('mercados', mercados)]


def main():
    try:
        with open(OUT, encoding='utf-8') as f:
            last = json.load(f)
    except (OSError, ValueError):
        last = {}
    data = {'updated': iso(NOW), 'status': {}}
    for name, fn in SOURCES:
        started = time.time()
        try:
            value = fn()
            if not value:
                raise RuntimeError('empty result')
            data[name] = value
            data['status'][name] = {'ok': True, 'at': iso(NOW), 'seconds': round(time.time() - started, 1)}
        except Exception as e:  # keep the last good data for this source
            data[name] = last.get(name, [] if name != 'indicadores' else {})
            prev = (last.get('status') or {}).get(name, {})
            data['status'][name] = {'ok': False, 'at': prev.get('at'), 'error': str(e)[:200]}
            print(f'{name}: {e}', file=sys.stderr)
        if name in ('mundo', 'brasil_no_mundo'):
            time.sleep(8)  # GDELT asks for about one request every five seconds
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    ok = sum(1 for s in data['status'].values() if s['ok'])
    print(f'radar updated {data["updated"]}: {ok}/{len(SOURCES)} sources ok')


if __name__ == '__main__':
    main()
