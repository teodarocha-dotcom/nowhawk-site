"""Last step of the build, over the finished pages:
1. /feed.xml (RSS): articles, hourly-summary days, Boletim Focus and IPCA pages, with the titles and descriptions the pages already have;
2. the feed address in the head of every page, so readers and search engines find it;
3. the icon as real files in the root (search engines do not use an icon embedded in the page)."""
import html, os, re, shutil
from datetime import datetime, timezone
from email.utils import format_datetime

SITE = 'https://nowhawk.com/'
HERE = os.path.dirname(os.path.abspath(__file__))
KINDS = [(r'^artigos/[^/]+/$', 20), (r'^conjuntura/\d{4}-\d\d-\d\d/$', 14), (r'^boletim-focus/\d{4}-\d\d-\d\d/$', 6), (r'^ipca/\d{4}-\d\d/$', 3)]
ICONS = ('<link rel="icon" href="/favicon.ico" sizes="48x48">\n<link rel="icon" href="/favicon.svg" type="image/svg+xml">\n'
         '<link rel="icon" href="/assets/favicon-96.png" type="image/png" sizes="96x96">')
FEED_LINK = f'<link rel="alternate" type="application/rss+xml" title="NowHawk" href="{SITE}feed.xml">'


def when(text):
    text = (text or '')[:20]
    for f in ('%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%d'):
        try:
            return datetime.strptime(text, f).replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    return None


def build(out):
    sm = open(os.path.join(out, 'sitemap.xml'), encoding='utf-8').read()
    pages = re.findall(r'<url><loc>' + re.escape(SITE) + r'([^<]*)</loc>(?:<lastmod>([^<]*)</lastmod>)?', sm)
    items = []
    for rx, keep in KINDS:
        found = []
        for path, lm in pages:
            if not re.match(rx, path):
                continue
            d = re.search(r'\d{4}-\d\d-\d\d', path)
            t = when(lm) or when(d.group(0) if d else '')
            if t:
                found.append((t, path))
        items += sorted(found, reverse=True)[:keep]
    rows = []
    for t, path in sorted(items, reverse=True):
        src = open(os.path.join(out, path, 'index.html'), encoding='utf-8').read()
        title = html.unescape(re.search(r'<title>(.*?)</title>', src, re.S).group(1)).replace(' | NowHawk', '').strip()
        desc = re.search(r'<meta name="description" content="([^"]*)"', src)
        desc = html.unescape(desc.group(1)) if desc else ''
        rows.append(f'<item><title>{html.escape(title)}</title><link>{SITE}{path}</link><guid isPermaLink="true">{SITE}{path}</guid>'
                    f'<pubDate>{format_datetime(t)}</pubDate><description>{html.escape(desc)}</description></item>')
    now = when(pages[0][1]) or datetime.now(timezone.utc)
    with open(os.path.join(out, 'feed.xml'), 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
                f'<title>NowHawk</title><link>{SITE}</link><atom:link href="{SITE}feed.xml" rel="self" type="application/rss+xml"/>'
                '<description>Saiba antes da reunião.</description><language>pt-BR</language>'
                f'<lastBuildDate>{format_datetime(now)}</lastBuildDate><image><url>{SITE}assets/logo.png</url><title>NowHawk</title><link>{SITE}</link></image>'
                + ''.join(rows) + '</channel></rss>\n')
    for name in ('favicon.ico', 'favicon.svg'):
        shutil.copy(os.path.join(HERE, '..', 'assets', name), os.path.join(out, name))
    done = 0
    for d, _, fs in os.walk(out):
        for f in fs:
            if not f.endswith('.html'):
                continue
            p = os.path.join(d, f)
            s = open(p, encoding='utf-8').read()
            n = re.sub(r'<link rel="icon" href="data:[^"]*">', ICONS, s, count=1)
            if FEED_LINK not in n:
                n = re.sub(r'(<link rel="canonical" href="[^"]*">)', lambda m: m.group(1) + '\n' + FEED_LINK, n, count=1)
            if n != s:
                open(p, 'w', encoding='utf-8').write(n)
                done += 1
    print(f'feed: {len(rows)} itens; cabeçalho atualizado em {done} páginas')
