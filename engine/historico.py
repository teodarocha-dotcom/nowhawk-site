"""History behind the dated release pages: every weekly Boletim Focus, every monthly IPCA, the Selic target
over time and the coming official releases (IBGE calendar, Focus, Copom).

Runs in the radar workflow right after collect.py, at most once an hour, and writes:
  data/focus/AAAA-MM-DD.json   one file per Focus report (named by its Monday publication date)
  data/ipca.json               monthly IPCA: in the month, in the year and in 12 months (IBGE, table 1737)
  data/selic.json              each change of the Selic target since 2025 (Banco Central, SGS series 432)
  data/agenda.json             official releases from 14 days ago to 21 days ahead (IBGE calendar)
Open public sources only, no keys. A source that fails keeps its last file. Never fails the workflow.
Standard library only.
"""
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone

import brief
import collect

ROOT = collect.ROOT
DATA = os.path.join(ROOT, 'data')
STATE = os.path.join(DATA, 'historico-state.json')
BRT = timezone(timedelta(hours=-3))
NOW = datetime.now(timezone.utc)
TODAY = NOW.astimezone(BRT).date()
FOCUS_IND = ['IPCA', 'Selic', 'Câmbio', 'PIB Total']
# IBGE releases that move decisions (matched on the product name)
IBGE_KEEP = [
    (r'Consumidor Amplo 15\b', 'IPCA-15, a prévia da inflação'),
    (r'Consumidor Amplo(?! 15| Especial)\b', 'IPCA, a inflação oficial'),
    (r'Amostra de Domicílios Contínua Mensal|#pnadc1\b', 'PNAD Contínua: o desemprego'),
    (r'Contas Nacionais Trimestrais|#cnt\d*\b', 'PIB do trimestre'),
    (r'PIM-PF Brasil|Produção Física - Brasil', 'Produção da indústria'),
    (r'Pesquisa Mensal de Comércio|#pmc\d*\b', 'Vendas do varejo'),
    (r'Pesquisa Mensal de Serviços|#pms\d*\b', 'Volume de serviços'),
]


def load(path, default):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write('\n')


# ---------------------------------------------------------------- Boletim Focus, week by week
def focus():
    since = (TODAY - timedelta(days=120)).isoformat()
    flt = ' or '.join(f"Indicador eq '{n}'" for n in FOCUS_IND)
    rows = collect.olinda('ExpectativasMercadoAnuais', {
        '$filter': f"baseCalculo eq 0 and Data ge '{since}' and ({flt})",
        '$select': 'Indicador,IndicadorDetalhe,Data,DataReferencia,Mediana,numeroRespondentes', '$top': '20000'})
    rows = [r for r in rows if not r.get('IndicadorDetalhe') and r.get('Mediana') is not None]
    if not rows:
        raise RuntimeError('no Focus rows')
    # the report published on a Monday uses the last collection day of the week before
    weeks = {}
    for d in sorted({r['Data'] for r in rows}):
        dd = date.fromisoformat(d)
        weeks[dd - timedelta(days=dd.weekday())] = d  # keeps the last day of each week
    sel = collect.olinda('ExpectativasMercadoSelic', {
        '$filter': f"baseCalculo eq 0 and Data ge '{since}'", '$select': 'Data,Reuniao,Mediana,numeroRespondentes', '$top': '5000'})
    folder = os.path.join(DATA, 'focus')
    wrote, published = 0, set()
    for monday0, d in weeks.items():
        pub = monday0 + timedelta(days=7)  # the Monday after that week, or the next working day after a holiday
        while pub.weekday() >= 5 or pub in brief.no_send_days(pub.year) - {date(pub.year, 12, 24), date(pub.year, 12, 31)}:
            pub += timedelta(days=1)
        if pub > TODAY:
            continue
        dd = date.fromisoformat(d)
        y0 = dd.year + (1 if dd.month >= 11 else 0)
        years = [str(y) for y in (y0, y0 + 1, y0 + 2)]
        anuais = {}
        for r in rows:
            if r['Data'] == d and r['DataReferencia'] in years:
                anuais.setdefault(r['Indicador'], {})[r['DataReferencia']] = {
                    'm': round(float(r['Mediana']), 4), 'n': int(r.get('numeroRespondentes') or 0)}

        def key(r):
            m = re.match(r'R(\d+)/(\d{4})', r.get('Reuniao') or '')
            return (int(m.group(2)), int(m.group(1))) if m else (9999, 99)
        reun = [{'reuniao': r['Reuniao'], 'm': round(float(r['Mediana']), 4), 'n': int(r.get('numeroRespondentes') or 0)}
                for r in sorted((x for x in sel if x.get('Data') == d and x.get('Mediana') is not None), key=key)][:8]
        rec = {'publicado': pub.isoformat(), 'coleta': d, 'years': years, 'anuais': anuais, 'selic_reunioes': reun,
               'fonte': 'Banco Central do Brasil, Boletim Focus', 'url': 'https://www.bcb.gov.br/publicacoes/focus'}
        published.add(pub.isoformat())
        path = os.path.join(folder, pub.isoformat() + '.json')
        old = load(path, {})
        if {k: v for k, v in old.items() if k != 'visto'} != rec:
            rec['visto'] = old.get('visto') or collect.iso(NOW)
            save(path, rec)
            wrote += 1
    keep = {f'{w}.json' for w in published}
    for f in os.listdir(folder):
        if f.endswith('.json') and f[:10] >= since and f not in keep:
            os.remove(os.path.join(folder, f))
    return f'focus: {len(weeks)} weeks, {wrote} written'


# ---------------------------------------------------------------- IPCA, month by month
def ipca():
    rows = json.loads(collect.get('https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/63,69,2265/p/last%2024',
                                  accept='application/json'))
    path = os.path.join(DATA, 'ipca.json')
    old = load(path, {'meses': {}})
    meses = old.get('meses') or {}
    key = {'63': 'mes', '69': 'ano', '2265': 'doze'}
    for r in rows[1:]:
        p, v = r.get('D3C', ''), r.get('V', '')
        k = key.get(r.get('D2C', ''))
        if not (k and re.match(r'^\d{6}$', p)):
            continue
        try:
            val = float(v)
        except ValueError:
            continue
        m = meses.setdefault(p, {})
        m[k] = val
        m.setdefault('visto', collect.iso(NOW))
    save(path, {'fonte': 'IBGE, tabela 1737 (IPCA)', 'url': 'https://www.ibge.gov.br/explica/inflacao.php',
                'meses': dict(sorted(meses.items()))})
    return f'ipca: {len(meses)} months'


# ---------------------------------------------------------------- Selic target, change by change
def selic():
    raw = collect.get('https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados?formato=json&dataInicial=01/01/2025&dataFinal='
                      + (TODAY + timedelta(days=60)).strftime('%d/%m/%Y'), accept='application/json', timeout=40)
    pts = [(datetime.strptime(r['data'], '%d/%m/%Y').date(), float(r['valor'])) for r in json.loads(raw)]
    pts.sort()
    changes, last = [], None
    for d, v in pts:
        if v != last:
            changes.append({'desde': d.isoformat(), 'valor': v})
            last = v
    if not changes:
        raise RuntimeError('no Selic points')
    save(os.path.join(DATA, 'selic.json'), {'fonte': 'Banco Central do Brasil, série 432 do SGS (meta Selic)',
                                            'ultimo_dia': pts[-1][0].isoformat(), 'mudancas': changes})
    return f'selic: {len(changes)} changes'


# ---------------------------------------------------------------- official calendar
def agenda(a=None, b=None, arq='agenda.json'):
    a, b = a or TODAY - timedelta(days=14), b or TODAY + timedelta(days=21)
    raw = collect.get(f'https://servicodados.ibge.gov.br/api/v3/calendario/?de={a.strftime("%m-%d-%Y")}&ate={b.strftime("%m-%d-%Y")}&qtd=300',
                      accept='application/json', timeout=40)
    items = json.loads(raw).get('items') or []
    out, skipped = [], set()
    for it in items:
        name = (it.get('nome_produto') or it.get('titulo') or '').strip()
        both = (it.get('titulo') or '') + ' | ' + (it.get('nome_produto') or '')
        label = next((lb for rx, lb in IBGE_KEEP if re.search(rx, both)), None)
        if not label:
            skipped.add(name)
            continue
        try:
            when = datetime.strptime(it['data_divulgacao'], '%d/%m/%Y %H:%M:%S')
        except (KeyError, ValueError):
            continue
        ref = ''
        mi, yi, mf, yf = (it.get(k) for k in ('mes_referencia_inicio', 'ano_referencia_inicio', 'mes_referencia_fim', 'ano_referencia_fim'))
        if mf and yf:
            ref = f'{int(mf):02d}/{yf}' if (mi, yi) == (mf, yf) else f'{int(mi):02d}/{yi} a {int(mf):02d}/{yf}'
        elif arq != 'agenda.json' and mi and yi:  # monthly releases only fill the start
            ref = f'{int(mi):02d}/{yi}'
        # the calendar lists 12:00 for nearly every release, which is not the real time: keep the day only
        out.append({'data': when.strftime('%Y-%m-%d'), 'hora': '' if when.strftime('%H:%M') == '12:00' else when.strftime('%H:%M'), 'nome': label, 'produto': (it.get('titulo') or name).strip(),
                    'ref': ref, 'fonte': 'IBGE', 'url': it.get('link') or ''})
    out.sort(key=lambda x: (x['data'], x['hora'], x['nome']))
    if arq != 'agenda.json' and not out:
        raise RuntimeError('empty calendar')
    save(os.path.join(DATA, arq), {'fonte': 'IBGE, calendário de divulgações', 'de': a.isoformat(), 'ate': b.isoformat(),
                                             'ibge': out})
    return f'agenda: {len(out)} IBGE releases kept; others: ' + '; '.join(sorted(skipped))[:1500]


def agenda_ano():
    y = TODAY.year + 1 if TODAY.month == 12 else TODAY.year
    return agenda(TODAY.replace(year=y, month=1, day=1), TODAY.replace(year=y, month=12, day=31), 'agenda-ano.json')


def main():
    state = load(STATE, {})
    last = state.get('at')
    if last and not os.environ.get('HIST_FORCE'):
        age = (NOW - datetime.fromisoformat(last.replace('Z', '+00:00'))).total_seconds()
        # Monday morning (11:00-15:00 UTC) until this week's Focus file exists: check every run, so the
        # new report reaches the site minutes after the Banco Central publishes it.
        focus_wait = (NOW.weekday() == 0 and 11 <= NOW.hour < 15
                      and not os.path.exists(os.path.join(DATA, 'focus', NOW.strftime('%Y-%m-%d') + '.json')))
        if age < 55 * 60 and not focus_wait:
            print('historico: ran less than an hour ago')
            return 0
    for name, fn in (('focus', focus), ('ipca', ipca), ('selic', selic), ('agenda', agenda), ('agenda-ano', agenda_ano)):
        try:
            print(fn())
            state[name] = {'ok': True, 'at': collect.iso(NOW)}
        except Exception as e:  # keep the last good file
            print(f'historico {name}: {str(e)[:200]}', file=sys.stderr)
            state[name] = {'ok': False, 'at': (state.get(name) or {}).get('at'), 'error': str(e)[:200]}
    state['at'] = collect.iso(NOW)
    save(STATE, state)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:  # never stop the radar
        print(f'historico: {e}', file=sys.stderr)
        sys.exit(0)
