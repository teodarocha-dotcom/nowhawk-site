"""Calendario economico do ano: so datas confirmadas pelo IBGE e pelo Banco Central, mes a mes, com arquivo .ics."""
import os
from datetime import date, datetime, timedelta, timezone

import arquivo
import divulgacoes as dv
import setores
from pages import SITE, esc

URL = SITE + 'calendario-economico/'
SRC = 'https://www.ibge.gov.br/calendario-de-divulgacoes.html'


def ano_do(today):
    return today.year + 1 if today.month == 12 else today.year


def ref_txt(ref):
    if not ref:
        return ''
    m = lambda x: f'{dv.MESES[int(x[:2]) - 1]} de {x[3:]}'
    if ' a ' in ref:
        a, b = ref.split(' a ')
        ma, mb = int(a[:2]), int(b[:2])
        if a[3:] == b[3:] and mb - ma == 2 and mb % 3 == 0:
            return f'{mb // 3}º trimestre de {b[3:]}'
        return f'{m(a)} a {m(b)}'
    return m(ref)


def eventos(year):
    ev = []
    for it in dv.load(os.path.join(dv.DATA, 'agenda-ano.json'), {}).get('ibge') or []:
        d = date.fromisoformat(it['data'])
        if d.year == year:
            ref = ref_txt(it.get('ref'))
            if it['nome'].startswith('PNAD') and ref:  # the monthly rate is always a rolling quarter
                ref = 'trimestre até ' + ref
            ev.append((d, it['nome'], ref, 'IBGE', it.get('url') or SRC))
    for a, b, code in dv.COPOM:
        a, b = date.fromisoformat(a), date.fromisoformat(b)
        ata = dv.ata_do(b)
        if b.year == year:
            ev.append((b, 'Copom: decisão sobre a Selic', f'reunião de {dv.meeting_txt(a, b)}', 'Banco Central', SITE + 'copom/'))
        if ata.year == year:
            ev.append((ata, 'Ata do Copom', 'os motivos da decisão', 'Banco Central', SITE + 'copom/'))
    return sorted(set(ev), key=lambda e: (e[0], e[1]))


def ics(ev, year, now):
    def fold(s):
        out, b = [], s.encode('utf-8')
        while len(b) > 73:
            cut = 73
            while (b[cut] & 0xC0) == 0x80:
                cut -= 1
            out.append(b[:cut].decode('utf-8'))
            b = b' ' + b[cut:]
        return '\r\n'.join(out + [b.decode('utf-8')])
    q = lambda s: s.replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,')
    L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//NowHawk//Calendario economico//PT-BR', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH',
         'X-WR-CALNAME:' + q('Calendário econômico NowHawk'), 'X-WR-TIMEZONE:America/Sao_Paulo', 'REFRESH-INTERVAL;VALUE=DURATION:P1D',
         'X-PUBLISHED-TTL:P1D']
    for d, nome, extra, fonte, url in ev:
        key = ''.join(c for c in nome.lower() if c.isascii() and c.isalnum())[:24]
        ym = extra if fonte == 'IBGE' and extra else d.isoformat()
        uid = f'{key}-{"".join(c for c in ym if c.isascii() and c.isalnum())}@nowhawk.com'
        L += ['BEGIN:VEVENT', 'UID:' + uid, 'DTSTAMP:' + now.strftime('%Y%m%dT%H%M%SZ'), 'DTSTART;VALUE=DATE:' + d.strftime('%Y%m%d'),
              'DTEND;VALUE=DATE:' + (d + timedelta(days=1)).strftime('%Y%m%d'), 'SUMMARY:' + q(nome),
              'DESCRIPTION:' + q((extra + '. ' if extra else '') + f'Fonte: {fonte}. nowhawk.com/calendario-economico'), 'URL:' + url,
              'TRANSP:TRANSPARENT', 'END:VEVENT']
    return '\r\n'.join(fold(x) for x in L + ['END:VCALENDAR']) + '\r\n'


def build(out_dir, icon_tag, today):
    year = ano_do(today)
    ev = eventos(year)
    if not any(e[3] == 'IBGE' for e in ev):
        return None
    now = datetime.now(timezone.utc)
    fut = [e for e in ev if e[0] >= today]
    first = lambda p: next((e for e in fut if e[1].startswith(p)), None)
    ip, co, pib, pn = first('IPCA, '), first('Copom: decisão'), first('PIB'), first('PNAD')
    dd = lambda d: f'{d.day:02d}/{d.month:02d}'
    quando = lambda d: f'{dv.DIAS[d.weekday()]}, {dv.dmy(d)}'
    cards = ''.join(f'<div><b>{dd(e[0])}</b><span>{esc(t)}</span></div>' for e, t in (
        (ip, ('próximo IPCA' + (f', de {ip[2]}' if ip[2] else '')) if ip else ''), (co, 'próxima decisão do Copom'),
        (pib, ('próximo PIB' + (f', do {pib[2]}' if pib[2] else '')) if pib else '')) if e)
    meses = ''
    for m in range(1, 13):
        items = [e for e in ev if e[0].month == m]
        lis = ''
        for d in sorted({e[0] for e in items}):
            inner = ''.join(f'<li><a href="{esc(u)}"{"" if u.startswith(SITE) else " target=_blank rel=noopener"}>{esc(n)}</a>'
                            f'{" <small>" + esc(x) + "</small>" if x else ""} <small>({esc(s)})</small></li>'
                            for dt, n, x, s, u in items if dt == d)
            lis += f'<li><b>{dd(d)}, {dv.DIAS[d.weekday()].split("-")[0]}</b><ul>{inner}</ul></li>'
        if not lis:
            continue
        meses += (f'<section class="sec" aria-labelledby="m{m:02d}"><h2 id="m{m:02d}">{dv.MESES[m - 1].capitalize()} de {year}</h2>'
                  + f'<ul class="cal">{lis}</ul></section>')
    reun = [(date.fromisoformat(a), date.fromisoformat(b)) for a, b, _ in dv.COPOM if date.fromisoformat(b).year == year]
    reun_txt = '; '.join(dv.meeting_txt(a, b).replace(f' de {year}', '') for a, b in reun)
    faq = []
    if ip and ip[2]:
        faq.append((f'Quando sai o IPCA de {ip[2]}?', f'O IPCA de {ip[2]} sai na {quando(ip[0])}, pelo calendário do IBGE.'))
    faq.append((f'Quando são as reuniões do Copom em {year}?', f'São {len(reun)} reuniões: {reun_txt}. A decisão sai no fim da tarde do segundo dia.'))
    if pib and pib[2]:
        faq.append((f'Quando sai o PIB do {pib[2]}?', f'O PIB do {pib[2]} sai na {quando(pib[0])}, pelo calendário do IBGE.'))
    if pn and pn[2]:
        faq.append(('Quando sai a próxima taxa de desemprego?', f'A taxa do {pn[2]} sai na {quando(pn[0])}, pelo calendário do IBGE.'))
    faq.append(('Quando sai o Boletim Focus?', 'Toda segunda-feira de manhã, no site do Banco Central. Se a segunda for feriado, no dia útil seguinte.'))
    exc = [(date.fromisoformat(a), date.fromisoformat(b)) for a, b in dv.ATA_FORA_DA_TERCA.items() if a[:4] == str(year)]
    ata_exc = f', menos a de {dv.MESES[exc[0][0].month - 1]}, que sai na {quando(exc[0][1])}, por causa do feriado' if exc else ''
    ult = max(e[0].month for e in ev if e[3] == 'IBGE')
    aviso = ('' if ult == 12 else f'<p class="src2">O IBGE já confirmou parte das datas até {dv.MESES[ult - 1]}. '
             'As outras entram aqui sozinhas quando ele publicar.</p>')
    reforma = ' Para as datas dos impostos, veja a <a href="/reforma-tributaria-2027/">reforma tributária em 2027</a>.' if year == 2027 else ''
    title = f'Calendário econômico {year}: IPCA, Copom, PIB e desemprego | NowHawk'
    desc = (f'As datas confirmadas de {year}: ' + (f'IPCA{" de " + ip[2] if ip[2] else ""} em {dd(ip[0])}, ' if ip else '') + (f'Copom em {dd(co[0])}, ' if co else '')
            + (f'PIB em {dd(pib[0])}. ' if pib else '') + 'Mês a mês, com a fonte oficial e um arquivo para a sua agenda.')
    trail = [('Início', SITE), ('Calendário econômico', URL)]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', '@id': URL + '#page', 'url': URL, 'name': title, 'description': desc, 'inLanguage': 'pt-BR',
         'isPartOf': {'@id': SITE + '#website'}, 'publisher': arquivo.ORG, 'breadcrumb': {'@id': URL + '#crumbs'}, 'dateModified': dv.z(now)},
        setores.crumbs_ld(URL, trail),
        {'@type': 'FAQPage', '@id': URL + '#faq', 'inLanguage': 'pt-BR', 'mainEntity': [
            {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]}]}
    html = f'''{dv.crumbs(trail)}
<h1>Calendário econômico de {year}.</h1>
<p class="lead">As datas que movem as decisões no Brasil, mês a mês. Aqui só entra data confirmada pelo IBGE ou pelo Banco Central.</p>
<div class="big3">{cards}</div>
<p class="note"><a href="/calendario-economico.ics" download>Baixe as datas para a sua agenda</a>. Funciona no Google, no iPhone e no Outlook.</p>
{aviso}
{meses}
<p class="src2">IBGE: calendário oficial de divulgações. Banco Central: calendário das reuniões do Copom; a ata sai na terça-feira seguinte à decisão{ata_exc}. As datas podem mudar; confira sempre a fonte.</p>
<section class="sec qa" aria-labelledby="qa-t"><h2 id="qa-t">Perguntas</h2>
{''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in faq)}</section>
<p class="note">Veja também a <a href="/agenda/">agenda econômica da semana</a>, o <a href="/copom/">Copom</a>, o <a href="/ipca/">IPCA mês a mês</a> e o <a href="/boletim-focus/">Boletim Focus semana a semana</a>.{reforma}</p>
'''
    setores.write(out_dir, 'calendario-economico', dv.page(title, desc, URL, ld, icon_tag, html))
    with open(os.path.join(out_dir, 'calendario-economico.ics'), 'w', encoding='utf-8', newline='') as f:
        f.write(ics(ev, year, now))
    return URL
