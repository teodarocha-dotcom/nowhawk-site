"""Answer pages built from the latest radar at every deploy.

/indicadores/ answers the questions people ask search engines and AI
assistants about Brazil's key numbers (Selic, dollar, IPCA) and about what
markets expect from US rates, with the official source and the time of each
number. Standard library only.
"""
import html
import json
import os
import re
import urllib.parse
from datetime import datetime, timedelta, timezone

# Business address, in one place for every page.
ENDERECO_1 = 'Avenida Brigadeiro Faria Lima, 1811, ESC 1119'
ENDERECO_2 = 'Jardim Paulistano, São Paulo (SP), CEP 01452-001'
ENDERECO = f'{ENDERECO_1}, {ENDERECO_2}'
ENDERECO_LD = {'@type': 'PostalAddress', 'streetAddress': 'Avenida Brigadeiro Faria Lima, 1811, ESC 1119', 'addressLocality': 'São Paulo', 'addressRegion': 'SP', 'postalCode': '01452-001', 'addressCountry': 'BR'}
# three lines that each read whole on a phone: street, office and district, city and postcode
_LINHAS = ('<b>Endereço comercial</b><strong>Avenida Brigadeiro Faria Lima,&nbsp;1811</strong>'
           '<span>ESC&nbsp;1119, Jardim Paulistano</span><span>São Paulo&nbsp;(SP), CEP&nbsp;01452-001</span>')
ENDERECO_RODAPE = f'<address class="addr">{_LINHAS}</address>'
ENDERECO_CARTAO = f'<address class="addr-c">{_LINHAS}</address>'

SITE = 'https://nowhawk.com/'
# Full organization node: Google reads each page alone, so a bare {'@id'} has no name there.
ORG_REF = {'@type': 'Organization', '@id': SITE + '#org', 'name': 'NowHawk', 'url': SITE}
BRT = timezone(timedelta(hours=-3))
MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro']


def esc(s):
    return html.escape(str('' if s is None else s), quote=True)


def br(v, places):
    return f'{v:,.{places}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


def month_year(ddmmyyyy):
    try:
        d, m, y = ddmmyyyy.split('/')
        return f'{MESES[int(m) - 1]} de {y}'
    except (ValueError, IndexError):
        return ddmmyyyy


def answers(data):
    """Question, short answer, source line and explainer for each indicator present."""
    ind, out = data.get('indicadores') or {}, []
    s = ind.get('selic')
    if s:
        out.append({
            'id': 'selic', 'q': 'Qual é a taxa Selic hoje?', 'big': br(s['value'], 2) + '%', 'unit': 'ao ano',
            'a': f'A Selic meta está em {br(s["value"], 2)}% ao ano, taxa em vigor em {s["date"]}.',
            'src': f'Fonte: {s.get("source", "Banco Central do Brasil")}, série 432 do Sistema Gerenciador de Séries Temporais (SGS).',
            'ex': 'A Selic é a taxa básica de juros da economia brasileira. O Comitê de Política Monetária (Copom) do Banco Central '
                  'a define em oito reuniões por ano. Ela é a referência para o custo do crédito e para o rendimento da renda fixa, '
                  'e pesa sobre o câmbio.'})
    d = ind.get('dolar')
    if d:
        a = f'O dólar comercial ficou em R$ {br(d["value"], 4)} em {d["date"]}'
        if d.get('prev'):
            c = (d['value'] / d['prev'] - 1) * 100
            a += f', {"alta" if c >= 0 else "queda"} de {br(abs(c), 2)}% em relação ao dia útil anterior'
        bcb = 'Banco Central do Brasil' in d.get('source', '')
        if not bcb:
            a = a.replace('O dólar comercial ficou', 'O dólar ficou') + ', pela taxa de referência do Banco Central Europeu'
        out.append({
            'id': 'dolar', 'q': 'Quanto está o dólar hoje?', 'big': 'R$ ' + br(d['value'], 4), 'unit': 'por dólar',
            'a': a + '.',
            'src': ('Fonte: Banco Central do Brasil, série 1 do SGS (taxa de câmbio livre do dólar americano, venda).' if bcb
                    else f'Fonte: {d.get("source")}.'),
            'ex': ('O dólar comercial é a cotação usada no comércio exterior e nas operações entre empresas. A série do Banco Central '
                   'registra a taxa de venda de cada dia útil.' if bcb else
                   'O dólar comercial é a cotação usada no comércio exterior e nas operações entre empresas. Quando a série do Banco Central '
                   'do Brasil não responde, mostramos a taxa de referência diária do Banco Central Europeu para o real.')})
    p = ind.get('ipca12')
    if p:
        mes = month_year(p.get('date', ''))
        out.append({
            'id': 'ipca', 'q': 'Qual é a inflação acumulada em 12 meses (IPCA)?', 'big': br(p['value'], 2) + '%', 'unit': 'em 12 meses',
            'a': f'O IPCA acumulou {br(p["value"], 2)}% nos 12 meses até {mes}.',
            'src': 'Fonte: IBGE, tabela 1737 do Sistema IBGE de Recuperação Automática (SIDRA).',
            'ex': 'O IPCA, medido pelo IBGE, é o índice oficial de inflação do Brasil e a referência da meta de inflação. '
                  'O acumulado em 12 meses mostra quanto os preços ao consumidor subiram no último ano.'})
    return out


def markets(data):
    rows = []
    for m in (data.get('mercados') or [])[:4]:
        q = m.get('title_pt') or m.get('title')
        lead = m.get('leader_pt') or ('Sim' if m.get('leader') == 'Yes' else m.get('leader'))
        rows.append((q, lead, m.get('prob'), m.get('url')))
    return rows


CSS = """
@font-face{font-family:'Instrument Serif';font-style:normal;font-weight:400;font-display:swap;src:url(/assets/fonts/instrument-serif-400.woff2) format('woff2')}@font-face{font-family:'Instrument Sans';font-style:normal;font-weight:400 700;font-stretch:75% 100%;font-display:swap;src:url(/assets/fonts/instrument-sans-var.woff2) format('woff2')}
:root{--co:#1534C9;--co2:#0F27A0;--ink:#0A0F24;--bone:#EFEDE7;--wh:#fff;--sig:#FF5B3A;--pale:#C9D2FF;--mute:#5B6072;--rule:#D4D0C6;
--serif:'Instrument Serif',Georgia,serif;--sans:'Instrument Sans',system-ui,sans-serif}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bone);color:var(--ink);font:400 17px/1.6 var(--sans);-webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums}
a{color:inherit}:focus-visible{outline:2px solid var(--sig);outline-offset:3px}
.w{max-width:860px;margin:0 auto;padding:0 clamp(20px,4vw,40px)}
.top{background:var(--co);color:#fff}.top .w{max-width:1180px;display:flex;align-items:center;justify-content:space-between;height:68px;gap:16px}
.brand{display:flex;align-items:center;gap:10px;padding:10px 0;text-decoration:none;font:700 21px var(--sans);letter-spacing:-.02em}.brand svg{width:40px;height:auto;fill:#fff}
.cta{display:inline-flex;align-items:center;min-height:42px;padding:0 18px;border-radius:999px;background:#fff;color:var(--co);font-weight:600;font-size:15px;text-decoration:none;white-space:nowrap}
.crumbs{font-size:14px;color:var(--mute);margin:26px 0 0}.crumbs a{text-decoration:none;display:inline-block;padding:12px 6px;margin:0 -6px}.crumbs a:hover{text-decoration:underline}
h1{font:400 clamp(48px,8vw,84px)/.96 var(--serif);letter-spacing:-.01em;margin:6px 0 0}
.lead{font-size:clamp(18px,2vw,21px);margin:20px 0 0;max-width:46ch}
.upd{display:flex;gap:10px;align-items:baseline;margin:28px 0 0;padding:14px 0;border-top:2px solid var(--ink);border-bottom:1px solid var(--rule);font-size:15px;color:var(--mute)}
.upd i{flex:none;width:8px;height:8px;border-radius:50%;background:var(--sig);display:inline-block;transform:translateY(-1px)}
.upd b{color:var(--ink);font-weight:600}
.ind{padding:40px 0;border-bottom:1px solid var(--rule)}
.ind h2,.mk h2,.why h2{font:400 clamp(30px,4vw,40px)/1.08 var(--serif);margin:0}
.big{font:400 clamp(56px,9vw,88px)/1 var(--serif);color:var(--co);margin:18px 0 0}.big small{font:500 16px var(--sans);color:var(--mute);margin-left:10px}
.ans{font-size:clamp(19px,2vw,22px);font-weight:500;margin:14px 0 0;max-width:52ch}
.src{font-size:14px;color:var(--mute);margin:10px 0 0}
.ex{margin:18px 0 0;color:#3B4056;max-width:62ch}
.mk{padding:40px 0;border-bottom:1px solid var(--rule)}
.mk ul{list-style:none;margin:20px 0 0;padding:0}.mk li{display:flex;justify-content:space-between;gap:20px;align-items:baseline;padding:14px 0;border-top:1px solid var(--rule)}
.mk li a{font:400 21px/1.25 var(--serif);text-decoration:none}.mk li a:hover{text-decoration:underline}
.mk li b{flex:none;font-weight:600;color:var(--co);font-size:15px;text-align:right}
.why{padding:40px 0}.why p{margin:16px 0 0;max-width:62ch}
.box{margin:8px 0 72px;padding:32px;border-radius:22px;background:var(--co);color:#fff}
.box h2{font:400 clamp(30px,4vw,40px)/1.08 var(--serif);margin:0}.box p{color:var(--pale);margin:12px 0 22px;max-width:52ch}
.btn{display:inline-flex;align-items:center;justify-content:center;min-height:52px;padding:0 24px;border-radius:999px;background:#fff;color:var(--co);font-weight:600;text-decoration:none}
.foot{background:var(--ink);color:#AEB4CC;font-size:14px;padding:36px 0}.foot .w{max-width:1180px;display:flex;flex-wrap:wrap;gap:12px 28px;justify-content:space-between}
.foot .addr{width:100%;font:400 16px/1.6 var(--sans);color:#C9CEE2;padding-bottom:26px;margin-bottom:6px;border-bottom:1px solid #232B4D}.foot .addr b,.addr-c b{display:block;font-weight:500;font-size:14px;line-height:1.3;color:#8E97BA}.foot .addr strong,.addr-c strong{display:block;font:600 clamp(16.5px,4.6vw,20px)/1.3 var(--sans);letter-spacing:-.015em;color:#fff;margin:8px 0 6px}.addr span,.addr-c span{display:block}
.addr-c{font:400 17px/1.55 var(--sans);background:#fff;border-radius:18px;padding:22px 24px;margin:18px 0 0;max-width:560px}.addr-c b{color:var(--mute)}.addr-c strong{color:var(--co)}
.foot nav{display:flex;flex-wrap:wrap;gap:0 22px}.foot a{text-decoration:none;display:inline-flex;align-items:center;justify-content:center;min-height:44px;min-width:44px}.foot a:hover{color:#fff}.foot .cr{color:#7F88AA;font-size:13px;width:100%}
@keyframes nh-blink{0%,41%,44%,86%,89%,92.5%,95.5%,100%{transform:scaleY(1)}42.5%,87.5%,94%{transform:scaleY(.08)}}
.top .brand .eye{transform-box:view-box;transform-origin:773px 108px;animation:nh-blink 8s ease-in-out infinite}
@media(prefers-reduced-motion:reduce){.top .brand .eye{animation:none}}
@media(max-width:560px){.box{padding:26px 22px}.btn{width:100%}.mk li{flex-direction:column;gap:4px}.mk li b{text-align:left}.top .brand{font-size:19px}.brand svg{width:34px}}
"""


def brand(home_html):
    icon = re.search(r'<link rel="icon" href="[^"]*">', home_html)
    sym = re.search(r'<symbol id="nh-hawk" viewBox="([^"]*)">(.*?)</symbol>', home_html, re.S)
    eye = re.search(r'<symbol id="nh-eye" viewBox="[^"]*"><path d="([^"]*)"></path></symbol>', home_html)
    eye_p = (f'<path d="{eye.group(1)}"></path><path class="eye" fill="#FF5B3A" d="{eye.group(1)}"></path>'
             if eye else '')
    mark = f'<svg viewBox="{sym.group(1)}" aria-hidden="true">{sym.group(2)}{eye_p}</svg>' if sym else ''
    return (icon.group(0) if icon else ''), mark


def focus_teaser(data):
    e = data.get('expectativas') or {}
    y = (e.get('years') or [None])[0]
    cell = ((e.get('anuais') or {}).get('Selic') or {}).get(y) or {}
    if not y or cell.get('m') is None:
        return ''
    return ('<section class="mk" id="expectativas" aria-labelledby="mk-q"><h2 id="mk-q">E para onde o mercado acha que a Selic vai?</h2>'
            f'<p class="ans">O mercado espera a Selic em {br(cell["m"], 2)}% no fim de {y}, segundo o Boletim Focus do Banco Central.</p>'
            '<p class="ex"><a href="/expectativas/">Veja todas as projeções do mercado para juros, inflação, dólar e PIB</a>.</p></section>')


MORE = {'selic': ('/copom/', 'A próxima reunião do Copom e cada mudança da Selic'),
        'ipca': ('/ipca/', 'O IPCA mês a mês, com o último resultado do IBGE')}


def build_indicadores(data, out_dir, home_html):
    up = datetime.fromisoformat(data['updated'].replace('Z', '+00:00'))
    up_brt = up.astimezone(BRT)
    when_txt = up_brt.strftime('%d/%m/%Y, %H:%M')
    qa = answers(data)
    icon_tag, mark = brand(home_html)
    url = SITE + 'indicadores/'
    title = 'Selic, dólar e IPCA hoje: indicadores do Brasil atualizados | NowHawk'
    desc = ('Selic, dólar comercial e IPCA acumulado em 12 meses, com a fonte oficial e o horário de cada número, '
            'e para onde o mercado acha que a Selic vai. Atualizado a cada 15 minutos.')
    faq = [{'@type': 'Question', 'name': x['q'], 'acceptedAnswer': {'@type': 'Answer', 'text': x['a'] + ' ' + x['src']}} for x in qa]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', '@id': url + '#page', 'url': url, 'name': title, 'description': desc, 'inLanguage': 'pt-BR',
         'isPartOf': {'@id': SITE + '#website'}, 'publisher': ORG_REF, 'dateModified': data['updated'],
         'primaryImageOfPage': SITE + 'assets/og-pt-3.png', 'breadcrumb': {'@id': url + '#crumbs'}},
        {'@type': 'BreadcrumbList', '@id': url + '#crumbs', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': SITE},
            {'@type': 'ListItem', 'position': 2, 'name': 'Indicadores', 'item': url}]},
        {'@type': 'FAQPage', '@id': url + '#faq', 'inLanguage': 'pt-BR', 'mainEntity': faq},
        {'@type': 'Dataset', '@id': SITE + 'data/radar.json#dataset', 'name': 'Radar NowHawk: manchetes e indicadores do Brasil e do mundo',
         'description': 'Manchetes do Brasil e do mundo, Selic meta, dólar comercial, IPCA acumulado em 12 meses e as projeções '
                        'do Boletim Focus, coletados de fontes públicas, com fonte, link e horário de cada item.',
         'url': url, 'isAccessibleForFree': True, 'inLanguage': ['pt-BR', 'en'], 'dateModified': data['updated'],
         'creator': ORG_REF, 'spatialCoverage': 'Brasil',
         'distribution': [{'@type': 'DataDownload', 'encodingFormat': 'application/json', 'contentUrl': SITE + 'data/radar.json'}]},
    ]}
    ld_txt = json.dumps(ld, ensure_ascii=False).replace('</', '<\\/')

    blocks = ''.join(
        f'<section class="ind" id="{x["id"]}" aria-labelledby="{x["id"]}-q"><h2 id="{x["id"]}-q">{esc(x["q"])}</h2>'
        f'<div class="big">{esc(x["big"])}<small>{esc(x["unit"])}</small></div>'
        f'<p class="ans">{esc(x["a"])}</p><p class="src">{esc(x["src"])}</p><p class="ex">{esc(x["ex"])}</p>'
        + (f'<p class="ex"><a href="{MORE[x["id"]][0]}">{MORE[x["id"]][1]}</a>.</p>' if x['id'] in MORE else '') + '</section>'
        for x in qa)
    blocks += ('<p class="ex" style="margin:28px 0 0"><a href="/seu-site/">Coloque Selic, dólar e IPCA no seu site, de graça</a>. '
               'Veja também a <a href="/agenda/">agenda econômica da semana</a>.</p>')
    mk_html = focus_teaser(data)

    page = f'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src https://cloud.umami.is; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self' https://gateway.umami.is; form-action 'self'; base-uri 'self'; object-src 'none'; frame-src 'none'; upgrade-insecure-requests">
<meta name="referrer" content="strict-origin-when-cross-origin">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="pt-BR" href="{url}">
<meta property="og:type" content="article">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="NowHawk">
<meta property="og:locale" content="pt_BR">
<meta property="og:title" content="Selic, dólar e IPCA hoje">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{SITE}assets/og-pt-3.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="article:modified_time" content="{data['updated']}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITE}assets/og-pt-3.png">
<meta name="theme-color" content="#1534C9">
{icon_tag}
<link rel="apple-touch-icon" href="{SITE}assets/apple-touch-icon.png">
<link rel="preload" href="/assets/fonts/instrument-serif-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/instrument-sans-var.woff2" as="font" type="font/woff2" crossorigin>
<style>{CSS}</style>
<script type="application/ld+json">{ld_txt}</script>
<script defer src="https://cloud.umami.is/script.js" data-website-id="e9d4a90c-9717-4183-8d10-47822b18810d" data-domains="nowhawk.com,www.nowhawk.com"></script>
</head>
<body>
<header class="top"><div class="w"><a class="brand" href="/">{mark}NowHawk</a><a class="cta" href="/#teste">Testar grátis</a></div></header>
<main class="w">
<nav class="crumbs" aria-label="Você está em"><a href="/">Início</a> / Indicadores</nav>
<h1>Selic, dólar e IPCA hoje</h1>
<p class="lead">Os números que mais pesam nas decisões no Brasil, direto das fontes oficiais, com o horário de cada um.</p>
<p class="upd"><i></i><span>Atualizado em <b><time datetime="{data['updated']}">{when_txt}</time></b> (horário de Brasília). A página se atualiza a cada 15 minutos.</span></p>
{blocks}
{mk_html}
<section class="why" aria-labelledby="why-q"><h2 id="why-q">Por que esses números importam para quem decide</h2>
<p>Juros, câmbio e inflação definem o custo do capital, a margem de quem importa ou exporta e o poder de compra dos clientes. Quando um desses números muda de direção, o orçamento, o preço e o plano de investimento mudam junto.</p>
<p>O NowHawk acompanha esses indicadores ao lado das notícias que os movem, no <a href="/#radar">radar ao vivo</a>.</p></section>
<aside class="box" aria-labelledby="box-t"><h2 id="box-t">Saiba o que muda, e por quê, antes das 7h.</h2><p>O Morning Brief traz, todo dia útil antes das 7h, os poucos sinais que mexem no seu setor, com a fonte de cada linha. 7 dias grátis, sem cartão. Depois, <a href="/#start" style="color:#fff">R$&nbsp;19,90 por mês</a>, só se você quiser.</p><a class="btn" href="/#teste">Testar 7 dias grátis</a><p style="margin:14px 0 0"><a href="/exemplo/" style="color:#fff">Ver um brief de verdade</a></p></aside>
</main>
<footer class="foot"><div class="w">'''+ENDERECO_RODAPE+'''<span>© 2026 NowHawk. Todos os direitos reservados.</span><nav aria-label="Rodapé"><a href="/">Início</a><a href="/#radar">Radar ao vivo</a><a href="/conjuntura/">Resumo da conjuntura</a><a href="/exemplo/">Brief de exemplo</a><a href="/setores/">Setores</a><a href="/indicadores/">Indicadores</a><a href="/expectativas/">Projeções</a><a href="/copom/">Copom</a><a href="/agenda/">Agenda econômica</a><a href="/#start">Assinar</a><a href="/termos/">Termos</a><a href="/privacidade/">Privacidade</a><a href="/radar-executivo/">Radar executivo</a><a href="/artigos/">Artigos</a><a href="/videos/">Vídeos</a><a href="/en/">English</a><a href="https://www.youtube.com/@nowhawk" rel="me noopener">YouTube</a><a href="https://www.linkedin.com/company/nowhawk/" rel="me noopener">LinkedIn</a><a href="https://www.instagram.com/nowhawkintelligence/" rel="me noopener">Instagram</a></nav><span class="cr">Site criado por NeuroplianceLAB</span></div></footer>
</body>
</html>
'''
    os.makedirs(os.path.join(out_dir, 'indicadores'), exist_ok=True)
    open(os.path.join(out_dir, 'indicadores', 'index.html'), 'w', encoding='utf-8').write(page)
    print('built', url)
    return url


FOCUS_ROWS = [  # (Focus name, label, kind)
    ('IPCA', 'Inflação (IPCA)', 'pct'),
    ('Selic', 'Selic no fim do ano', 'pct'),
    ('Câmbio', 'Dólar no fim do ano', 'brl'),
    ('PIB Total', 'Crescimento do PIB', 'pct'),
    ('IGP-M', 'IGP-M', 'pct'),
    ('Taxa de desocupação', 'Desemprego', 'pct'),
    ('Dívida líquida do setor público', 'Dívida líquida do setor público (% do PIB)', 'gdp'),
    ('Resultado primário', 'Resultado primário do governo (% do PIB)', 'gdp'),
]


def fv(v, kind):
    if v is None:
        return '—'
    if abs(v) < (0.05 if kind == 'gdp' else 0.005):
        v = 0.0  # avoid "-0,0%"

    if kind == 'brl':
        return 'R$ ' + br(v, 2)
    if kind == 'gdp':
        return br(v, 1) + '%'
    return br(v, 2) + '%'


def trend(cell, kind):
    m, p = cell.get('m'), cell.get('prev')
    if m is None or p is None:
        return ''
    if round(m, 2) == round(p, 2):
        return 'A projeção não mudou nas últimas quatro semanas.'
    verb = 'subiu' if round(m, 2) > round(p, 2) else 'caiu'
    return f'A projeção {verb} de {fv(p, kind)} para {fv(m, kind)} nas últimas quatro semanas.'


def dmy(iso_date):
    y, m, d = str(iso_date).split('-')
    return f'{d}/{m}/{y}'


def meeting(code):
    m = re.match(r'R(\d+)/(\d{4})', code or '')
    return f'{m.group(1)}ª reunião de {m.group(2)}' if m else code


def build_expectativas(data, out_dir, home_html):
    e = data.get('expectativas') or {}
    an, years = e.get('anuais') or {}, e.get('years') or []
    if not an or not years:
        print('expectativas: no data, page not built')
        return None
    y = years[0]
    cell = lambda name, yr=y: (an.get(name) or {}).get(yr) or {}
    ind = data.get('indicadores') or {}
    icon_tag, mark = brand(home_html)
    url = SITE + 'expectativas/'
    when = dmy(e['date'])
    n_ipca = cell('IPCA').get('n') or 0
    who = 'mais de cem instituições financeiras' if n_ipca >= 100 else 'dezenas de instituições financeiras'
    title = f'Boletim Focus hoje: projeção da Selic, IPCA, dólar e PIB para {y} | NowHawk'
    desc = (f'O que o mercado espera para {y}: Selic, inflação, dólar e PIB segundo o Boletim Focus do Banco Central, '
            'com a mudança das últimas quatro semanas e o caminho da Selic reunião a reunião.')

    qs = []
    c = cell('Selic')
    if c.get('m') is not None:
        now_s = f' Hoje ela está em {br(ind["selic"]["value"], 2)}%.' if ind.get('selic') else ''
        qs.append({'id': 'selic', 'q': f'Qual a projeção da Selic para o fim de {y}?', 'big': br(c['m'], 2) + '%', 'unit': 'ao ano',
                   'a': f'O mercado espera a Selic em {br(c["m"], 2)}% ao ano no fim de {y}.{now_s}', 't': trend(c, 'pct'), 'n': c.get('n')})
    c = cell('IPCA')
    if c.get('m') is not None:
        qs.append({'id': 'ipca', 'q': f'Qual a projeção do IPCA para {y}?', 'big': br(c['m'], 2) + '%', 'unit': 'no ano',
                   'a': f'O mercado espera inflação de {br(c["m"], 2)}% em {y}, medida pelo IPCA.', 't': trend(c, 'pct'), 'n': c.get('n')})
    c = cell('Câmbio')
    if c.get('m') is not None:
        now_d = f' Hoje o dólar comercial está em R$ {br(ind["dolar"]["value"], 4)}.' if ind.get('dolar') else ''
        qs.append({'id': 'dolar', 'q': f'Qual a projeção do dólar para o fim de {y}?', 'big': 'R$ ' + br(c['m'], 2), 'unit': 'por dólar',
                   'a': f'O mercado espera o dólar a R$ {br(c["m"], 2)} no fim de {y}.{now_d}', 't': trend(c, 'brl'), 'n': c.get('n')})
    c = cell('PIB Total')
    if c.get('m') is not None:
        qs.append({'id': 'pib', 'q': f'Qual a projeção do PIB para {y}?', 'big': br(c['m'], 2) + '%', 'unit': 'de crescimento',
                   'a': f'O mercado espera que a economia brasileira cresça {br(c["m"], 2)}% em {y}.', 't': trend(c, 'pct'), 'n': c.get('n')})
    src = lambda n: f'Mediana de {n} projeções do Boletim Focus, Banco Central do Brasil, coletadas até {when}.'

    about_q = 'O que é o Boletim Focus?'
    about_a = ('É uma pesquisa do Banco Central do Brasil com bancos, gestoras e consultorias sobre o que esperam para inflação, juros, '
               'câmbio, crescimento e contas públicas. O Banco Central publica a mediana das respostas toda semana, às segundas-feiras.')
    use_q = 'Como o NowHawk usa esses dados?'
    use_a = ('Mostramos a mediana publicada pelo Banco Central, sem ajustes, e a comparamos com a de quatro semanas antes para mostrar a direção. '
             'São expectativas do mercado, não previsões do NowHawk nem recomendação de investimento.')
    faq = [{'@type': 'Question', 'name': x['q'], 'acceptedAnswer': {'@type': 'Answer', 'text': f'{x["a"]} {x["t"]} {src(x["n"])}'.replace('  ', ' ')}} for x in qs]
    faq += [{'@type': 'Question', 'name': about_q, 'acceptedAnswer': {'@type': 'Answer', 'text': about_a}},
            {'@type': 'Question', 'name': use_q, 'acceptedAnswer': {'@type': 'Answer', 'text': use_a}}]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', '@id': url + '#page', 'url': url, 'name': title, 'description': desc, 'inLanguage': 'pt-BR',
         'isPartOf': {'@id': SITE + '#website'}, 'publisher': ORG_REF, 'dateModified': data['updated'],
         'primaryImageOfPage': SITE + 'assets/og-pt-3.png', 'breadcrumb': {'@id': url + '#crumbs'}},
        {'@type': 'BreadcrumbList', '@id': url + '#crumbs', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': SITE},
            {'@type': 'ListItem', 'position': 2, 'name': 'Expectativas do mercado', 'item': url}]},
        {'@type': 'FAQPage', '@id': url + '#faq', 'inLanguage': 'pt-BR', 'mainEntity': faq},
        {'@type': 'Dataset', '@id': url + '#dataset', 'name': f'Expectativas de mercado para {y} a {years[-1]} (Boletim Focus)',
         'description': 'Medianas das projeções do Boletim Focus do Banco Central do Brasil para inflação, Selic, câmbio, PIB, '
                        'desemprego e contas públicas, com a mediana de quatro semanas antes e o caminho esperado da Selic.',
         'url': url, 'isAccessibleForFree': True, 'inLanguage': 'pt-BR', 'dateModified': data['updated'],
         'creator': ORG_REF, 'isBasedOn': e.get('url'), 'spatialCoverage': 'Brasil',
         'temporalCoverage': f'{years[0]}/{years[-1]}',
         'distribution': [{'@type': 'DataDownload', 'encodingFormat': 'application/json', 'contentUrl': SITE + 'data/radar.json'}]},
    ]}
    ld_txt = json.dumps(ld, ensure_ascii=False).replace('</', '<\\/')

    blocks = ''.join(
        f'<section class="ind" id="{x["id"]}" aria-labelledby="{x["id"]}-q"><h2 id="{x["id"]}-q">{esc(x["q"])}</h2>'
        f'<div class="big">{esc(x["big"])}<small>{esc(x["unit"])}</small></div>'
        f'<p class="ans">{esc(x["a"])}</p>' + (f'<p class="ex">{esc(x["t"])}</p>' if x['t'] else '') +
        f'<p class="src">{esc(src(x["n"]))}</p></section>' for x in qs)

    path = e.get('selic_reunioes') or []
    path_html = ''
    if path:
        pts = ([('Hoje', ind['selic']['value'])] if ind.get('selic') else []) + [(meeting(r['reuniao']), r['m']) for r in path]
        lo, hi = min(v for _, v in pts), max(v for _, v in pts)
        span = (hi - lo) or 1
        rows = ''.join(f'<li><span>{esc(lbl)}</span><i style="--w:{30 + 70 * (v - lo) / span:.0f}%"></i><b>{br(v, 2)}%</b></li>' for lbl, v in pts)
        path_html = (f'<section class="path" aria-labelledby="path-t"><h2 id="path-t">Como o mercado espera que a Selic ande, reunião a reunião</h2>'
                     f'<p class="ex">Mediana das projeções para a Selic depois de cada uma das próximas reuniões do Copom.</p><ol>{rows}</ol>'
                     f'<p class="src">Boletim Focus, Banco Central do Brasil, projeções coletadas até {when}.</p></section>')

    head = ''.join(f'<th scope="col">{esc(yr)}</th>' for yr in years)
    body = ''
    for name, label, kind in FOCUS_ROWS:
        if name not in an:
            continue
        tds = ''.join(f'<td>{esc(fv(cell(name, yr).get("m"), kind))}</td>' for yr in years)
        body += f'<tr><th scope="row">{esc(label)}</th>{tds}</tr>'
    table_html = (f'<section class="tb" aria-labelledby="tb-t"><h2 id="tb-t">Todas as projeções, ano a ano</h2>'
                  f'<div class="scroll"><table><thead><tr><th scope="col">Indicador</th>{head}</tr></thead><tbody>{body}</tbody></table></div>'
                  f'<p class="src">Mediana das projeções do Boletim Focus coletadas até {when}.</p></section>')

    share_txt = f'O que o mercado espera para {y}: Selic, IPCA, dólar e PIB, pelo Boletim Focus.'
    wa = 'https://wa.me/?text=' + urllib.parse.quote(share_txt + '\n\n' + url + '?ref=wa-expectativas')
    li = 'https://www.linkedin.com/sharing/share-offsite/?url=' + urllib.parse.quote(url + '?ref=li-expectativas')
    faq_html = ''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in ((about_q, about_a), (use_q, use_a)))
    css = CSS + """
.path{padding:40px 0;border-bottom:1px solid var(--rule)}.path h2,.tb h2,.qa h2{font:400 clamp(30px,4vw,40px)/1.08 var(--serif);margin:0}
.path ol{list-style:none;margin:24px 0 0;padding:0}.path li{display:grid;grid-template-columns:minmax(130px,170px) 1fr 70px;gap:14px;align-items:center;padding:8px 0;border-top:1px solid var(--rule)}
.path li span{font-size:15px;color:var(--mute)}.path li:first-child span{color:var(--ink);font-weight:600}
.path li i{display:block;height:12px;border-radius:6px;background:var(--co);width:var(--w)}.path li:first-child i{background:var(--sig)}
.path li b{text-align:right;font-weight:600}
.tb{padding:40px 0;border-bottom:1px solid var(--rule)}.scroll{overflow-x:auto;margin-top:20px}
.tb table{width:100%;border-collapse:collapse;min-width:330px}.tb th,.tb td{padding:12px 10px;text-align:right;border-bottom:1px solid var(--rule);font-size:16px;white-space:nowrap}
.tb thead th{border-bottom:2px solid var(--ink);font-weight:600}.tb th[scope=row],.tb thead th:first-child{text-align:left;font-weight:500;white-space:normal;padding-left:0}
.qa{padding:40px 0}.qa h2{font:400 clamp(30px,4vw,40px)/1.08 var(--serif);margin:0 0 20px}.qa details{border-top:1px solid var(--rule)}.qa summary{cursor:pointer;font:400 22px/1.25 var(--serif);padding:14px 0;min-height:52px}.qa details[open]{padding-bottom:16px}.qa p{margin:10px 0 0;max-width:62ch}
.share{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:28px 0 0;font-weight:600}.share a{display:inline-flex;align-items:center;min-height:44px;padding:0 18px;border-radius:999px;border:1.5px solid var(--co);color:var(--co);text-decoration:none}@media(max-width:560px){.share span{flex-basis:100%}}
.note{font-size:14px;color:var(--mute);margin:24px 0 0;max-width:62ch}
@media(max-width:560px){.path li{grid-template-columns:150px 1fr 62px;gap:10px}.tb th,.tb td{font-size:15px;padding:12px 6px}.tb th[scope=row]{padding-left:0}}
"""
    page = f'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src https://cloud.umami.is; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self' https://gateway.umami.is; form-action 'self'; base-uri 'self'; object-src 'none'; frame-src 'none'; upgrade-insecure-requests">
<meta name="referrer" content="strict-origin-when-cross-origin">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="pt-BR" href="{url}">
<meta property="og:type" content="article">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="NowHawk">
<meta property="og:locale" content="pt_BR">
<meta property="og:title" content="O que o mercado espera para {y}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{SITE}assets/og-pt-3.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="article:modified_time" content="{data['updated']}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITE}assets/og-pt-3.png">
<meta name="theme-color" content="#1534C9">
{icon_tag}
<link rel="apple-touch-icon" href="{SITE}assets/apple-touch-icon.png">
<link rel="preload" href="/assets/fonts/instrument-serif-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/instrument-sans-var.woff2" as="font" type="font/woff2" crossorigin>
<style>{css}</style>
<script type="application/ld+json">{ld_txt}</script>
<script defer src="https://cloud.umami.is/script.js" data-website-id="e9d4a90c-9717-4183-8d10-47822b18810d" data-domains="nowhawk.com,www.nowhawk.com"></script>
</head>
<body>
<header class="top"><div class="w"><a class="brand" href="/">{mark}NowHawk</a><a class="cta" href="/#teste">Testar grátis</a></div></header>
<main class="w">
<nav class="crumbs" aria-label="Você está em"><a href="/">Início</a> / Expectativas do mercado</nav>
<h1>O que o mercado espera para {esc(y)}</h1>
<p class="lead">Juros, inflação, dólar e crescimento, segundo as projeções de {who} reunidas pelo Banco Central no Boletim Focus.</p>
<p class="upd"><i></i><span>Projeções coletadas até <b>{when}</b>. O Banco Central publica o Focus toda semana, e esta página confere os números várias vezes por dia.</span></p>
{blocks}
{path_html}
{table_html}
<section class="qa" aria-labelledby="qa-t"><h2 id="qa-t">Perguntas sobre estes números</h2>{faq_html}
<p class="note">Fonte: <a href="{esc(e.get('url'))}" rel="noopener">Boletim Focus, Banco Central do Brasil</a>. Os valores de hoje estão em <a href="/indicadores/">Selic, dólar e IPCA hoje</a>.</p>
<div class="share"><span>Mande para um colega</span><a href="{esc(wa)}" target="_blank" rel="noopener">WhatsApp</a><a href="{esc(li)}" target="_blank" rel="noopener">LinkedIn</a></div></section>
<p class="ex" style="margin:0 0 40px"><a href="/boletim-focus/">Cada Boletim Focus, semana a semana, com o que mudou</a>. A data da próxima reunião está na página do <a href="/copom/">Copom</a>.</p>
<aside class="box" aria-labelledby="box-t"><h2 id="box-t">Saiba o que muda nessas projeções, e por quê.</h2><p>O Morning Brief traz, todo dia útil antes das 7h, os poucos sinais que mexem no seu setor, com a fonte de cada linha. 7 dias grátis, sem cartão. Depois, <a href="/#start" style="color:#fff">R$&nbsp;19,90 por mês</a>, só se você quiser.</p><a class="btn" href="/#teste">Testar 7 dias grátis</a><p style="margin:14px 0 0"><a href="/exemplo/" style="color:#fff">Ver um brief de verdade</a></p></aside>
</main>
<footer class="foot"><div class="w">'''+ENDERECO_RODAPE+'''<span>© 2026 NowHawk. Todos os direitos reservados.</span><nav aria-label="Rodapé"><a href="/">Início</a><a href="/#radar">Radar ao vivo</a><a href="/conjuntura/">Resumo da conjuntura</a><a href="/exemplo/">Brief de exemplo</a><a href="/setores/">Setores</a><a href="/indicadores/">Indicadores</a><a href="/expectativas/">Projeções</a><a href="/copom/">Copom</a><a href="/agenda/">Agenda econômica</a><a href="/#start">Assinar</a><a href="/termos/">Termos</a><a href="/privacidade/">Privacidade</a><a href="/radar-executivo/">Radar executivo</a><a href="/artigos/">Artigos</a><a href="/videos/">Vídeos</a><a href="/en/">English</a><a href="https://www.youtube.com/@nowhawk" rel="me noopener">YouTube</a><a href="https://www.linkedin.com/company/nowhawk/" rel="me noopener">LinkedIn</a><a href="https://www.instagram.com/nowhawkintelligence/" rel="me noopener">Instagram</a></nav><span class="cr">Site criado por NeuroplianceLAB</span></div></footer>
</body>
</html>
'''
    os.makedirs(os.path.join(out_dir, 'expectativas'), exist_ok=True)
    open(os.path.join(out_dir, 'expectativas', 'index.html'), 'w', encoding='utf-8').write(page)
    print('built', url)
    return url
