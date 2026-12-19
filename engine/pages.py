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
from datetime import datetime, timedelta, timezone

SITE = 'https://nowhawk.com/'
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
.brand{display:flex;align-items:center;gap:10px;text-decoration:none;font:700 21px var(--sans);letter-spacing:-.02em}.brand svg{width:40px;height:auto;fill:#fff}
.cta{display:inline-flex;align-items:center;min-height:42px;padding:0 18px;border-radius:999px;background:#fff;color:var(--co);font-weight:600;font-size:15px;text-decoration:none;white-space:nowrap}
.crumbs{font-size:14px;color:var(--mute);margin:40px 0 0}.crumbs a{text-decoration:none}.crumbs a:hover{text-decoration:underline}
h1{font:400 clamp(48px,8vw,84px)/.96 var(--serif);letter-spacing:-.01em;margin:16px 0 0}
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
.foot nav{display:flex;flex-wrap:wrap;gap:8px 22px}.foot a{text-decoration:none}.foot a:hover{color:#fff}.foot .cr{color:#7F88AA;font-size:12px;width:100%}
@media(max-width:560px){.box{padding:26px 22px}.btn{width:100%}.mk li{flex-direction:column;gap:4px}.mk li b{text-align:left}.top .brand{font-size:19px}.brand svg{width:34px}}
"""


def build_indicadores(data, out_dir, home_html):
    up = datetime.fromisoformat(data['updated'].replace('Z', '+00:00'))
    up_brt = up.astimezone(BRT)
    when_txt = up_brt.strftime('%d/%m/%Y, %H:%M')
    qa, mk = answers(data), markets(data)
    icon = re.search(r'<link rel="icon" href="[^"]*">', home_html)
    sym = re.search(r'<symbol id="nh-hawk" viewBox="([^"]*)">(.*?)</symbol>', home_html, re.S)
    eye = re.search(r'<symbol id="nh-eye" viewBox="[^"]*"><path d="([^"]*)"></path></symbol>', home_html)
    eye_p = f'<path fill="#FF5B3A" d="{eye.group(1)}"></path>' if eye else ''
    mark = f'<svg viewBox="{sym.group(1)}" aria-hidden="true">{sym.group(2)}{eye_p}</svg>' if sym else ''
    url = SITE + 'indicadores/'
    title = 'Selic, dólar e IPCA hoje: indicadores do Brasil atualizados | NowHawk'
    desc = ('Selic, dólar comercial e IPCA acumulado em 12 meses, com a fonte oficial e o horário de cada número, '
            'e o que os mercados esperam para os juros nos EUA. Atualizado a cada 15 minutos.')
    mk_q = 'O que os mercados esperam para os juros nos EUA?'
    faq = [{'@type': 'Question', 'name': x['q'], 'acceptedAnswer': {'@type': 'Answer', 'text': x['a'] + ' ' + x['src']}} for x in qa]
    if mk:
        faq.append({'@type': 'Question', 'name': mk_q, 'acceptedAnswer': {'@type': 'Answer', 'text':
                    ' '.join(f'{q} {lead}: {p}% de probabilidade.' for q, lead, p, _ in mk) + ' Fonte: Kalshi.'}})
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', '@id': url + '#page', 'url': url, 'name': title, 'description': desc, 'inLanguage': 'pt-BR',
         'isPartOf': {'@id': SITE + '#website'}, 'publisher': {'@id': SITE + '#org'}, 'dateModified': data['updated'],
         'primaryImageOfPage': SITE + 'assets/og-pt-2.png', 'breadcrumb': {'@id': url + '#crumbs'}},
        {'@type': 'BreadcrumbList', '@id': url + '#crumbs', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': SITE},
            {'@type': 'ListItem', 'position': 2, 'name': 'Indicadores', 'item': url}]},
        {'@type': 'FAQPage', '@id': url + '#faq', 'inLanguage': 'pt-BR', 'mainEntity': faq},
        {'@type': 'Dataset', '@id': SITE + 'data/radar.json#dataset', 'name': 'Radar NowHawk: manchetes e indicadores do Brasil e do mundo',
         'description': 'Manchetes do Brasil e do mundo, Selic meta, dólar comercial, IPCA acumulado em 12 meses e probabilidades '
                        'de mercados de previsão, coletados de fontes públicas a cada 15 minutos, com fonte, link e horário de cada item.',
         'url': url, 'isAccessibleForFree': True, 'inLanguage': ['pt-BR', 'en'], 'dateModified': data['updated'],
         'creator': {'@id': SITE + '#org'}, 'spatialCoverage': 'Brasil',
         'distribution': [{'@type': 'DataDownload', 'encodingFormat': 'application/json', 'contentUrl': SITE + 'data/radar.json'}]},
    ]}
    ld_txt = json.dumps(ld, ensure_ascii=False).replace('</', '<\\/')

    blocks = ''.join(
        f'<section class="ind" id="{x["id"]}" aria-labelledby="{x["id"]}-q"><h2 id="{x["id"]}-q">{esc(x["q"])}</h2>'
        f'<div class="big">{esc(x["big"])}<small>{esc(x["unit"])}</small></div>'
        f'<p class="ans">{esc(x["a"])}</p><p class="src">{esc(x["src"])}</p><p class="ex">{esc(x["ex"])}</p></section>'
        for x in qa)
    mk_html = ''
    if mk:
        items = ''.join(f'<li><a href="{esc(u if str(u).startswith("http") else "#")}" target="_blank" rel="noopener">{esc(q)}</a>'
                        f'<b>{esc(lead)}: {esc(p)}%</b></li>' for q, lead, p, u in mk)
        mk_html = (f'<section class="mk" id="mercados" aria-labelledby="mk-q"><h2 id="mk-q">{esc(mk_q)}</h2><ul>{items}</ul>'
                   '<p class="src">Fonte: Kalshi, bolsa americana regulada pela CFTC, onde se negociam contratos sobre eventos. '
                   'O preço de cada contrato funciona como a probabilidade que o mercado dá ao resultado. '
                   'São expectativas do mercado, não previsões do NowHawk.</p></section>')

    page = f'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; form-action 'self'; base-uri 'self'; object-src 'none'; frame-src 'none'; upgrade-insecure-requests">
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
<meta property="og:image" content="{SITE}assets/og-pt-2.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="article:modified_time" content="{data['updated']}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITE}assets/og-pt-2.png">
<meta name="theme-color" content="#1534C9">
{icon.group(0) if icon else ''}
<link rel="apple-touch-icon" href="{SITE}assets/apple-touch-icon.png">
<link rel="preload" href="/assets/fonts/instrument-serif-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/instrument-sans-var.woff2" as="font" type="font/woff2" crossorigin>
<style>{CSS}</style>
<script type="application/ld+json">{ld_txt}</script>
</head>
<body>
<header class="top"><div class="w"><a class="brand" href="/">{mark}NowHawk</a><a class="cta" href="/#start">Lista de espera</a></div></header>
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
<aside class="box" aria-labelledby="box-t"><h2 id="box-t">Saiba o que muda, e por quê, antes das 7h.</h2><p>O Morning Brief vai trazer, todo dia, os poucos sinais que mexem nos seus setores e regiões, com a fonte de cada linha. Quem entra na lista de espera garante o preço de fundador.</p><a class="btn" href="/#start">Entrar na lista de espera</a></aside>
</main>
<footer class="foot"><div class="w"><span>© 2026 NowHawk. Todos os direitos reservados.</span><nav aria-label="Rodapé"><a href="/">Início</a><a href="/#radar">Radar ao vivo</a><a href="/#faq-t">Perguntas</a><a href="/en/">English</a></nav><span class="cr">Site criado por NeuroplianceLAB</span></div></footer>
</body>
</html>
'''
    os.makedirs(os.path.join(out_dir, 'indicadores'), exist_ok=True)
    open(os.path.join(out_dir, 'indicadores', 'index.html'), 'w', encoding='utf-8').write(page)
    print('built', url)
    return url
