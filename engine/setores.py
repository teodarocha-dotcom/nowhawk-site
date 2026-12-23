"""Sample brief (/exemplo/) and one page per sector (/setores/ and /setores/<slug>/).

Built at every deploy from the editions the Morning Brief robot keeps in data/briefs/
(headlines, why each matters and the source; no reader data). A page shows the latest
real edition from before today, so today's brief stays with the subscribers; until the
first real edition exists, it shows the sample the robot wrote. Standard library only.
"""
import json
import os
import re
from datetime import date, datetime, timedelta

import brief
from pages import BRT, CSS, ENDERECO_RODAPE, ORG_REF, SITE, brand, esc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVE = os.path.join(ROOT, 'data', 'briefs')
DEFAULT = 'financas'  # the sector /exemplo/ opens with

# who each sector is for, in the lead and the title
ALVO = {
    'varejo': 'o varejo e o consumo',
    'financas': 'bancos, seguradoras, fintechs e o mercado financeiro',
    'tecnologia': 'as empresas de tecnologia',
    'energia': 'energia, mineração e clima',
    'saude': 'a saúde, os planos e a indústria farmacêutica',
    'midia': 'a mídia, a publicidade e o entretenimento',
    'industria': 'a indústria, a logística e o comércio exterior',
    'agro': 'o agronegócio, do campo à exportação',
    'publico': 'o governo, o Congresso e quem se relaciona com eles',
}
DE = {'publico': 'do setor público', 'agro': 'do agronegócio'}

EXTRA_CSS = """
.btn-co{background:var(--co);color:#fff}
.try{display:inline-flex;align-items:center;min-height:52px;font-weight:600;color:var(--co);text-underline-offset:5px}
.box .try{color:#fff;margin-left:18px}
@media(max-width:560px){.box .try{margin:6px 0 0;width:100%;justify-content:center}.buy .try{width:100%;justify-content:center}}
.buy{display:flex;align-items:center;gap:12px 20px;flex-wrap:wrap;margin:28px 0 0}.buy p{margin:0;color:var(--mute);font-size:15px}
.sec{padding:48px 0 8px}.sec h2{font:400 clamp(30px,4vw,40px)/1.08 var(--serif);margin:0}.sec>p{margin:12px 0 0;max-width:62ch}
.tags{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0 0;padding:0;list-style:none}
.tags li{padding:7px 14px;border-radius:999px;background:#fff;font-size:15px}
.pick{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0 0;padding:0;list-style:none}
.pick a{display:inline-flex;align-items:center;min-height:44px;padding:0 16px;border-radius:999px;border:1.5px solid var(--co);color:var(--co);text-decoration:none;font-weight:600;font-size:15px}
.pick a:hover{background:rgba(21,52,201,.06)}.pick a[aria-current=page]{background:var(--co);color:#fff}
.mail{margin:22px 0 0;background:#fff;border-radius:22px;overflow:hidden;box-shadow:0 30px 70px -45px rgba(10,15,36,.5)}
.mail-h{display:grid;gap:2px;padding:14px 24px;border-bottom:1px solid var(--rule);font-size:14px;color:var(--mute)}
.mail-h b{color:var(--ink);font-weight:600}
.mail-top{background:var(--co);color:#fff;padding:26px 28px 30px}
.mail-top .bm{display:flex;align-items:center;gap:10px;font-weight:600;font-size:15px}.mail-top svg{width:34px;height:auto;fill:#fff}
.mail-top .d{font:400 clamp(30px,5vw,42px)/1.04 var(--serif);margin:16px 0 0}
.mail-top .s{margin:6px 0 0;color:var(--pale);font-size:15px}
.mail-top .ab{margin:18px 0 0;font-size:18px;line-height:1.5;max-width:56ch}
.sigs{list-style:none;margin:0;padding:0 28px}
.sigs li{padding:22px 0 24px;border-bottom:1px solid var(--rule)}
.sigs .m{margin:0;font-size:14px;color:var(--mute);display:flex;align-items:center;gap:8px}
.sigs .m i{width:9px;height:9px;border-radius:50%;background:#9AA0B4;flex:none}.sigs .m i.hi{background:var(--sig)}.sigs .m i.mid{background:var(--co)}
.sigs a.t{display:block;margin-top:8px;font:400 clamp(22px,3vw,26px)/1.15 var(--serif);text-decoration:none}
.sigs a.t:hover{text-decoration:underline;text-underline-offset:4px;text-decoration-thickness:1px}
.sigs .pq{margin:12px 0 0;max-width:62ch}
.sigs .ln{margin:2px 0 0;font-size:15px}.sigs .ln a{color:var(--co);display:inline-block;padding:10px 0}
.mail-sec{padding:30px 28px 4px}.mail-sec h3{font:400 30px/1.05 var(--serif);margin:0}
.mail-sec .sub{margin:6px 0 12px;font-size:14px;color:var(--mute)}
.rows{list-style:none;margin:0;padding:0}
.rows li{display:flex;justify-content:space-between;gap:16px;align-items:baseline;padding:14px 0;border-top:1px solid var(--rule)}
.rows small{display:block;color:var(--mute);font-size:13px;margin-top:2px}
.rows b{font:400 28px/1 var(--serif);color:var(--co);white-space:nowrap}
.mail-f{margin-top:22px;padding:20px 28px 24px;background:var(--ink);color:#AEB4CC;font-size:14px}
.note{margin:14px 0 0;font-size:14px;color:var(--mute);max-width:62ch}
.empty{margin:22px 0 0;padding:24px;border-radius:18px;background:#fff;color:var(--mute)}
.how{list-style:none;counter-reset:s;margin:18px 0 0;padding:0}
.how li{counter-increment:s;display:grid;grid-template-columns:34px minmax(0,1fr);gap:14px;padding:16px 0;border-top:1px solid var(--rule)}
.how li::before{content:counter(s);width:30px;height:30px;border-radius:50%;background:var(--co);color:#fff;display:grid;place-items:center;font-weight:600;font-size:14px}
.qa details{border-top:1px solid var(--rule)}.qa summary{cursor:pointer;font:400 22px/1.25 var(--serif);padding:14px 0;min-height:52px}
.qa details[open]{padding-bottom:16px}.qa details p{margin:2px 0 0;max-width:62ch}
.sx{list-style:none;margin:28px 0 0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
.sx a{display:flex;flex-direction:column;height:100%;padding:24px;border-radius:20px;background:#fff;text-decoration:none;border:1.5px solid transparent}
.sx a:hover{border-color:var(--co)}
.sx h2{font:400 30px/1.08 var(--serif);margin:0}.sx p{margin:10px 0 16px;color:#3B4056;font-size:16px;flex:1}.sx span{color:var(--co);font-weight:600;font-size:15px}
/* dated archive: conjuntura days, past editions */
.day{padding:34px 0 6px;border-top:1px solid var(--rule);margin-top:34px}.day:first-of-type{border-top:0;margin-top:8px}
.day h2{font:400 clamp(28px,4vw,36px)/1.08 var(--serif);margin:0}
.day h2 small{display:block;font:500 14px/1.4 var(--sans);color:var(--mute);margin-top:6px}
.day .ab{margin:14px 0 0;font-size:19px;line-height:1.5;max-width:60ch}
.day .sigs{padding:0}.day .same{margin:12px 0 0;font-size:15px;color:var(--mute)}
.days{list-style:none;margin:22px 0 0;padding:0}
.days li{border-top:1px solid var(--rule)}
.days a{display:block;padding:16px 0;text-decoration:none}
.days a b{display:block;font:400 24px/1.15 var(--serif);color:var(--co)}
.days a span{display:block;margin-top:6px;color:#3B4056;font-size:16px;max-width:66ch}
.days a:hover b{text-decoration:underline;text-underline-offset:4px;text-decoration-thickness:1px}
.pn{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;margin:36px 0 0}
.pn a{display:inline-flex;align-items:center;min-height:44px;color:var(--co);font-weight:600;text-decoration:none}
.pn a:hover{text-decoration:underline}
.sigs a.t{padding:8px 0;margin-top:2px}
@media(max-width:560px){.sx{grid-template-columns:1fr}.mail-top{padding:22px 20px 26px}.sigs{padding:0 20px}.mail-sec{padding:26px 20px 4px}
.mail-f{padding:18px 20px 22px}.mail-h{padding:12px 20px}.buy .btn{width:100%}.rows b{font-size:24px}}
"""

FOOT = ('<footer class="foot"><div class="w">' + ENDERECO_RODAPE + '<span>© 2026 NowHawk. Todos os direitos reservados.</span>'
        '<nav aria-label="Rodapé"><a href="/">Início</a><a href="/#radar">Radar ao vivo</a><a href="/conjuntura/">Resumo da conjuntura</a><a href="/exemplo/">Brief de exemplo</a>'
        '<a href="/setores/">Setores</a><a href="/indicadores/">Indicadores</a><a href="/expectativas/">Projeções</a><a href="/copom/">Copom</a><a href="/agenda/">Agenda econômica</a>'
        '<a href="/termometro/">Termômetro</a><a href="/metodo/">Nossos padrões</a><a href="/quem-faz/">Quem faz</a><a href="/imprensa/">Imprensa</a><a href="/radar-executivo/">Radar executivo</a><a href="/artigos/">Artigos</a><a href="/videos/">Vídeos</a>'
        '<a href="/#start">Assinar</a><a href="/termos/">Termos</a><a href="/privacidade/">Privacidade</a><a href="/en/">English</a><a href="https://www.youtube.com/@nowhawk" rel="me noopener">YouTube</a><a href="https://www.linkedin.com/company/nowhawk/" rel="me noopener">LinkedIn</a><a href="https://www.instagram.com/nowhawkintelligence/" rel="me noopener">Instagram</a></nav>'
        '<span class="cr">Site criado por NeuroplianceLAB</span></div></footer>')

PRICE = '7 dias grátis, sem cartão. Depois, R$&nbsp;19,90 por mês ou R$&nbsp;199 por ano, só se você quiser.'


def sector_list():
    return [s for s in brief.SECTORS]


def name_lower(slug):
    n = brief.SECTOR[slug][1]
    return n[0].lower() + n[1:]


def de(slug):
    return DE.get(slug, 'de ' + name_lower(slug))


def watch(slug):
    return [w[0].upper() + w[1:] for w in brief.SECTOR[slug][3].split(', ')]


def editions():
    """slug -> that sector's editions, newest first."""
    out = {}
    if not os.path.isdir(ARCHIVE):
        return out
    for d in sorted((x for x in os.listdir(ARCHIVE) if re.match(r'^\d{4}-\d{2}-\d{2}$', x)), reverse=True):
        folder = os.path.join(ARCHIVE, d)
        for f in sorted(os.listdir(folder)):
            if not f.endswith('.json'):
                continue
            try:
                rec = json.load(open(os.path.join(folder, f), encoding='utf-8'))
            except (OSError, ValueError):
                continue
            if rec.get('sector') in brief.SECTOR and rec.get('sinais'):
                out.setdefault(rec['sector'], []).append(rec)
    return out


def pick(recs, today):
    """The latest real edition from before today; else the robot's sample; never today's edition."""
    recs = recs or []
    real = [r for r in recs if r.get('kind') == 'edicao' and r.get('date', '') < today]
    if real:
        return real[0]
    sample = [r for r in recs if r.get('kind') == 'exemplo']
    return sample[0] if sample else None


def day_txt(iso):
    try:
        return brief.long_date(date.fromisoformat(iso))
    except ValueError:
        return iso


def safe(u):
    return u if re.match(r'^https?://', u or '') else '#'


def card(rec, mark):
    slug, sig = rec['sector'], rec['sinais']
    subj = rec.get('subject') if rec.get('kind') == 'edicao' else f'{brief.SECTOR[slug][2]}: {len(sig)} sinais para hoje'
    items = []
    for s in sig:
        p = int(s.get('peso') or 1)
        cls = 'hi' if p >= 4 else 'mid' if p == 3 else ''
        u = esc(safe(s.get('url')))
        items.append(
            f'<li><p class="m"><i class="{cls}" aria-hidden="true"></i>Peso {p} de 5, {esc(s.get("fonte"))}</p>'
            f'<a class="t" href="{u}" target="_blank" rel="noopener">{esc(s.get("titulo"))}</a>'
            f'<p class="pq"><b>Por que importa:</b> {esc(s.get("por_que"))}</p>'
            f'<p class="ln"><a href="{u}" target="_blank" rel="noopener">Ler na fonte</a></p></li>')
    nums = ''
    if rec.get('numeros'):
        nums = ('<section class="mail-sec" aria-label="Números do dia"><h3 aria-level="2">Números do dia.</h3><p class="sub">Banco Central do Brasil e IBGE</p>'
                '<ul class="rows">' + ''.join(f'<li><span>{esc(a)}<small>{esc(c)}</small></span><b>{esc(b)}</b></li>'
                                              for a, b, c in rec['numeros']) + '</ul></section>')
    fx = rec.get('focus') or {}
    fxh = ''
    if fx.get('rows'):
        arrow = {1: '▲ ', -1: '▼ ', 0: ''}
        fxh = ('<section class="mail-sec" aria-label="O que o mercado espera"><h3>O que o mercado espera.</h3>'
               f'<p class="sub">Boletim Focus de {esc(fx.get("date"))}, do Banco Central: a mediana das projeções para {esc(fx.get("year"))}</p>'
               '<ul class="rows">' + ''.join(
                   f'<li><span>{esc(r[0])}<small>{(arrow.get(r[3], "") + "há 4 semanas: " + esc(r[2])) if r[2] else ""}</small></span>'
                   f'<b>{esc(r[1])}</b></li>' for r in fx['rows']) + '</ul></section>')
    d = day_txt(rec['date'])
    return (f'<article class="mail" aria-label="Morning Brief de {esc(rec["name"])}">'
            f'<div class="mail-h"><span>De: <b>NowHawk Morning Brief</b></span><span>Assunto: <b>{esc(subj)}</b></span></div>'
            f'<div class="mail-top"><div class="bm">{mark}Morning Brief</div><p class="d">{esc(d[0].upper() + d[1:])}</p>'
            f'<p class="s">{esc(rec["name"])}. {len(sig)} sinais, cerca de três minutos.</p>'
            f'<p class="ab">{esc(rec.get("abertura"))}</p></div>'
            f'<ol class="sigs">{"".join(items)}</ol>{nums}{fxh}'
            '<p class="mail-f">Informação e análise de notícias públicas, não recomendação de investimento. '
            'Para trocar de setor ou cancelar, basta responder o e-mail.</p></article>')


def note(rec):
    d = day_txt(rec['date'])
    if rec.get('kind') == 'edicao':
        return (f'<p class="note">Edição de {esc(d)}. A edição de hoje aparece aqui no próximo dia útil.</p>')
    return (f'<p class="note">Exemplo escrito pelo robô do Morning Brief com as manchetes de {esc(d)}. '
            'As edições chegam de segunda a sexta, antes das 7h.</p>')


def head(title, desc, url, ld, icon_tag, og_title):
    ld_txt = json.dumps(ld, ensure_ascii=False).replace('</', '<\\/')
    return f'''<!DOCTYPE html>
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
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="NowHawk">
<meta property="og:locale" content="pt_BR">
<meta property="og:title" content="{esc(og_title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{SITE}assets/og-pt-3.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITE}assets/og-pt-3.png">
<meta name="theme-color" content="#1534C9">
{icon_tag}
<link rel="apple-touch-icon" href="{SITE}assets/apple-touch-icon.png">
<link rel="preload" href="/assets/fonts/instrument-serif-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/instrument-sans-var.woff2" as="font" type="font/woff2" crossorigin>
<style>{CSS}{EXTRA_CSS}</style>
<script type="application/ld+json">{ld_txt}</script>
<script defer src="https://cloud.umami.is/script.js" data-website-id="e9d4a90c-9717-4183-8d10-47822b18810d" data-domains="nowhawk.com,www.nowhawk.com"></script>
</head>
<body>
<header class="top"><div class="w"><a class="brand" href="/">{brand_mark[0]}NowHawk</a><a class="cta" href="/#teste">Testar grátis</a></div></header>
'''


brand_mark = ['']


def crumbs_ld(url, trail):
    return {'@type': 'BreadcrumbList', '@id': url + '#crumbs', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': u} for i, (n, u) in enumerate(trail)]}


def service_ld(url, slug=None):
    name = 'NowHawk Morning Brief' + (f': {brief.SECTOR[slug][1]}' if slug else '')
    offer = lambda nm, price, per: {
        '@type': 'Offer', 'name': nm, 'price': price, 'priceCurrency': 'BRL', 'availability': 'https://schema.org/InStock',
        'url': SITE + (f'?setor={slug}' if slug else '') + '#start',
        'priceSpecification': {'@type': 'UnitPriceSpecification', 'price': price, 'priceCurrency': 'BRL', 'billingDuration': per}}
    return {'@type': 'Service', '@id': url + '#service', 'name': name, 'provider': ORG_REF,
            'serviceType': 'Boletim diário de inteligência de mercado por e-mail', 'areaServed': 'BR', 'inLanguage': 'pt-BR',
            'offers': [offer('Plano mensal', '19.90', 'P1M'), offer('Plano anual', '199.00', 'P1Y')]}


def write(out_dir, rel, page):
    folder = os.path.join(out_dir, rel)
    os.makedirs(folder, exist_ok=True)
    open(os.path.join(folder, 'index.html'), 'w', encoding='utf-8').write(page)
    print('built', SITE + rel + '/')


def picker(current=None, anchor=''):
    return '<ul class="pick">' + ''.join(
        f'<li><a href="/setores/{s[0]}/{anchor}"{" aria-current=page" if s[0] == current else ""}>{esc(s[1])}</a></li>'
        for s in sector_list()) + '</ul>'


def build_sector(slug, rec, out_dir, icon_tag, mark, past=''):
    name = brief.SECTOR[slug][1]
    url = f'{SITE}setores/{slug}/'
    title = f'Notícias {de(slug)} que importam, antes das 7h | NowHawk'
    desc = (f'O Morning Brief de {name}: todo dia útil, antes das 7h, os 3 a 5 sinais do Brasil e do mundo que mais mexem com '
            f'{ALVO[slug]}, com o motivo e a fonte de cada um. Veja um exemplo real. R$ 19,90 por mês.')
    faq = [
        (f'O que vem no Morning Brief de {name}?',
         'Um e-mail todo dia útil, antes das 7h, com 3 a 5 sinais escolhidos para o setor. Cada sinal tem peso de 1 a 5, '
         'o motivo de importar e o link da fonte. O e-mail também traz Selic, dólar, IPCA e o que o mercado espera, pelo Boletim Focus.'),
        ('Quanto custa?', 'Você pode testar 7 dias grátis, sem cartão. Depois, R$ 19,90 por mês ou R$ 199 por ano, pagos no Asaas '
                          'com Pix, boleto ou cartão. Nos 7 dias depois de pagar, '
                          'você pode desistir e receber todo o dinheiro de volta.'),
        ('Posso trocar de setor depois?', 'Sim. Responda qualquer Morning Brief pedindo a troca, e o brief seguinte já chega do novo setor.'),
        ('É recomendação de investimento?', 'Não. É informação e análise de notícias públicas. O Morning Brief nunca recomenda comprar '
                                            'ou vender ativos.'),
    ]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', '@id': url + '#page', 'url': url, 'name': title, 'description': desc, 'inLanguage': 'pt-BR',
         'isPartOf': {'@id': SITE + '#website'}, 'publisher': ORG_REF, 'breadcrumb': {'@id': url + '#crumbs'},
         'mainEntity': {'@id': url + '#service'}, **({'dateModified': rec['date']} if rec else {})},
        crumbs_ld(url, [('Início', SITE), ('Setores', SITE + 'setores/'), (name, url)]),
        service_ld(url, slug),
        {'@type': 'FAQPage', '@id': url + '#faq', 'inLanguage': 'pt-BR', 'mainEntity': [
            {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]},
    ]}
    sample = (card(rec, mark) + note(rec)) if rec else \
        '<p class="empty">O primeiro exemplo deste setor aparece aqui depois da próxima edição do Morning Brief.</p>'
    others = ''.join(f'<li><a href="/setores/{s[0]}/">{esc(s[1])}</a></li>' for s in sector_list() if s[0] != slug)
    buy = (f'<a class="btn btn-co" href="/?setor={slug}#teste">Testar 7 dias grátis</a>'
           f'<a class="try" href="/?setor={slug}#start">Assinar {esc(name)}</a>')
    page = head(title, desc, url, ld, icon_tag, f'{name}: o Morning Brief do setor') + f'''<main class="w">
<nav class="crumbs" aria-label="Você está em"><a href="/">Início</a> / <a href="/setores/">Setores</a> / {esc(name)}</nav>
<h1>{esc(name)}, todo dia útil antes das 7h.</h1>
<p class="lead">O Morning Brief de {esc(name)} traz os 3 a 5 sinais do Brasil e do mundo que mais mexem com {esc(ALVO[slug])}, cada um com o motivo de importar e a fonte. Leitura de três minutos.</p>
<div class="buy">{buy}<p>{PRICE}</p></div>
<section class="sec" aria-labelledby="w-t"><h2 id="w-t">O que o falcão vigia neste setor</h2>
<ul class="tags">{"".join(f"<li>{esc(w)}</li>" for w in watch(slug))}</ul></section>
<section class="sec" id="exemplo" aria-labelledby="ex-t"><h2 id="ex-t">Um brief de verdade</h2>
<p>É assim que ele chega no seu e-mail. Toque em um título para abrir a notícia na fonte.</p>
{sample}</section>
{past}
<section class="sec" aria-labelledby="how-t"><h2 id="how-t">Como funciona</h2><ol class="how">
<li><span>Você assina e escolhe {esc(name)}. O pagamento é no Asaas, com Pix, boleto ou cartão.</span></li>
<li><span>Todo dia útil de madrugada, o robô do NowHawk lê as manchetes do Brasil e do mundo e escolhe as que mais importam para o setor, usando só o que as fontes publicaram.</span></li>
<li><span>Antes das 7h, o brief chega no seu e-mail, com o motivo de cada sinal e a fonte de cada linha.</span></li>
</ol></section>
<section class="sec qa" aria-labelledby="qa-t"><h2 id="qa-t">Perguntas</h2>
{"".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in faq)}</section>
<section class="sec" aria-labelledby="o-t"><h2 id="o-t">Outros setores</h2><ul class="pick">{others}</ul></section>
<aside class="box" aria-labelledby="box-t" style="margin-top:48px"><h2 id="box-t">Receba o próximo antes das 7h.</h2><p>{PRICE} Cancele quando quiser, respondendo qualquer brief.</p><a class="btn" href="/?setor={slug}#teste">Testar 7 dias grátis</a><a class="try" href="/?setor={slug}#start">Assinar {esc(name)}</a></aside>
</main>
{FOOT}
</body>
</html>
'''
    write(out_dir, f'setores/{slug}', page)
    return url


def build_index(picked, out_dir, icon_tag):
    url = SITE + 'setores/'
    title = 'Um Morning Brief para cada setor | NowHawk'
    desc = ('Varejo, finanças, tecnologia, energia, saúde, mídia, indústria e setor público: escolha o seu e receba todo dia útil, '
            'antes das 7h, os sinais que mais importam, com a fonte de cada linha.')
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'CollectionPage', '@id': url + '#page', 'url': url, 'name': title, 'description': desc, 'inLanguage': 'pt-BR',
         'isPartOf': {'@id': SITE + '#website'}, 'publisher': ORG_REF, 'breadcrumb': {'@id': url + '#crumbs'},
         'mainEntity': {'@type': 'ItemList', 'itemListElement': [
             {'@type': 'ListItem', 'position': i + 1, 'name': s[1], 'url': f'{url}{s[0]}/'} for i, s in enumerate(sector_list())]}},
        crumbs_ld(url, [('Início', SITE), ('Setores', url)]),
    ]}
    cards = []
    for s in sector_list():
        rec = picked.get(s[0])
        top = ''
        if rec and rec.get('sinais'):
            t = rec['sinais'][0]['titulo'].strip()
            top = f' Exemplo: {esc(t)}{"" if t[-1:] in ".?!" else "."}'
        cards.append(f'<li><a href="/setores/{s[0]}/"><h2>{esc(s[1])}</h2>'
                     f'<p>Para {esc(ALVO[s[0]])}.{top}</p><span>Ver um brief e assinar</span></a></li>')
    page = head(title, desc, url, ld, icon_tag, 'Um Morning Brief para cada setor') + f'''<main class="w">
<nav class="crumbs" aria-label="Você está em"><a href="/">Início</a> / Setores</nav>
<h1>Um Morning Brief para cada setor.</h1>
<p class="lead">Escolha o setor que você acompanha. Todo dia útil, antes das 7h, chegam os 3 a 5 sinais que mais importam para ele, cada um com o motivo e a fonte.</p>
<ul class="sx">{"".join(cards)}</ul>
<aside class="box" aria-labelledby="box-t" style="margin-top:48px"><h2 id="box-t">Não sabe qual escolher?</h2><p>Comece pelo setor da sua empresa. Você pode trocar quando quiser, respondendo qualquer brief. {PRICE}</p><a class="btn" href="/#teste">Testar 7 dias grátis</a><a class="try" href="/#start">Assinar o Morning Brief</a></aside>
</main>
{FOOT}
</body>
</html>
'''
    write(out_dir, 'setores', page)
    return url


def build_exemplo(picked, out_dir, icon_tag, mark):
    slug = DEFAULT if picked.get(DEFAULT) else next((s[0] for s in sector_list() if picked.get(s[0])), DEFAULT)
    rec = picked.get(slug)
    name = brief.SECTOR[slug][1]
    url = SITE + 'exemplo/'
    title = 'Veja um Morning Brief de verdade | NowHawk'
    desc = ('Um exemplo real do Morning Brief do NowHawk, do jeito que chega no e-mail todo dia útil antes das 7h: '
            '3 a 5 sinais do seu setor, o motivo de cada um e a fonte.')
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', '@id': url + '#page', 'url': url, 'name': title, 'description': desc, 'inLanguage': 'pt-BR',
         'isPartOf': {'@id': SITE + '#website'}, 'publisher': ORG_REF, 'breadcrumb': {'@id': url + '#crumbs'},
         'about': {'@id': SITE + '#morning-brief'}, **({'dateModified': rec['date']} if rec else {})},
        crumbs_ld(url, [('Início', SITE), ('Brief de exemplo', url)]),
    ]}
    sample = (card(rec, mark) + note(rec)) if rec else \
        '<p class="empty">O primeiro exemplo aparece aqui depois da próxima edição do Morning Brief.</p>'
    page = head(title, desc, url, ld, icon_tag, 'Veja um Morning Brief de verdade') + f'''<main class="w">
<nav class="crumbs" aria-label="Você está em"><a href="/">Início</a> / Brief de exemplo</nav>
<h1>Veja um Morning Brief de verdade.</h1>
<p class="lead">É assim que ele chega no seu e-mail, todo dia útil antes das 7h. Este é o de {esc(name)}. Para ver o de outro setor, escolha abaixo.</p>
{picker(slug, '#exemplo')}
{sample}
<aside class="box" aria-labelledby="box-t" style="margin-top:48px"><h2 id="box-t">Receba o seu antes das 7h.</h2><p>A primeira semana é grátis, sem cartão. Depois, R$&nbsp;19,90 por mês ou R$&nbsp;199 por ano, só se você quiser.</p><a class="btn" href="/?setor={slug}#teste">Testar 7 dias grátis</a><a class="try" href="/?setor={slug}#start">Assinar o Morning Brief</a></aside>
</main>
{FOOT}
</body>
</html>
'''
    write(out_dir, 'exemplo', page)
    return url


def shown_since(rec):
    """When a page started showing this edition: 00:00 (Brasília) the day after a real edition; a sample from its day."""
    if not rec:
        return None
    d = date.fromisoformat(rec['date'])
    if rec.get('kind') == 'edicao':
        d += timedelta(days=1)
    return datetime(d.year, d.month, d.day, 3, 0).strftime('%Y-%m-%dT%H:%M:%SZ')  # 00:00 Brasília = 03:00 UTC


def build_all(out_dir, home_html, past=None):
    """Writes /exemplo/, /setores/ and the 8 sector pages; returns (url, changefreq, priority, lastmod) for the sitemap.
    past(slug) gives the 'Edições anteriores' block of a sector page."""
    icon_tag, mark = brand(home_html)
    brand_mark[0] = mark
    today = datetime.now(BRT).date().isoformat()
    eds = editions()
    picked = {s[0]: pick(eds.get(s[0]), today) for s in sector_list()}
    lm = {s: shown_since(r) for s, r in picked.items()}
    newest = max((v for v in lm.values() if v), default=None)
    ex_slug = DEFAULT if picked.get(DEFAULT) else next((s[0] for s in sector_list() if picked.get(s[0])), DEFAULT)
    urls = [(build_exemplo(picked, out_dir, icon_tag, mark), 'daily', '0.8', lm.get(ex_slug)),
            (build_index(picked, out_dir, icon_tag), 'daily', '0.7', newest)]
    for s in sector_list():
        urls.append((build_sector(s[0], picked.get(s[0]), out_dir, icon_tag, mark, past(s[0]) if past else ''),
                     'daily', '0.8', lm.get(s[0])))
    return urls
