"""Permanent, dated pages that search engines and AI assistants can cite.

- /conjuntura/ and /conjuntura/AAAA-MM-DD/: every hourly Resumo da conjuntura of a day, newest
  first, each fact with why it matters, what to watch and its source. English twins live at
  /en/big-picture/ and /en/big-picture/YYYY-MM-DD/.
- /setores/<setor>/AAAA-MM-DD/: each Morning Brief edition, published the day after it was sent,
  so the day's brief stays with the subscribers.
- llms-full.txt: the current numbers, the latest summary and the latest public editions in plain text.

Built at every deploy from data/conjuntura/ and data/briefs/ (public content only: headlines, why
each matters and the source; never reader data). Standard library only.
"""
import json
import os
import re
from datetime import date, datetime, timedelta, timezone

import brief
import setores
from pages import BRT, CSS, ENDERECO_LD, ENDERECO_RODAPE, SITE, esc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAYS = os.path.join(ROOT, 'data', 'conjuntura')
MESES_EN = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November',
            'December']
DIAS_EN = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

TXT = {
    'pt': {
        'lang': 'pt-BR', 'locale': 'pt_BR', 'og': 'og-pt-3.png', 'base': 'conjuntura/', 'home': '/', 'buy': 'Receber grátis',
        'hub_title': 'Resumo de notícias do dia: economia e negócios no Brasil | NowHawk',
        'hub_h1': 'Resumo da conjuntura.',
        'hub_lead': 'Os três fatos das últimas horas que mais importam para quem dirige empresas no Brasil, cada um com o motivo, '
                    'o que acompanhar e a fonte. Escrito a cada hora, das 6h às 22h (Brasília), pela IA do NowHawk.',
        'hub_desc': 'O resumo da conjuntura, a cada hora: os três fatos do Brasil e do mundo que mais importam para as empresas, com o motivo, '
                    'o que acompanhar e a fonte de cada um. Resumos de todos os dias.',
        'latest': 'O resumo mais recente', 'past': 'Dias anteriores', 'crumb': 'Resumo da conjuntura',
        'day_title': 'Resumo da conjuntura, {d} | NowHawk',
        'day_h1': 'Resumo da conjuntura de {d}.',
        'day_lead': 'Os fatos do Brasil e do mundo que mais importaram para as empresas neste dia, escolhidos a cada hora pela IA '
                    'do NowHawk, só com o que as fontes publicaram. Cada fato tem a sua fonte.',
        'count': '{n} resumos, das {a} às {b} (Brasília).', 'count1': 'Um resumo, às {a} (Brasília).',
        'why': 'Por que importa', 'watch': 'O que acompanhar', 'read': 'Ler na fonte',
        'same': 'Os fatos deste resumo seguiram nos resumos seguintes, acima.',
        'prev': '← {d}', 'next': '{d} →', 'all': 'Todos os dias',
        'note': 'Informação e análise de notícias públicas, não recomendação de investimento.',
        'box_h': 'Quer isso para o seu setor?',
        'box_p': 'O Morning Brief traz, todo dia útil antes das 7h, os 3 sinais que mais importam para o seu setor, '
                 'com o motivo e a fonte de cada um. Grátis, sem cartão e sem prazo para acabar.',
        'box_a': 'Para empresas', 'box_href': '/#teams', 'try': 'Receber grátis', 'try_href': '/#teste',
        'at': 'às', 'alt': 'English',
        'headline': 'Resumo da conjuntura de {d}', 'day_link': 'Ver todos os resumos do dia',
    },
    'en': {
        'lang': 'en', 'locale': 'en_US', 'og': 'og-en-3.png', 'base': 'en/big-picture/', 'home': '/en/', 'buy': 'Get it free',
        'hub_title': "Brazil business news in English, hour by hour | NowHawk",
        'hub_h1': "Brazil's big picture.",
        'hub_lead': 'The three developments of the last hours that matter most to people who run businesses in Brazil, each with '
                    'why it matters, what to watch and its source. Written every hour from 06:00 to 22:00 (Brasília time) by '
                    "NowHawk's AI.",
        'hub_desc': "Brazil's big picture in English: every hour, the three developments that matter most to business, with why each "
                    'matters, what to watch and its source. Every day kept.',
        'latest': 'The latest summary', 'past': 'Earlier days', 'crumb': 'Big picture',
        'day_title': "Brazil's big picture, {d} | NowHawk",
        'day_h1': "Brazil's big picture on {d}.",
        'day_lead': "The developments in Brazil and the world that mattered most to business on this day, chosen every hour by "
                    "NowHawk's AI using only what the sources published. Every fact has its source.",
        'count': '{n} summaries, from {a} to {b} (Brasília time).', 'count1': 'One summary, at {a} (Brasília time).',
        'why': 'Why it matters', 'watch': 'What to watch', 'read': 'Read at the source',
        'same': 'The facts of this summary stayed in the later summaries, above.',
        'prev': '← {d}', 'next': '{d} →', 'all': 'All days',
        'note': 'Information and analysis of public news, not investment advice.',
        'box_h': 'Want this for your sector?',
        'box_p': 'The Morning Brief brings the 3 signals that matter most to your sector, every weekday before 7:00 '
                 'Brasília time, each with why it matters and its source. In Portuguese. Free, no card, no end date.',
        'box_a': 'For companies', 'box_href': '/en/#teams', 'try': 'Get it free', 'try_href': '/en/#teste',
        'at': 'at', 'alt': 'Português',
        'headline': "Brazil's big picture on {d}", 'day_link': "See all of the day's summaries",
    },
}

FOOT_EN = ('<footer class="foot"><div class="w">' + ENDERECO_RODAPE.replace('Endereço comercial', 'Business address').replace('CEP&nbsp;01452-001', '01452-001, Brazil') + '<span>© 2026 NowHawk. All rights reserved.</span>'
           '<nav aria-label="Footer"><a href="/en/">Home</a><a href="/en/#radar">Live radar</a><a href="/en/big-picture/">Big picture</a>'
           '<a href="/exemplo/">Sample brief</a><a href="/setores/">Sectors</a><a href="/en/brazil-interest-rate/">Interest rate</a><a href="/en/brazil-inflation-rate/">Inflation</a>'
           '<a href="/en/brazil-economic-forecast/">Forecast</a><a href="/en/brazil-economic-calendar/">Calendar</a>'
           '<a href="/en/#start">Pricing</a><a href="/termos/">Terms</a><a href="/privacidade/">Privacy</a><a href="/">Português</a><a href="https://www.youtube.com/@nowhawk" rel="me noopener">YouTube</a><a href="https://www.linkedin.com/company/nowhawk/" rel="me noopener">LinkedIn</a><a href="https://www.instagram.com/nowhawkintelligence/" rel="me noopener">Instagram</a></nav>'
           '<span class="cr">Site by NeuroplianceLAB</span></div></footer>')


# ---------------------------------------------------------------- dates
def utc(iso):
    try:
        return datetime.fromisoformat((iso or '').replace('Z', '+00:00'))
    except ValueError:
        return None


def day_long(d, lang):
    if lang == 'en':
        return f'{DIAS_EN[d.weekday()]}, {d.day} {MESES_EN[d.month - 1]} {d.year}'
    return f'{brief.long_date(d)} de {d.year}'


def day_short(d, lang):
    if lang == 'en':
        return f'{d.day} {MESES_EN[d.month - 1]} {d.year}'
    return f'{d.day} de {brief.MONTHS[d.month - 1]} de {d.year}'


def hhmm(iso):
    t = utc(iso)
    return t.astimezone(BRT).strftime('%H:%M') if t else ''


def iso_z(t):
    return t.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def safe(u):
    return u if re.match(r'^https?://', u or '') else '#'


# ---------------------------------------------------------------- data
def conj_days():
    """[(date, [records oldest first])], newest day first. Only days with at least one complete summary."""
    out = []
    if not os.path.isdir(DAYS):
        return out
    for f in sorted(os.listdir(DAYS), reverse=True):
        m = re.match(r'^(\d{4}-\d{2}-\d{2})\.json$', f)
        if not m:
            continue
        try:
            recs = json.load(open(os.path.join(DAYS, f), encoding='utf-8'))
        except (OSError, ValueError):
            continue
        recs = sorted((r for r in recs if isinstance(r, dict) and len(r.get('itens') or []) >= 3 and utc(r.get('updated'))),
                      key=lambda r: r['updated'])
        if recs:
            out.append((date.fromisoformat(m.group(1)), recs))
    return out


def f(rec, key, lang):
    return (rec.get(key + '_en') if lang == 'en' else None) or rec.get(key) or ''


# ---------------------------------------------------------------- page frame
# Daily pages built by the robots stay on the site but out of search results: a young domain should be known by its main pages.
FORA_DA_BUSCA = 'noindex, follow'


def head(lang, title, desc, url, alt_url, ld, icon_tag, kind='website', extra_css='', robots='index, follow, max-image-preview:large, max-snippet:-1'):
    T = TXT[lang]
    ld_txt = json.dumps(ld, ensure_ascii=False).replace('</', '<\\/')
    alts = ''
    if alt_url:
        pt, en = (url, alt_url) if lang == 'pt' else (alt_url, url)
        alts = (f'<link rel="alternate" hreflang="pt-BR" href="{pt}">\n<link rel="alternate" hreflang="en" href="{en}">\n'
                f'<link rel="alternate" hreflang="x-default" href="{pt}">')
    else:
        alts = f'<link rel="alternate" hreflang="{T["lang"]}" href="{url}">'
    return f'''<!DOCTYPE html>
<html lang="{T['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src https://cloud.umami.is; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self' https://gateway.umami.is; form-action 'self'; base-uri 'self'; object-src 'none'; frame-src 'none'; upgrade-insecure-requests">
<meta name="referrer" content="strict-origin-when-cross-origin">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{url}">
{alts}
<meta property="og:type" content="{kind}">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="NowHawk">
<meta property="og:locale" content="{T['locale']}">
<meta property="og:title" content="{esc(title.split(' | ')[0])}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{SITE}assets/{T['og']}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITE}assets/{T['og']}">
<meta name="theme-color" content="#1534C9">
{icon_tag}
<link rel="apple-touch-icon" href="{SITE}assets/apple-touch-icon.png">
<link rel="preload" href="/assets/fonts/instrument-serif-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/instrument-sans-var.woff2" as="font" type="font/woff2" crossorigin>
<style>{CSS}{setores.EXTRA_CSS}{extra_css}</style>
<script type="application/ld+json">{ld_txt}</script>
<script defer src="https://cloud.umami.is/script.js" data-website-id="e9d4a90c-9717-4183-8d10-47822b18810d" data-domains="nowhawk.com,www.nowhawk.com"></script>
</head>
<body>
<header class="top"><div class="w"><a class="brand" href="{T['home']}">{setores.brand_mark[0]}NowHawk</a><a class="cta" href="{T['try_href']}">{T['buy']}</a></div></header>
'''


def tail(lang, extra=''):
    T = TXT[lang]
    return (f'<aside class="box" aria-labelledby="box-t" style="margin-top:48px"><h2 id="box-t">{T["box_h"]}</h2><p>{T["box_p"]}</p>'
            f'<a class="btn" href="{T["try_href"]}">{T["try"]}</a><a class="try" href="{T["box_href"]}">{T["box_a"]}</a></aside>{extra}\n</main>\n'
            f'{setores.FOOT if lang == "pt" else FOOT_EN}\n</body>\n</html>\n')


ORG = {'@type': 'Organization', '@id': SITE + '#org', 'name': 'NowHawk', 'url': SITE, 'address': ENDERECO_LD,
       'sameAs': ['https://www.instagram.com/nowhawkintelligence/', 'https://www.linkedin.com/company/nowhawk/', 'https://www.youtube.com/@nowhawk'],
       'founder': {'@type': 'Person', 'name': 'Tenório Rocha', 'url': SITE + 'quem-faz/'}}


# ---------------------------------------------------------------- conjuntura
def items_html(its, lang):
    T = TXT[lang]
    out = []
    for i in its:
        u = esc(safe(i.get('url')))
        when = hhmm(i.get('hora'))
        meta = esc(i.get('fonte') or '') + (f', {when}' if when else '')
        out.append(f'<li><p class="m"><i class="mid" aria-hidden="true"></i>{meta}</p>'
                   f'<a class="t" href="{u}" target="_blank" rel="noopener">{esc(f(i, "titulo", lang))}</a>'
                   f'<p class="pq"><b>{T["why"]}:</b> {esc(f(i, "por_que", lang))}</p>'
                   f'<p class="pq"><b>{T["watch"]}:</b> {esc(f(i, "acompanhar", lang))}</p>'
                   f'<p class="ln"><a href="{u}" target="_blank" rel="noopener">{T["read"]}</a></p></li>')
    return '<ol class="sigs">' + ''.join(out) + '</ol>'


def day_sections(recs, lang, latest_only=False):
    """Newest summary first; each fact shown once, in the latest summary that carried it."""
    T, seen, out = TXT[lang], set(), []
    for r in reversed(recs):
        new = []
        for i in r['itens']:
            k = i.get('url') or i.get('titulo')
            if k not in seen:
                seen.add(k)
                new.append(i)
        t = hhmm(r['updated'])
        body = items_html(new, lang) if new else f'<p class="same">{T["same"]}</p>'
        out.append(f'<section class="day" id="h{t.replace(":", "")}" aria-label="{t}">'
                   f'<h2><time datetime="{esc(r["updated"])}">{t}</time></h2>'
                   f'<p class="ab">{esc(f(r, "abertura", lang))}</p>{body}</section>')
        if latest_only:
            break
    return ''.join(out)


def conj_url(lang, d=None):
    return SITE + TXT[lang]['base'] + (d.isoformat() + '/' if d else '')


def citations(recs):
    seen, out = set(), []
    for r in recs:
        for i in r['itens']:
            u = i.get('url')
            if u and re.match(r'^https?://', u) and u not in seen:
                seen.add(u)
                out.append(u)
    return out


def build_conj_day(days, idx, lang, out_dir, icon_tag):
    T = TXT[lang]
    d, recs = days[idx]
    url, alt = conj_url(lang, d), conj_url('en' if lang == 'pt' else 'pt', d)
    ds = day_short(d, lang)
    first, last = recs[0], recs[-1]
    title = T['day_title'].format(d=ds)
    desc = f(last, 'abertura', lang)
    count = (T['count'].format(n=len(recs), a=hhmm(first['updated']), b=hhmm(last['updated'])) if len(recs) > 1
             else T['count1'].format(a=hhmm(first['updated'])))
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'Article', '@id': url + '#article', 'url': url, 'mainEntityOfPage': url,
         'headline': T['headline'].format(d=ds), 'description': desc, 'inLanguage': T['lang'],
         'datePublished': first['updated'], 'dateModified': last['updated'],
         'author': ORG, 'publisher': ORG, 'isPartOf': {'@id': SITE + '#website'},
         'image': f'{SITE}assets/{T["og"]}', 'isAccessibleForFree': True,
         'about': ['Brasil', 'economia', 'política', 'negócios'] if lang == 'pt' else ['Brazil', 'economy', 'politics', 'business'],
         'citation': citations(recs)[:30],
         'breadcrumb': {'@id': url + '#crumbs'}},
        setores.crumbs_ld(url, [('Início' if lang == 'pt' else 'Home', SITE + ('' if lang == 'pt' else 'en/')),
                                (T['crumb'], conj_url(lang)), (ds, url)]),
    ]}
    nav = []
    if idx + 1 < len(days):
        nav.append(f'<a href="{conj_url(lang, days[idx + 1][0])}" rel="prev">{T["prev"].format(d=day_short(days[idx + 1][0], lang))}</a>')
    nav.append(f'<a href="{conj_url(lang)}">{T["all"]}</a>')
    if idx > 0:
        nav.append(f'<a href="{conj_url(lang, days[idx - 1][0])}" rel="next">{T["next"].format(d=day_short(days[idx - 1][0], lang))}</a>')
    dl = day_long(d, lang)
    crumbs = (f'<nav class="crumbs" aria-label="{"Você está em" if lang == "pt" else "You are here"}"><a href="{T["home"]}">'
              f'{"Início" if lang == "pt" else "Home"}</a> / <a href="{conj_url(lang)}">{T["crumb"]}</a> / {esc(ds)}</nav>')
    page = head(lang, title, desc, url, None, ld, icon_tag, 'article', **({'robots': FORA_DA_BUSCA} if lang == 'en' else {})) + f'''<main class="w">
{crumbs}
<h1>{esc(T['day_h1'].format(d=ds))}</h1>
<p class="lead">{T['day_lead']}</p>
<p class="note">{esc(dl[0].upper() + dl[1:])}. {count} {T['note']} <a href="{alt}" hreflang="{'en' if lang == 'pt' else 'pt-BR'}">{T['alt']}</a></p>
{day_sections(recs, lang)}
<nav class="pn" aria-label="{'Outros dias' if lang == 'pt' else 'Other days'}">{''.join(nav)}</nav>
''' + tail(lang)
    setores.write(out_dir, TXT[lang]['base'] + d.isoformat(), page)
    return url, iso_z(utc(last['updated']))


def build_conj_hub(days, lang, out_dir, icon_tag):
    T = TXT[lang]
    url, alt = conj_url(lang), conj_url('en' if lang == 'pt' else 'pt')
    d0, recs0 = days[0]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'CollectionPage', '@id': url + '#page', 'url': url, 'name': T['hub_title'], 'description': T['hub_desc'],
         'inLanguage': T['lang'], 'isPartOf': {'@id': SITE + '#website'}, 'publisher': ORG, 'dateModified': recs0[-1]['updated'],
         'breadcrumb': {'@id': url + '#crumbs'},
         'mainEntity': {'@type': 'ItemList', 'itemListElement': [
             {'@type': 'ListItem', 'position': i + 1, 'name': T['headline'].format(d=day_short(d, lang)), 'url': conj_url(lang, d)}
             for i, (d, _) in enumerate(days[:60])]}},
        setores.crumbs_ld(url, [('Início' if lang == 'pt' else 'Home', SITE + ('' if lang == 'pt' else 'en/')), (T['crumb'], url)]),
    ]}
    lis = ''.join(
        f'<li><a href="{conj_url(lang, d)}"><b>{esc(day_long(d, lang))}</b><span>{esc(f(recs[-1], "abertura", lang))}</span></a></li>'
        for d, recs in days)
    latest = recs0[-1]
    page = head(lang, T['hub_title'], T['hub_desc'], url, alt, ld, icon_tag) + f'''<main class="w">
<nav class="crumbs" aria-label="{"Você está em" if lang == "pt" else "You are here"}"><a href="{T["home"]}">{"Início" if lang == "pt" else "Home"}</a> / {T['crumb']}</nav>
<h1>{T['hub_h1']}</h1>
<p class="lead">{T['hub_lead']}</p>
<p class="note">{T['note']} <a href="{alt}" hreflang="{'en' if lang == 'pt' else 'pt-BR'}">{T['alt']}</a></p>
<section class="sec" aria-labelledby="l-t"><h2 id="l-t">{T['latest']}</h2>
<p class="note">{esc(day_long(d0, lang))}, {T['at']} {hhmm(latest['updated'])} (Brasília). <a href="{conj_url(lang, d0)}">{esc(T['day_link'])}</a></p>
{day_sections(recs0, lang, latest_only=True)}</section>
<section class="sec" aria-labelledby="p-t"><h2 id="p-t">{T['past'] if len(days) > 1 else T['all']}</h2>
<ul class="days">{lis}</ul></section>
''' + tail(lang)
    setores.write(out_dir, TXT[lang]['base'].rstrip('/'), page)
    return url, iso_z(utc(latest['updated']))


# ---------------------------------------------------------------- sector editions
def visible_since(rec):
    """An edition goes public at 00:00 (Brasília) on the day after it was sent."""
    d = date.fromisoformat(rec['date']) + timedelta(days=1)
    return datetime(d.year, d.month, d.day, tzinfo=BRT)


def public_editions(eds, today):
    """slug -> real editions sent before today, newest first."""
    return {s: [r for r in recs if r.get('kind') == 'edicao' and r.get('date', '') < today] for s, recs in eds.items()}


def ed_url(slug, d):
    return f'{SITE}setores/{slug}/{d}/'


def build_edition(slug, recs, idx, out_dir, icon_tag, mark):
    rec = recs[idx]
    name = brief.SECTOR[slug][1]
    d = date.fromisoformat(rec['date'])
    ds, dl = day_short(d, 'pt'), day_long(d, 'pt')
    url = ed_url(slug, rec['date'])
    title = f'Morning Brief de {name}, {ds} | NowHawk'
    desc = (rec.get('abertura') or '').strip() or f'O Morning Brief de {name} de {ds}, com a fonte de cada sinal.'
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'Article', '@id': url + '#article', 'url': url, 'mainEntityOfPage': url,
         'headline': f'Morning Brief de {name}: {ds}', 'description': desc, 'inLanguage': 'pt-BR',
         'datePublished': iso_z(visible_since(rec)), 'dateModified': iso_z(visible_since(rec)),
         'author': ORG, 'publisher': ORG, 'isPartOf': {'@id': SITE + '#website'}, 'image': f'{SITE}assets/og-pt-3.png',
         'isAccessibleForFree': True, 'about': name,
         'citation': [s['url'] for s in rec['sinais'] if re.match(r'^https?://', s.get('url') or '')],
         'breadcrumb': {'@id': url + '#crumbs'}},
        setores.crumbs_ld(url, [('Início', SITE), ('Setores', SITE + 'setores/'), (name, f'{SITE}setores/{slug}/'), (ds, url)]),
    ]}
    nav = []
    if idx + 1 < len(recs):
        nav.append(f'<a href="{ed_url(slug, recs[idx + 1]["date"])}" rel="prev">← {esc(day_short(date.fromisoformat(recs[idx + 1]["date"]), "pt"))}</a>')
    nav.append(f'<a href="/setores/{slug}/">{esc(name)}: todas as edições</a>')
    if idx > 0:
        nav.append(f'<a href="{ed_url(slug, recs[idx - 1]["date"])}" rel="next">{esc(day_short(date.fromisoformat(recs[idx - 1]["date"]), "pt"))} →</a>')
    page = setores.head(title, desc, url, ld, icon_tag, f'Morning Brief de {name}, {ds}').replace(
        '<meta property="og:type" content="website">', '<meta property="og:type" content="article">').replace(
        'content="index, follow, max-image-preview:large, max-snippet:-1"', f'content="{FORA_DA_BUSCA}"') + f'''<main class="w">
<nav class="crumbs" aria-label="Você está em"><a href="/">Início</a> / <a href="/setores/">Setores</a> / <a href="/setores/{slug}/">{esc(name)}</a> / {esc(ds)}</nav>
<h1>Morning Brief de {esc(name)}, {esc(dl)}.</h1>
<p class="lead">Os sinais do dia, o motivo de cada um e a fonte. Cada edição aparece aqui no dia útil seguinte.</p>
{setores.card(rec, mark)}
<p class="note">Informação e análise de notícias públicas, não recomendação de investimento.</p>
<nav class="pn" aria-label="Outras edições">{''.join(nav)}</nav>
<aside class="box" aria-labelledby="box-t" style="margin-top:48px"><h2 id="box-t">Receba a de amanhã antes das 7h.</h2><p>{setores.PRICE}</p><a class="btn" href="/?setor={slug}#teste">Receber grátis</a><a class="try" href="/#teams">Para empresas</a></aside>
</main>
{setores.FOOT}
</body>
</html>
'''
    setores.write(out_dir, f'setores/{slug}/{rec["date"]}', page)
    return url, iso_z(visible_since(rec))


def editions_list(recs, limit=10):
    """The 'Edições anteriores' block for a sector page."""
    if not recs:
        return ''
    slug = recs[0]['sector']
    lis = ''.join(
        f'<li><a href="{ed_url(slug, r["date"])}"><b>{esc(day_long(date.fromisoformat(r["date"]), "pt"))}</b>'
        f'<span>{esc((r["sinais"][0].get("titulo") or "").strip())}</span></a></li>' for r in recs[:limit])
    return (f'<section class="sec" aria-labelledby="ed-t"><h2 id="ed-t">Edições anteriores</h2>'
            f'<p>Cada edição fica pública no dia seguinte ao envio.</p><ul class="days">{lis}</ul></section>')


# ---------------------------------------------------------------- llms-full.txt
def llms_full(out_dir, data, days, pub):
    base = open(os.path.join(ROOT, 'llms.txt'), encoding='utf-8').read().rstrip()
    L = [base, '', '---', '', '# Full text, rebuilt at every update', '',
         f'Built {iso_z(datetime.now(timezone.utc))}. Everything below is also on the pages linked, with sources.', '']
    ind = data.get('indicadores') or {}
    if ind:
        L += ['## Brazil key numbers now', '']
        for k, v in ind.items():
            L.append(f'- {v.get("label")}: {v.get("value")} {v.get("unit", "")} ({v.get("date")}, source: {v.get("source")})')
        L += ['', f'More: {SITE}indicadores/', '']
    e = data.get('expectativas') or {}
    if e.get('anuais'):
        L += [f'## What the market expects (Banco Central do Brasil, Focus survey of {e.get("date")}, medians)', '']
        for k in ('Selic', 'IPCA', 'Câmbio', 'PIB Total'):
            row = e['anuais'].get(k) or {}
            vals = ', '.join(f'{y}: {row[y]["m"]}' for y in (e.get('years') or []) if row.get(y) and row[y].get('m') is not None)
            if vals:
                L.append(f'- {k}: {vals}')
        L += ['', f'More: {SITE}expectativas/', '']
    if days:
        d, recs = days[0]
        r = recs[-1]
        L += [f'## Latest big-picture summary ({hhmm(r["updated"])} Brasília time, {day_short(d, "en")})', '',
              r.get('abertura_en') or r.get('abertura'), '']
        for i in r['itens']:
            L.append(f'- {i.get("titulo_en") or i.get("titulo")} ({i.get("fonte")}, {i.get("url")})')
            L.append(f'  Why it matters: {i.get("por_que_en") or i.get("por_que")}')
            L.append(f'  What to watch: {i.get("acompanhar_en") or i.get("acompanhar")}')
        L += ['', f'In Portuguese: {conj_url("pt", d)} | In English: {conj_url("en", d)}', '']
        L += ['## Big-picture archive (one page per day, Portuguese and English)', '']
        L += [f'- {day_short(dd, "en")}: {conj_url("pt", dd)} | {conj_url("en", dd)}' for dd, _ in days[:30]]
        L.append('')
    if any(pub.values()):
        L += ['## Morning Brief, latest public edition per sector (in Portuguese; each edition goes public the day after it is sent)', '']
        for s in brief.SECTORS:
            recs = pub.get(s[0]) or []
            if not recs:
                continue
            r = recs[0]
            L += [f'### {s[1]}, {r["date"]}: {ed_url(s[0], r["date"])}', '', (r.get('abertura') or '').strip(), '']
            for g in r['sinais']:
                L.append(f'- [peso {g.get("peso")}/5] {g.get("titulo")} ({g.get("fonte")}, {g.get("url")})')
                L.append(f'  Por que importa: {g.get("por_que")}')
            L.append('')
    open(os.path.join(out_dir, 'llms-full.txt'), 'w', encoding='utf-8').write('\n'.join(L).rstrip() + '\n')
    print('built', SITE + 'llms-full.txt')


# ---------------------------------------------------------------- all
def build_all(out_dir, home_html, data):
    """Returns (sitemap rows [(url, changefreq, priority, lastmod, alternates)], urls new or changed today)."""
    icon_tag, mark = setores.brand(home_html)
    setores.brand_mark[0] = mark
    now = datetime.now(BRT)
    today = now.date().isoformat()
    rows, fresh = [], []
    days = conj_days()
    if days:
        for lang in ('pt', 'en'):
            u, lm = build_conj_hub(days, lang, out_dir, icon_tag)
            rows.append((u, 'hourly', '0.9', lm, (conj_url('pt'), conj_url('en'))))
            for i in range(len(days)):
                u, lm = build_conj_day(days, i, lang, out_dir, icon_tag)
                if lang == 'en':
                    continue
                rows.append((u, 'hourly' if i == 0 else 'yearly', '0.7' if i == 0 else '0.5', lm, None))
                if i < 2:
                    fresh.append(u)
            fresh.append(conj_url(lang))
    pub = public_editions(setores.editions(), today)
    for slug, recs in pub.items():
        for i in range(len(recs)):
            build_edition(slug, recs, i, out_dir, icon_tag, mark)
    llms_full(out_dir, data, days, pub)
    return rows, fresh, pub
