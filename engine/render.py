"""Write the latest radar into the published pages, so search engines and AI
answer engines read real headlines and numbers without running JavaScript.

Runs in GitHub Actions right after collect.py, on the copy of the site in
_site/. The page's own script still refreshes everything in the browser.
Standard library only.
"""
import html
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

SITE = 'https://nowhawk.com/'
OUT = sys.argv[1] if len(sys.argv) > 1 else '_site'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRT = timezone(timedelta(hours=-3))  # Brasília, no daylight saving time since 2019

data = json.load(open(os.path.join(ROOT, 'data', 'radar.json'), encoding='utf-8'))
updated = datetime.fromisoformat(data['updated'].replace('Z', '+00:00'))


def load_cj():
    """The hourly Resumo da conjuntura (engine/conjuntura.py); shown while it is less than 12 hours old."""
    try:
        c = json.load(open(os.path.join(ROOT, 'data', 'conjuntura.json'), encoding='utf-8'))
        t = datetime.fromisoformat(c['updated'].replace('Z', '+00:00'))
    except (OSError, ValueError, KeyError, AttributeError):
        return None, None
    if datetime.now(timezone.utc) - t > timedelta(hours=12) or len(c.get('itens') or []) < 3:
        return None, None
    return c, t


CJ, CJ_T = load_cj()


def esc(s):
    return html.escape(str('' if s is None else s), quote=True)


def safe_url(u):
    return u if re.match(r'^https?://', u or '') else '#'


def num(v, places, pt):
    s = f'{v:,.{places}f}'
    return s.replace(',', 'X').replace('.', ',').replace('X', '.') if pt else s


def stamp(iso, tz, pt):
    try:
        d = datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone(tz)
    except (AttributeError, ValueError):
        return ''
    same_day = abs((updated - d).total_seconds()) < 20 * 3600
    txt = d.strftime('%H:%M') if same_day else (d.strftime('%d/%m %H:%M') if pt else d.strftime('%d %b, %H:%M'))
    return f'<time datetime="{esc(iso)}">{txt}</time>'


def link(it, cls='', title=None):
    c = f' class="{cls}"' if cls else ''
    return f'<a{c} href="{esc(safe_url(it.get("url")))}" target="_blank" rel="noopener">{esc(title or it.get("title"))}</a>'


def fill(h, pattern, inner):
    new, n = re.subn(pattern, lambda m: m.group(1) + inner + m.group(2), h, count=1, flags=re.S)
    if not n:
        print('marker not found: ' + pattern, file=sys.stderr)
    return new


def render(path, lang):
    pt = lang != 'en'  # number and date style: Portuguese and Spanish write 1.234,56 and dd/mm
    h = open(path, encoding='utf-8').read()
    T = json.loads(re.search(r'const T = (\{.*?\});\n', h).group(1))
    tz = BRT if lang == 'pt' else timezone.utc
    br, wd = (data.get('brasil') or [])[:6], (data.get('mundo') or [])[:6]

    def li(it):
        return f'<li>{link(it)}<span class="rd-m">{esc(it.get("source"))}, {stamp(it.get("time"), tz, pt)}</span></li>'

    empty = f'<li class="rd-empty">{esc(T["rdEmpty"])}</li>'
    h = fill(h, r'(<ol class="rd-list" id="rd-br">).*?(</ol>)', ''.join(map(li, br)) or empty)
    h = fill(h, r'(<ol class="rd-list" id="rd-wd">).*?(</ol>)', ''.join(map(li, wd)) or empty)

    ind, rows = data.get('indicadores') or {}, []
    if ind.get('selic'):
        rows.append((T['selic'], num(ind['selic']['value'], 2, pt) + '%', f'{T["asOf"]} {ind["selic"]["date"]}'))
    if ind.get('dolar'):
        d, ch = ind['dolar'], ''
        if d.get('prev'):
            c = (d['value'] / d['prev'] - 1) * 100
            ch = ('+' if c >= 0 else '') + num(c, 2, pt) + f'% {T["vsPrev"]}, '
        rows.append((T['usd'], 'R$ ' + num(d['value'], 4, pt), ch + d['date']))
    if ind.get('ipca12'):
        rows.append((T['ipca'], num(ind['ipca12']['value'], 2, pt) + '%', f'{T["ipcaNote"]} {str(ind["ipca12"]["date"])[3:]}'))
    h = fill(h, r'(<div class="rd-ind" id="rd-ind">)(</div>)',
             ''.join(f'<div><span>{esc(a)}</span><b>{esc(b)}</b><small>{esc(c)}</small></div>' for a, b, c in rows))

    ex = data.get('expectativas') or {}
    fy = (ex.get('years') or [None])[0]
    frows = []
    for key, lbl, kind in (('Selic', T['fSelic'], 'pct'), ('IPCA', T['fIpca'], 'pct'), ('Câmbio', T['fUsd'], 'brl'), ('PIB Total', T['fGdp'], 'pct')):
        c = ((ex.get('anuais') or {}).get(key) or {}).get(fy) or {}
        if c.get('m') is not None:
            v = ('R$ ' + num(c['m'], 2, pt)) if kind == 'brl' else num(c['m'], 2, pt) + '%'
            frows.append((f'{lbl} {fy}', v, f'{T["fMed"]} {c.get("n")} {T["fResp"]}'))
    h = fill(h, r'(<div class="rd-ind" id="rd-fx">)(</div>)',
             ''.join(f'<div><span>{esc(a)}</span><b>{esc(b)}</b><small>{esc(c)}</small></div>' for a, b, c in frows))

    up = updated.astimezone(tz).strftime('%H:%M')
    h = fill(h, r'(<b id="rd-time">).*?(</b>)', up)
    h = fill(h, r'(<span id="hr-upd">).*?(</span>)', f'{esc(T["at"])} {up}')
    if lang == 'pt':  # the Portuguese home leads with Brazil: two Brazilian headlines, then the world
        top = (br[:2] + wd[:1] + br[2:3] + wd[1:3])[:3]
    else:
        top = sorted(wd[:3] + br[:3], key=lambda x: str(x.get('time')), reverse=True)[:3]
    dot = '<span class="new"></span>'
    hero = ''.join(f'<div class="bi"><div class="m">{dot if i < 2 else ""}{esc(it.get("source"))}, '
                   f'{stamp(it.get("time"), tz, pt)}</div>{link(it, "h")}</div>' for i, it in enumerate(top))
    if hero:
        h, n = re.subn(r'<div id="hero-radar"><div class="bi"><div class="h">[^<]*</div></div></div>',
                       lambda _: '<div id="hero-radar">' + hero + '</div>', h, count=1)
        if not n:
            print('marker not found: hero-radar', file=sys.stderr)
    if CJ:
        loc, now_l = CJ_T.astimezone(tz), datetime.now(tz)
        same = loc.date() == now_l.date()
        if lang == 'pt':
            upd = f'Por IA, atualizado às {loc:%H:%M}' if same else f'Por IA, atualizado em {loc:%d/%m} às {loc:%H:%M}'
        elif lang == 'es':
            upd = f'Por IA, actualizado a las {loc:%H:%M} UTC' if same else f'Por IA, actualizado el {loc:%d/%m} a las {loc:%H:%M} UTC'
        else:
            upd = f'AI summary, updated at {loc:%H:%M} UTC' if same else f'AI summary, updated {loc:%d %b}, {loc:%H:%M} UTC'
        # the Spanish summary exists since 20/12/2026; an older one falls back to English
        sfx = {'pt': '', 'en': '_en', 'es': '_es' if CJ.get('abertura_es') else '_en'}[lang]
        lab = {'pt': ('Por que importa:', 'O que acompanhar:'), 'es': ('Por qué importa:', 'Qué seguir:')}.get(
            lang, ('Why it matters:', 'What to watch:'))
        lis = ''.join(
            f'<li><a class="cj-t" href="{esc(safe_url(i.get("url")))}" target="_blank" rel="noopener">{esc(i.get("titulo" + sfx))}</a>'
            f'<p><b>{lab[0]}</b> {esc(i.get("por_que" + sfx))}</p><p><b>{lab[1]}</b> {esc(i.get("acompanhar" + sfx))}</p>'
            f'<span class="cj-s">{esc(i.get("fonte"))}, {stamp(i.get("hora"), tz, pt)}</span></li>' for i in CJ['itens'])
        h = h.replace('<details class="cj" id="cj" hidden>', '<details class="cj" id="cj">', 1)
        h = fill(h, r'(<span class="cj-u" id="cj-upd">).*?(</span>)', esc(upd))
        h = fill(h, r'(<p class="cj-ab" id="cj-ab">).*?(</p>)', esc(CJ.get('abertura' + sfx)))
        h = fill(h, r'(<ol class="cj-l" id="cj-l">).*?(</ol>)', lis)
    h = re.sub(r'"dateModified": "[^"]*"', f'"dateModified": "{data["updated"]}"', h, count=1)
    open(path, 'w', encoding='utf-8').write(h)
    print('rendered', path)


render(os.path.join(OUT, 'index.html'), 'pt')
render(os.path.join(OUT, 'en', 'index.html'), 'en')
if os.path.exists(os.path.join(OUT, 'es', 'index.html')):
    render(os.path.join(OUT, 'es', 'index.html'), 'es')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pages  # noqa: E402
ind_url = pages.build_indicadores(data, OUT, open(os.path.join(OUT, 'index.html'), encoding='utf-8').read())
exp_url = pages.build_expectativas(data, OUT, open(os.path.join(OUT, 'index.html'), encoding='utf-8').read())
try:  # dated archive (conjuntura days, past editions) and llms-full.txt; a failure here never stops the deploy
    import arquivo  # noqa: E402
    arq_rows, fresh, pub = arquivo.build_all(OUT, open(os.path.join(OUT, 'index.html'), encoding='utf-8').read(), data)
except Exception as e:  # pragma: no cover
    print('arquivo: ' + str(e)[:300], file=sys.stderr)
    arq_rows, fresh, pub = [], [], {}
try:  # release pages (Boletim Focus, IPCA, Copom, agenda) and the free box for other sites
    import divulgacoes  # noqa: E402
    dv_rows, dv_fresh = divulgacoes.build_all(OUT, open(os.path.join(OUT, 'index.html'), encoding='utf-8').read(), data)
    arq_rows += dv_rows
    fresh += dv_fresh
    with open(os.path.join(OUT, 'llms-full.txt'), 'a', encoding='utf-8') as f:
        f.write(divulgacoes.llms_extra(datetime.now(BRT).date(), data))
except Exception as e:  # pragma: no cover
    print('divulgacoes: ' + str(e)[:300], file=sys.stderr)
try:  # articles published first on nowhawk.com (approved texts), linked to their LinkedIn and YouTube versions
    import artigos  # noqa: E402
    at_rows, at_fresh = artigos.build_all(OUT, open(os.path.join(OUT, 'index.html'), encoding='utf-8').read())
    arq_rows += at_rows
    fresh += at_fresh
except Exception as e:  # pragma: no cover
    print('artigos: ' + str(e)[:300], file=sys.stderr)
try:  # /radar-executivo/: what an executive news radar is (approved text)
    import radar_executivo  # noqa: E402
    rx_rows, rx_fresh = radar_executivo.build_all(OUT, open(os.path.join(OUT, 'index.html'), encoding='utf-8').read())
    arq_rows += rx_rows
    fresh += rx_fresh
except Exception as e:  # pragma: no cover
    print('radar_executivo: ' + str(e)[:300], file=sys.stderr)
try:  # sample brief and sector pages, from the editions in data/briefs/
    import setores  # noqa: E402
    past = (lambda slug: arquivo.editions_list(pub.get(slug))) if pub else None
    sx_urls = setores.build_all(OUT, open(os.path.join(OUT, 'index.html'), encoding='utf-8').read(), past)
except Exception as e:  # pragma: no cover
    print('setores: ' + str(e)[:300], file=sys.stderr)
    sx_urls = []

# sitemap: every page with the time its content last changed, so engines can trust lastmod
day = updated.strftime('%Y-%m-%dT%H:%M:%SZ')


def row(u, lm, freq, prio, alts=None):
    a = ''
    if alts:
        pt, en = alts[0], alts[1]
        es = alts[2] if len(alts) > 2 else None
        a = (f'<xhtml:link rel="alternate" hreflang="pt-BR" href="{pt}"/><xhtml:link rel="alternate" hreflang="en" href="{en}"/>'
             + (f'<xhtml:link rel="alternate" hreflang="es" href="{es}"/>' if es else '') +
             f'<xhtml:link rel="alternate" hreflang="x-default" href="{pt}"/>')
    return (f'<url><loc>{u}</loc>' + (f'<lastmod>{lm}</lastmod>' if lm else '') +
            f'<changefreq>{freq}</changefreq><priority>{prio}</priority>{a}</url>')


focus_day = ((data.get('expectativas') or {}).get('date') or '')[:10] or None
HOMES = (SITE, SITE + 'en/', SITE + 'es/') if os.path.exists(os.path.join(OUT, 'es', 'index.html')) else (SITE, SITE + 'en/')
urls = row(SITE, day, 'hourly', '1.0', HOMES) + row(SITE + 'en/', day, 'hourly', '0.8', HOMES)
if len(HOMES) > 2:
    urls += row(SITE + 'es/', day, 'hourly', '0.8', HOMES)
urls += row(ind_url, day, 'hourly', '0.9')
if exp_url:
    urls += row(exp_url, focus_day, 'weekly', '0.9')
urls += ''.join(row(u, lm, fq, pr) for u, fq, pr, lm in sx_urls)
urls += ''.join(row(u, lm, fq, pr, alts) for u, fq, pr, lm, alts in arq_rows)
urls += row(f'{SITE}privacidade/', '2026-12-20', 'yearly', '0.2')
if os.path.exists(os.path.join(OUT, 'termos', 'index.html')):
    urls += row(f'{SITE}termos/', '2026-12-20', 'yearly', '0.2')
open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8').write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
    'xmlns:xhtml="http://www.w3.org/1999/xhtml">' + urls + '</urlset>\n')
# pages that are new or changed today, for engine/indexnow.py (kept outside the published folder)
try:
    json.dump(fresh, open(os.path.join(os.environ.get('RUNNER_TEMP') or '/tmp', 'nowhawk-fresh.json'), 'w'))
except OSError:
    pass
print('sitemap', day)
# feed, icon files and the head links; the pages are already complete, so an error here never stops the site
try:
    import feed
    feed.build(OUT)
except Exception as e:  # pragma: no cover
    print('feed: ' + str(e)[:300], file=sys.stderr)
