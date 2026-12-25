"""Brazil's key numbers in English, for readers and search engines that ask in English.

Four pages, rebuilt at every deploy from the same files as the Portuguese ones (no new source, no new number):
  /en/brazil-interest-rate/       Selic rate today, Copom meeting schedule, history and forecast   (pair of /copom/)
  /en/brazil-inflation-rate/      IPCA, month by month                                             (pair of /ipca/)
  /en/brazil-economic-forecast/   Focus survey: dollar, inflation, Selic and GDP                   (pair of /expectativas/)
  /en/brazil-economic-calendar/   confirmed dates of the year                                      (pair of /calendario-economico/)
Each pair is linked with hreflang in both directions. Standard library only.
"""
import os
import re
from datetime import date, datetime, timedelta, timezone

import arquivo
import calendario
import divulgacoes as dv
import setores
from arquivo import DIAS_EN, MESES_EN
from pages import SITE, esc

JUROS, INFLA, PREV, CAL = ('en/brazil-interest-rate/', 'en/brazil-inflation-rate/', 'en/brazil-economic-forecast/',
                           'en/brazil-economic-calendar/')
PARES = {JUROS: 'copom/', INFLA: 'ipca/', PREV: 'expectativas/', CAL: 'calendario-economico/'}
NOMES = {JUROS: 'Interest rate and Copom', INFLA: 'Inflation rate', PREV: 'Market forecast', CAL: 'Economic calendar'}
AVISO = 'Information and analysis, not investment advice.'
IBGE_EN = [('IPCA-15', 'IPCA-15, mid-month inflation'), ('IPCA', 'IPCA, official inflation'), ('PNAD', 'Unemployment rate (PNAD Contínua)'),
           ('PIB', 'GDP'), ('Produção', 'Industrial production'), ('Vendas', 'Retail sales'), ('Volume', 'Services volume')]
CSS = dv.CSS + '.tbl.f td{white-space:nowrap}@media(max-width:620px){.tbl.f th,.tbl.f td{padding:12px 8px;font-size:15px}}\n'


def pct(v, p=2):
    return f'{v:.{p}f}%'


def brl(v, p=2):
    return f'R${v:.{p}f}'


def dm(d):
    return f'{d.day} {MESES_EN[d.month - 1]}'


def dmy(d):
    return f'{dm(d)} {d.year}'


def my(d):
    return f'{MESES_EN[d.month - 1]} {d.year}'


def dia(d):
    return f'{DIAS_EN[d.weekday()]}, {dmy(d)}'


def encontro(a, b):
    return f'{a.day} and {b.day} {MESES_EN[b.month - 1]} {b.year}' if a.month == b.month else f'{dm(a)} and {dmy(b)}'


def iso(ddmmyyyy):
    return datetime.strptime(ddmmyyyy, '%d/%m/%Y').date()


def faq_html(faq):
    return ('<section class="sec qa" aria-labelledby="qa-t"><h2 id="qa-t">Questions</h2>'
            + ''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in faq) + '</section>')


def veja(atual):
    return ('<p class="note">More on Brazil in English: ' + ', '.join(
        f'<a href="/{p}">{esc(NOMES[p].lower().replace("copom", "Copom"))}</a>' for p in PARES if p != atual)
        + f' and the <a href="/en/big-picture/">big picture of the day</a>. {AVISO}</p>')


def grava(out_dir, rel, title, desc, h1, corpo, faq, icon_tag, now):
    url, alt = SITE + rel, SITE + PARES[rel]
    trail = [('Home', SITE + 'en/'), (NOMES[rel], url)]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', '@id': url + '#page', 'url': url, 'name': title, 'description': desc, 'inLanguage': 'en',
         'isPartOf': {'@id': SITE + '#website'}, 'publisher': arquivo.ORG, 'breadcrumb': {'@id': url + '#crumbs'}, 'dateModified': dv.z(now)},
        setores.crumbs_ld(url, trail),
        {'@type': 'FAQPage', '@id': url + '#faq', 'inLanguage': 'en', 'mainEntity': [
            {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]}]}
    body = (f'<nav class="crumbs" aria-label="You are here"><a href="/en/">Home</a> / {esc(NOMES[rel])}</nav>\n<h1>{esc(h1)}</h1>\n{corpo}\n'
            f'{faq_html(faq)}\n{veja(rel)}\n<p class="note"><a href="/{PARES[rel]}" hreflang="pt-BR">Em português</a></p>\n')
    page = arquivo.head('en', title, desc, url, alt, ld, icon_tag, 'website', CSS) + '<main class="w">\n' + body + arquivo.tail('en')
    setores.write(out_dir, rel.rstrip('/'), page)
    # the Portuguese page points back, or the pair does not count
    p = os.path.join(out_dir, PARES[rel], 'index.html')
    if os.path.exists(p):
        h = open(p, encoding='utf-8').read()
        novo = (f'<link rel="alternate" hreflang="pt-BR" href="{alt}">\n<link rel="alternate" hreflang="en" href="{url}">\n'
                f'<link rel="alternate" hreflang="x-default" href="{alt}">')
        h, n = re.subn(r'<link rel="alternate" hreflang="pt-BR" href="[^"]*">(\s*<link rel="alternate" hreflang="[^"]*" href="[^"]*">)*',
                       lambda m: novo, h, count=1)
        if n:
            open(p, 'w', encoding='utf-8').write(h)
    return url, alt


def cartoes(pares):
    return '<div class="big3">' + ''.join(f'<div><b>{esc(a)}</b><span>{esc(b)}</span></div>' for a, b in pares if a) + '</div>'


# ---------------------------------------------------------------- Selic and Copom
def juros(out_dir, icon_tag, today, focus, data, now):
    sel = dv.load(os.path.join(dv.DATA, 'selic.json'), {})
    ch = sel.get('mudancas') or []
    ind = (data.get('indicadores') or {}).get('selic') or {}
    v = ind.get('value') if ind.get('value') is not None else dv.selic_at(ch, today)
    if v is None:
        return None
    since = next((date.fromisoformat(c['desde']) for c in reversed(ch) if c['valor'] == v), None)
    meets = [(date.fromisoformat(a), date.fromisoformat(b), c) for a, b, c in dv.COPOM]
    nxt = next((m for m in meets if m[1] >= today), None)
    exp = {r['reuniao']: r['m'] for r in (focus or {}).get('selic_reunioes') or []}
    ano = nxt[1].year if nxt else today.year
    rows = ''
    for a, b, code in meets:
        if b < today:
            before, after = dv.selic_at(ch, b), dv.selic_at(ch, b + timedelta(days=1))
            if before is None or after is None or not sel.get('ultimo_dia', '') > b.isoformat():
                res = 'decision taken'
            elif abs(after - before) < .001:
                res = f'held at {pct(after)}'
            else:
                res = f'{"raised" if after > before else "cut"} from {pct(before)} to {pct(after)}'
        else:
            e = exp.get(code)
            res = f'market expects {pct(e)}' if e is not None else 'to be decided'
        rows += (f'<tr{" class=now" if nxt and b == nxt[1] else ""}><th scope="row">{esc(encontro(a, b))}</th><td>{esc(res)}</td></tr>')
    doano = [m for m in meets if m[1].year == ano]
    e_next = exp.get(nxt[2]) if nxt else None
    nxt_txt = f'The next Copom decision is on {dia(nxt[1])}.' if nxt else ''
    exp_txt = f" The market expects {pct(e_next)}, according to the central bank's Focus survey." if e_next is not None else ''
    since_txt = f', in force since {dmy(since)}' if since else ''
    title = f'Brazil interest rate today: Selic at {pct(v)} and {ano} Copom meeting dates | NowHawk'
    desc = f"The Selic, Brazil's interest rate, is at {pct(v)} a year. {nxt_txt} Full {ano} Copom meeting schedule, Selic rate history and forecast."
    an = ((focus or {}).get('anuais') or {}).get('Selic') or {}
    prev = [(y, an[y]['m']) for y in (focus or {}).get('years') or [] if y in an]
    prev_html = ''
    if prev:
        prev_html = ('<section class="sec" aria-labelledby="f-t"><h2 id="f-t">Selic rate forecast</h2><div class="scroll"><table class="tbl"><thead><tr>'
                     '<th scope="col">End of the year</th><th scope="col">Market forecast</th></tr></thead><tbody>'
                     + ''.join(f'<tr><th scope="row">{y}</th><td>{pct(m)}</td></tr>' for y, m in prev)
                     + f'</tbody></table></div><p class="src2">Median of the Focus survey, Banco Central do Brasil, published on {dmy(date.fromisoformat(focus["publicado"]))}. '
                     f'See the <a href="/{PREV}">forecasts for the dollar, inflation and GDP</a>.</p></section>')
    recent = [c for c in ch[1:] if c['desde'] >= '2025-01-02']
    hist = ''
    if len(recent) > 1:
        hist = ('<section class="sec" aria-labelledby="h-t"><h2 id="h-t">Selic rate history since 2025</h2><ul class="chg">'
                + ''.join(f'<li><b>{dmy(date.fromisoformat(c["desde"]))}</b> <span>{pct(c["valor"])} a year</span></li>' for c in reversed(recent))
                + '</ul><p class="src2">Each date is the day the new rate took effect, one day after the decision. '
                'Source: Banco Central do Brasil, SGS series 432 (Selic target).</p></section>')
    anos_ = sorted({b.year for _, b, _ in meets})
    anos_t = ', ' + ' and '.join(str(x) for x in anos_[-2:])
    lista = '; '.join(encontro(a, b).replace(f' {ano}', '') for a, b, _ in doano)
    faq = [('What is the interest rate in Brazil today?', f'The Selic target, Brazil\'s policy rate, is at {pct(v)} a year{since_txt}, according to the Banco Central do Brasil.'),
           ('When is the next Copom meeting?', f'On {encontro(nxt[0], nxt[1])}. The decision comes out late in the afternoon of the second day, Brasília time, after the market closes.' if nxt else ''),
           (f'What are the Copom meeting dates in {ano}?', f'There are {len(doano)} meetings: {lista}.' if doano else ''),
           ('What is the Selic rate?', "It is Brazil's basic interest rate. The central bank's Monetary Policy Committee, the Copom, sets it at eight meetings a year. "
            'It is the reference for the cost of credit and for fixed income returns, and it weighs on the currency.'),
           (f'What is the Selic rate forecast for {prev[0][0]}?' if prev else '', f'The market expects the Selic at {pct(prev[0][1])} at the end of {prev[0][0]}, the median of the Focus survey.' if prev else '')]
    corpo = f'''<p class="lead">The Selic, Brazil's policy rate, is at {pct(v)} a year{esc(since_txt)}. {esc(nxt_txt)}{esc(exp_txt)}</p>
{cartoes([(pct(v), 'Selic rate today'), (dm(nxt[1]) if nxt else '', 'next Copom decision'), (pct(e_next) if e_next is not None else '', 'what the market expects')])}
<section class="sec" aria-labelledby="c-t"><h2 id="c-t">Copom meeting schedule{anos_t}</h2>
<div class="scroll"><table class="tbl"><thead><tr><th scope="col">Meeting</th><th scope="col">Decision</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="src2">Dates: official calendar of the Banco Central do Brasil. Decisions: SGS series 432. Expectations: Focus survey. The central bank may change the dates or call extraordinary meetings.</p></section>
{prev_html}
{hist}'''
    return grava(out_dir, JUROS, title, desc, f'Brazil interest rate today: {pct(v)}.', corpo, [f for f in faq if f[0] and f[1]], icon_tag, now)


# ---------------------------------------------------------------- IPCA
def inflacao(out_dir, icon_tag, today, focus, months, now):
    d, m = months[-1]
    todos = dv.ipca_months()
    ult = [x for x in todos if x[1].get('mes') is not None][-24:]
    rows = ''.join(f'<tr><th scope="row">{my(dd)}</th><td>{pct(mm["mes"])}</td><td>{pct(mm["ano"])}</td><td>{pct(mm["doze"])}</td></tr>'
                   for dd, mm in reversed(ult) if None not in (mm.get('mes'), mm.get('ano'), mm.get('doze')))
    anos = [(str(dd.year), mm['ano'], 'IBGE') for dd, mm in todos if dd.month == 12 and mm.get('ano') is not None]
    if d.month != 12:
        anos.append((f'{d.year}, to {MESES_EN[d.month - 1]}', m['ano'], 'IBGE'))
    an = ((focus or {}).get('anuais') or {}).get('IPCA') or {}
    prev = [(y, an[y]['m']) for y in (focus or {}).get('years') or [] if y in an]
    anos += [(f'{y}, forecast', v, 'Focus survey') for y, v in prev]
    ano_html = ''.join(f'<tr><th scope="row">{esc(a)}</th><td>{pct(v)}</td><td>{f}</td></tr>' for a, v, f in anos)
    prox = next(((x[0], x[2]) for x in calendario.eventos(calendario.ano_do(today)) if x[0] >= today and x[1].startswith('IPCA, ')), None)
    title = f'Brazil inflation rate: {pct(m["doze"])} in {my(d)}, month by month | NowHawk'
    desc = (f"Brazil's inflation rate is {pct(m['doze'])} in the 12 months to {my(d)} (IPCA, IBGE). It was {pct(m['mes'])} in the month. "
            'See every month, inflation by year and the market forecast.')
    faq = [('What is the inflation rate in Brazil?', f'The IPCA rose {pct(m["doze"])} in the 12 months to {my(d)}, according to IBGE, the national statistics office. In the month, it rose {pct(m["mes"])}.'),
           ('When is the next inflation release?', f'On {dia(prox[0])}, by the IBGE calendar.' if prox else ''),
           ('What is the IPCA?', "It is Brazil's official consumer price index, measured by IBGE, and the reference for the central bank's inflation target."),
           (f'What is the inflation forecast for {prev[0][0]}?' if prev else '', f'The market expects {pct(prev[0][1])} in {prev[0][0]}, the median of the Focus survey of the Banco Central do Brasil.' if prev else '')]
    corpo = f'''<p class="lead">In {my(d)}, the IPCA, Brazil's official consumer price index, rose {pct(m['mes'])} in the month and {pct(m['doze'])} in 12 months.</p>
{cartoes([(pct(m['doze']), 'in 12 months'), (pct(m['mes']), f'in {my(d)}'), (pct(m['ano']), f'in {d.year}, so far' if d.month != 12 else f'in {d.year}')])}
<section class="sec" aria-labelledby="y-t"><h2 id="y-t">Brazil inflation rate by year</h2>
<div class="scroll"><table class="tbl"><thead><tr><th scope="col">Year</th><th scope="col">IPCA</th><th scope="col">Source</th></tr></thead><tbody>{ano_html}</tbody></table></div></section>
<section class="sec" aria-labelledby="m-t"><h2 id="m-t">Month by month</h2>
<div class="scroll"><table class="tbl f"><thead><tr><th scope="col">Month</th><th scope="col">In the month</th><th scope="col">In the year</th><th scope="col">In 12 months</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="src2">Source: IBGE, table 1737 (IPCA).{f' Next release: {dia(prox[0])}.' if prox else ''}</p></section>'''
    return grava(out_dir, INFLA, title, desc, f'Brazil inflation rate: {pct(m["doze"])}.', corpo, [f for f in faq if f[0] and f[1]], icon_tag, now)


# ---------------------------------------------------------------- Focus survey
def previsao(out_dir, icon_tag, data, now):
    e = data.get('expectativas') or {}
    an, years = e.get('anuais') or {}, e.get('years') or []
    if not an or not years:
        return None
    y = years[0]
    g = lambda n, yr=y: ((an.get(n) or {}).get(yr) or {}).get('m')
    ind = data.get('indicadores') or {}
    coleta = date.fromisoformat(e['date'][:10])
    LIN = [('Câmbio', 'US dollar (USD/BRL)', brl), ('IPCA', 'Inflation (IPCA)', pct), ('Selic', 'Selic interest rate', pct),
           ('PIB Total', 'GDP growth', pct), ('Taxa de desocupação', 'Unemployment', pct), ('IGP-M', 'IGP-M index', pct)]
    head = ''.join(f'<th scope="col">{esc(x)}</th>' for x in years)
    body = ''.join(f'<tr><th scope="row">{esc(lb)}</th>' + ''.join(f'<td>{fmt(g(n, x)) if g(n, x) is not None else "-"}</td>' for x in years) + '</tr>'
                   for n, lb, fmt in LIN if n in an)
    mov = ''
    nome = {'Câmbio': 'the dollar', 'IPCA': 'inflation', 'Selic': 'the Selic rate', 'PIB Total': 'GDP growth'}
    for n, lb, fmt in LIN[:4]:
        c = (an.get(n) or {}).get(y) or {}
        if c.get('m') is None or c.get('prev') is None:
            continue
        a, b = fmt(c['prev']), fmt(c['m'])
        mov += (f'<li>The forecast for {nome[n]} in {y} stayed at {b}.</li>' if a == b else
                f'<li>The forecast for {nome[n]} in {y} went {"up" if c["m"] > c["prev"] else "down"} from {a} to {b}.</li>')
    dol = ind.get('dolar') or {}
    usd_now = f' On {dmy(iso(dol["date"]))}, it was at {brl(dol["value"])}.' if dol.get('value') and re.match(r'\d\d/\d\d/\d{4}$', dol.get('date', '')) else ''
    n_ = (an.get('IPCA') or {}).get(y, {}).get('n') or 0
    quem = 'more than a hundred' if n_ >= 100 else 'dozens of'
    title = f'Brazil economic forecast {y}: USD/BRL, interest rate, inflation and GDP | NowHawk'
    desc = (f'What the market expects for Brazil in {y}: dollar at {brl(g("Câmbio"))}, Selic at {pct(g("Selic"))}, inflation of {pct(g("IPCA"))} and GDP growth of '
            f'{pct(g("PIB Total"))}, from the central bank\'s Focus survey.') if None not in (g('Câmbio'), g('Selic'), g('IPCA'), g('PIB Total')) else 'What the market expects for Brazil, from the Focus survey of the Banco Central do Brasil.'
    faq = []
    if g('Câmbio') is not None:
        faq.append((f'What is the USD/BRL forecast for {y}?', f'The market expects the dollar at {brl(g("Câmbio"))} at the end of {y}, the median of the Focus survey.{usd_now}'))
    if g('Selic') is not None:
        faq.append((f'What is the interest rate forecast for Brazil in {y}?', f'The market expects the Selic at {pct(g("Selic"))} a year at the end of {y}.'))
    if g('PIB Total') is not None:
        faq.append((f'How much will the Brazilian economy grow in {y}?', f'The market expects GDP growth of {pct(g("PIB Total"))} in {y}.'))
    faq.append(('What is the Focus survey?', 'It is a survey by the Banco Central do Brasil of banks, asset managers and consultancies on inflation, interest rates, the exchange rate, '
                'growth and public accounts. The central bank publishes the median of the answers every week, on Mondays.'))
    faq.append(('Are these NowHawk forecasts?', 'No. They are the medians published by the central bank, with no adjustment. We compare them with four weeks before to show the direction.'))
    corpo = f'''<p class="lead">What {quem} banks, asset managers and consultancies expect for Brazil, from the Focus survey of the Banco Central do Brasil.</p>
{cartoes([(brl(g('Câmbio')) if g('Câmbio') is not None else '', f'per dollar, end of {y}'), (pct(g('Selic')) if g('Selic') is not None else '', f'Selic rate, end of {y}'), (pct(g('IPCA')) if g('IPCA') is not None else '', f'inflation in {y}')])}
<section class="sec" aria-labelledby="t-t"><h2 id="t-t">Forecasts by year</h2>
<div class="scroll"><table class="tbl f"><thead><tr><th scope="col">Indicator</th>{head}</tr></thead><tbody>{body}</tbody></table></div>
<p class="src2">Median of the Focus survey, Banco Central do Brasil, answers collected up to {dmy(coleta)}. Dollar and Selic: end of the year.</p></section>
{f'<section class="sec" aria-labelledby="w-t"><h2 id="w-t">What changed in four weeks</h2><ul class="chg">{mov}</ul></section>' if mov else ''}
<p class="note">For the path of the Selic, meeting by meeting, see the <a href="/{JUROS}">Copom meeting schedule</a>.</p>'''
    return grava(out_dir, PREV, title, desc, f'Brazil economic forecast for {y}.', corpo, faq, icon_tag, now)


# ---------------------------------------------------------------- calendar
def ref_en(ref):
    """'mm/yyyy' or 'mm/yyyy a mm/yyyy' from the IBGE calendar, in words."""
    if not ref:
        return ''
    m = lambda x: f'{MESES_EN[int(x[:2]) - 1]} {x[3:]}'
    if ' a ' in ref:
        a, b = ref.split(' a ')
        ma, mb = int(a[:2]), int(b[:2])
        if a[3:] == b[3:] and mb - ma == 2 and mb % 3 == 0:
            return f'Q{mb // 3} {b[3:]}'
        return f'{m(a)} to {m(b)}'
    return m(ref)


def calend(out_dir, icon_tag, today, now):
    year = calendario.ano_do(today)
    ev = []
    for it in dv.load(os.path.join(dv.DATA, 'agenda-ano.json'), {}).get('ibge') or []:
        d = date.fromisoformat(it['data'])
        nome = next((en for p, en in IBGE_EN if it['nome'].startswith(p)), None)
        if d.year == year and nome:
            r = ref_en(it.get('ref'))
            ev.append((d, nome, ('three months to ' + r) if nome.startswith('Unemployment') and r else r, 'IBGE'))
    if not ev:
        return None
    ult = max(e[0].month for e in ev)
    for a, b, _ in dv.COPOM:
        a, b = date.fromisoformat(a), date.fromisoformat(b)
        ata = dv.ata_do(b)
        if b.year == year:
            ev.append((b, 'Copom interest rate decision', f'meeting of {encontro(a, b)}', 'Banco Central'))
        if ata.year == year:
            ev.append((ata, 'Copom minutes', 'the reasons behind the decision', 'Banco Central'))
    ev.sort(key=lambda e: (e[0], e[1]))
    fut = [e for e in ev if e[0] >= today]
    first = lambda p: next((e for e in fut if e[1].startswith(p)), None)
    ip, co, gdp = first('IPCA, '), first('Copom interest'), first('GDP')
    meses = ''
    for mth in range(1, 13):
        items = [e for e in ev if e[0].month == mth]
        lis = ''
        for d in sorted({e[0] for e in items}):
            inner = ''.join(f'<li>{esc(n)}{" <small>" + esc(x) + "</small>" if x else ""} <small>({esc(s)})</small></li>' for dt, n, x, s in items if dt == d)
            lis += f'<li><b>{d.day} {MESES_EN[d.month - 1][:3]}, {DIAS_EN[d.weekday()][:3]}</b><ul>{inner}</ul></li>'
        if lis:
            meses += f'<section class="sec" aria-labelledby="m{mth:02d}"><h2 id="m{mth:02d}">{MESES_EN[mth - 1]} {year}</h2><ul class="cal">{lis}</ul></section>\n'
    title = f'Brazil economic calendar {year}: inflation, Copom, GDP and jobs | NowHawk'
    desc = (f'Confirmed {year} dates for Brazil: ' + (f'inflation (IPCA) on {dm(ip[0])}, ' if ip else '') + (f'Copom interest rate decision on {dm(co[0])}, ' if co else '')
            + (f'GDP on {dm(gdp[0])}. ' if gdp else '') + 'Month by month, only dates already confirmed by IBGE and the central bank.')
    faq = []
    if ip:
        faq.append(('When is the next Brazil inflation release?', f'The IPCA{" for " + ip[2] if ip[2] else ""} comes out on {dia(ip[0])}, by the IBGE calendar.'))
    if co:
        faq.append(('When is the next interest rate decision in Brazil?', f'On {dia(co[0])}, late in the afternoon, Brasília time.'))
    if gdp:
        faq.append(('When is the next Brazil GDP release?', f'GDP{" for " + gdp[2] if gdp[2] else ""} comes out on {dia(gdp[0])}, by the IBGE calendar.'))
    faq.append(('When is the Focus survey published?', 'Every Monday morning, on the website of the Banco Central do Brasil. If Monday is a holiday, on the next working day.'))
    aviso = '' if ult == 12 else f'<p class="src2">IBGE has confirmed part of its dates up to {MESES_EN[ult - 1]}. The others are added here as it publishes them.</p>'
    corpo = f'''<p class="lead">The dates that move business decisions in Brazil, month by month. Only dates already confirmed by IBGE, the national statistics office, or by the central bank.</p>
{cartoes([(f'{ip[0].day} {MESES_EN[ip[0].month - 1][:3]}' if ip else '', 'next inflation release'), (f'{co[0].day} {MESES_EN[co[0].month - 1][:3]}' if co else '', 'next Copom decision'), (f'{gdp[0].day} {MESES_EN[gdp[0].month - 1][:3]}' if gdp else '', 'next GDP release')])}
{aviso}
{meses}
<p class="src2">IBGE: official release calendar. Banco Central: calendar of Copom meetings. Dates may change; always check the source.</p>'''
    return grava(out_dir, CAL, title, desc, f'Brazil economic calendar {year}.', corpo, faq, icon_tag, now)


def build_all(out_dir, home_html, data):
    """Returns sitemap rows [(url, changefreq, priority, lastmod, (pt, en))] and the urls to announce."""
    icon_tag, mark = setores.brand(home_html)
    setores.brand_mark[0] = mark
    now = datetime.now(timezone.utc)
    today = now.astimezone(dv.BRT).date()
    recs = dv.focus_files()
    focus = recs[-1] if recs else None
    months = dv.ipca_months()
    lm = dv.z(datetime(today.year, today.month, today.day, 3, tzinfo=timezone.utc))
    rows, fresh = [], []
    for nome, fn in (('juros', lambda: juros(out_dir, icon_tag, today, focus, data, now)),
                     ('inflacao', lambda: inflacao(out_dir, icon_tag, today, focus, months, now) if months else None),
                     ('previsao', lambda: previsao(out_dir, icon_tag, data, now)),
                     ('calendario', lambda: calend(out_dir, icon_tag, today, now))):
        try:
            r = fn()
        except Exception as e:  # one page never stops the others
            print(f'ingles {nome}: {str(e)[:200]}')
            continue
        if r:
            rows.append((r[0], 'daily', '0.9', lm, (r[1], r[0])))
    if today <= date(2026, 12, 28):  # new pages: tell the search engines once a day in the first days
        fresh = [r[0] for r in rows]
    return rows, fresh
