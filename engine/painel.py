"""The private dashboard at nowhawk.com/painel/: sales and subscribers (Asaas), the Morning Brief list (Resend),
the health of every robot (GitHub Actions, radar, summaries, briefs), the site's pages and the day's numbers.

The site and this repository are public, so the numbers are never written in the clear: they are encrypted
with AES-256-GCM under a key derived (PBKDF2-SHA256, 600,000 rounds) from the DASH_PASSWORD secret, and the
page decrypts them in the reader's browser after the password is typed. Totals only: no name, e-mail or
document of any customer is collected here. The workflow log shows no number either.

  python3 engine/painel.py _site     write _site/painel/index.html and, with DASH_PASSWORD, _site/painel/dados.json

Needs the cryptography package for the encryption (installed by the workflow). Standard library otherwise.
"""
import base64
import hashlib
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brief  # noqa: E402

ROOT = brief.ROOT
DATA = os.path.join(ROOT, 'data')
BRT = timezone(timedelta(hours=-3))
ITER = 600_000
NOW = datetime.now(timezone.utc)
TODAY = NOW.astimezone(BRT).date()


def load(path, default):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def iso(t):
    return t.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ') if t else None


def quiet(e):
    """An error message safe for the public log: its kind only."""
    return type(e).__name__


# ---------------------------------------------------------------- sales and subscribers (Asaas)
def negocio():
    if not os.environ.get('ASAAS_API_KEY', '').strip():
        return {'ligado': False}
    import asaas
    links = (load(os.path.join(DATA, 'assinar.json'), {}).get('links') or {})
    if not links:
        return {'ligado': False}
    by_link = {v['id']: (slug, plan) for slug, plans in links.items() for plan, v in plans.items()}
    pays = [p for p in asaas.pages('/payments', {'dateCreated[ge]': (TODAY - timedelta(days=400)).isoformat()})
            if not p.get('deleted')]
    sub_link = {p['subscription']: p['paymentLink'] for p in pays if p.get('subscription') and p.get('paymentLink') in by_link}
    unknown = {p['subscription'] for p in pays if p.get('subscription') and p['subscription'] not in sub_link
               and not p.get('paymentLink') and p.get('status') in asaas.PAID}
    for sid in list(unknown)[:30]:
        try:
            for q in asaas.pages('/payments', {'subscription': sid}, cap=5):
                if q.get('paymentLink') in by_link:
                    sub_link[sid] = q['paymentLink']
                    break
        except Exception:
            pass
    months = {}
    windows = {}
    vendas = []
    refunds_30 = 0
    for p in pays:
        link = p.get('paymentLink') if p.get('paymentLink') in by_link else sub_link.get(p.get('subscription'))
        if link not in by_link:
            continue
        slug, plan = by_link[link]
        if p.get('status') in ('REFUNDED', 'REFUND_REQUESTED', 'REFUND_IN_PROGRESS', 'CHARGEBACK_REQUESTED'):
            d = asaas.day(p.get('refundedDate') or p.get('dateCreated'))
            if d and d >= TODAY - timedelta(days=30):
                refunds_30 += 1
            continue
        if p.get('status') not in asaas.PAID or not p.get('customer'):
            continue
        paid = (asaas.day(p.get('confirmedDate')) or asaas.day(p.get('paymentDate')) or asaas.day(p.get('clientPaymentDate'))
                or asaas.day(p.get('dateCreated')))
        if not paid:
            continue
        value, net = float(p.get('value') or 0), float(p.get('netValue') or p.get('value') or 0)
        m = months.setdefault(paid.strftime('%Y-%m'), {'bruto': 0.0, 'liquido': 0.0, 'vendas': 0})
        m['bruto'] += value
        m['liquido'] += net
        m['vendas'] += 1
        vendas.append({'data': paid.isoformat(), 'setor': brief.SECTOR[slug][1] if slug in brief.SECTOR else slug,
                       'plano': plan, 'valor': round(value, 2)})
        start = max(paid, asaas.day(p.get('dueDate')) or paid)
        until = start + timedelta(days=asaas.PLANS[plan]['days'] + asaas.GRACE_DAYS)
        w = windows.setdefault(p['customer'], {}).setdefault(slug, {'first': paid, 'until': until, 'plan': plan})
        w['first'], w['until'] = min(w['first'], paid), max(w['until'], until)

    def active_on(d):
        subs = [(c, s, w) for c, v in windows.items() for s, w in v.items() if w['first'] <= d <= w['until']]
        return subs, {c for c, _, _ in subs}

    subs, people = active_on(TODAY)
    por_setor = {}
    for _, s, _ in subs:
        por_setor[s] = por_setor.get(s, 0) + 1
    por_plano = {'mensal': sum(1 for _, _, w in subs if w['plan'] == 'mensal'),
                 'anual': sum(1 for _, _, w in subs if w['plan'] == 'anual')}
    first_of = {c: min(w['first'] for w in v.values()) for c, v in windows.items()}
    last_of = {c: max(w['until'] for w in v.values()) for c, v in windows.items()}
    semanas = []
    for k in range(11, -1, -1):
        d = TODAY - timedelta(days=7 * k)
        semanas.append([d.isoformat(), len(active_on(d)[1])])
    mes_lista = []
    for k in range(11, -1, -1):
        y, mo = TODAY.year, TODAY.month - k
        while mo <= 0:
            y, mo = y - 1, mo + 12
        key = f'{y}-{mo:02d}'
        r = months.get(key, {})
        mes_lista.append([key, round(r.get('bruto', 0.0), 2), round(r.get('liquido', 0.0), 2), r.get('vendas', 0)])
    this_m, last_m = mes_lista[-1], mes_lista[-2]
    return {
        'ligado': True,
        'assinantes': len(people), 'assinaturas': len(subs),
        'por_plano': por_plano,
        'por_setor': [[brief.SECTOR[s][1], por_setor.get(s, 0)] for s in brief.SECTOR],
        'novos_7': sum(1 for c, f in first_of.items() if f >= TODAY - timedelta(days=7)),
        'novos_30': sum(1 for c, f in first_of.items() if f >= TODAY - timedelta(days=30)),
        'sairam_30': sum(1 for c in windows if c not in people and TODAY - timedelta(days=30) <= last_of[c] < TODAY),
        'reembolsos_30': refunds_30,
        'mrr': round(por_plano['mensal'] * asaas.PLANS['mensal']['value'] + por_plano['anual'] * asaas.PLANS['anual']['value'] / 12, 2),
        'receita_mes': {'bruto': this_m[1], 'liquido': this_m[2], 'vendas': this_m[3]},
        'receita_mes_anterior': {'bruto': last_m[1], 'liquido': last_m[2], 'vendas': last_m[3]},
        'receita_12m': round(sum(m[1] for m in mes_lista), 2),
        'meses': mes_lista, 'semanas': semanas,
        'ultimas_vendas': sorted(vendas, key=lambda v: v['data'], reverse=True)[:12],
    }


# ---------------------------------------------------------------- the Morning Brief list (Resend)
def lista():
    cfg = brief.config()
    out = {'ligado': bool(os.environ.get('RESEND_API_KEY') and cfg.get('segment_id'))}
    st = load(os.path.join(DATA, 'brief-state.json'), {})
    out['ultima'] = {'data': st.get('date'), 'setores': [brief.SECTOR[s][1] for s in (st.get('sent') or {}) if s in brief.SECTOR],
                     'completa': bool(st.get('complete')), 'falhas': len(st.get('failed') or {}), 'hora': st.get('at')}
    eds = 0
    folder = os.path.join(DATA, 'briefs')
    if os.path.isdir(folder):
        for d in os.listdir(folder):
            for f in os.listdir(os.path.join(folder, d)) if os.path.isdir(os.path.join(folder, d)) else []:
                if f.endswith('.json') and load(os.path.join(folder, d, f), {}).get('kind') == 'edicao':
                    eds += 1
    out['edicoes_enviadas'] = eds
    if not out['ligado']:
        return out
    try:
        import asaas
        members = asaas.segment_members(cfg)
        out['leitores'] = sum(1 for u in members.values() if not u)
        out['descadastrados'] = sum(1 for u in members.values() if u)
        if cfg.get('trial_segment_id'):
            out['semana_gratis'] = len(asaas.segment_contacts(cfg['trial_segment_id']))
    except (Exception, SystemExit) as e:
        out['erro'] = quiet(e)
    # The public state file no longer keeps broadcast ids (they showed which sectors have readers):
    # the day's broadcasts are found in Resend by their name, "Morning Brief <date> <sector>".
    status = {}
    prefix = f"Morning Brief {st.get('date')} "
    try:
        for b in (brief.resend('GET', '/broadcasts').get('data') or []):
            name = b.get('name')
            if name is None and str(b.get('created_at') or '')[:10] == str(st.get('date')):
                b = brief.resend('GET', f"/broadcasts/{b.get('id')}")
                name = b.get('name')
            if name and name.startswith(prefix) and name[len(prefix):] in brief.SECTOR:
                status[brief.SECTOR[name[len(prefix):]][1]] = b.get('status') or '?'
    except Exception:
        pass
    out['status_envio'] = status
    return out


# ---------------------------------------------------------------- robots (GitHub Actions and the data files)
def gh_runs():
    token, repo = os.environ.get('GH_TOKEN'), os.environ.get('GH_REPO')
    if not token or not repo:
        return None
    since = (NOW - timedelta(hours=24)).strftime('%Y-%m-%dT%H:%M:%SZ')
    url = f'https://api.github.com/repos/{repo}/actions/runs?per_page=100&created=%3E{urllib.parse.quote(since)}'
    req = urllib.request.Request(url, headers={'Authorization': f'Bearer {token}', 'Accept': 'application/vnd.github+json',
                                               'User-Agent': 'NowHawkPainel/1.0'})
    with urllib.request.urlopen(req, timeout=20) as r:
        runs = json.load(r).get('workflow_runs') or []
    por = {}
    falhas = []
    for r in runs:
        name = r.get('name') or '?'
        c = r.get('conclusion')
        rec = por.setdefault(name, {'ok': 0, 'falha': 0})
        if c == 'success':
            rec['ok'] += 1
        elif c in ('failure', 'timed_out', 'startup_failure'):
            rec['falha'] += 1
            falhas.append({'nome': name, 'quando': r.get('updated_at'), 'url': r.get('html_url')})
    return {'por_robo': [[k, v['ok'], v['falha']] for k, v in sorted(por.items())],
            'falhas': sorted(falhas, key=lambda f: f['quando'] or '', reverse=True)[:5]}


def robos(radar):
    out = []
    up = radar.get('updated')
    st = radar.get('status') or {}
    bad = [k for k, v in st.items() if not v.get('ok')]
    out.append({'nome': 'Radar ao vivo', 'quando': up, 'ok': bool(up) and (NOW - datetime.fromisoformat(up.replace('Z', '+00:00'))).total_seconds() < 3600 and not bad,
                'nota': ('Fontes com problema: ' + ', '.join(bad)) if bad else 'Todas as fontes respondendo'})
    cj = load(os.path.join(DATA, 'conjuntura.json'), {})
    today_recs = load(os.path.join(DATA, 'conjuntura', TODAY.isoformat() + '.json'), [])
    h = NOW.astimezone(BRT).hour
    cj_up = cj.get('updated')
    cj_ok = bool(cj_up) and ((NOW - datetime.fromisoformat(cj_up.replace('Z', '+00:00'))).total_seconds() < 2 * 3600 or not 7 <= h <= 22)
    out.append({'nome': 'Resumo da conjuntura', 'quando': cj_up, 'ok': cj_ok, 'nota': f'{len(today_recs)} resumos hoje'})
    st = load(os.path.join(DATA, 'brief-state.json'), {})
    out.append({'nome': 'Morning Brief', 'quando': st.get('at'), 'ok': not st.get('failed'),
                'nota': 'Última edição: ' + ('/'.join(reversed(st['date'].split('-'))) if st.get('date') else 'nenhuma ainda')})
    hs = load(os.path.join(DATA, 'historico-state.json'), {})
    hbad = [k for k in ('focus', 'ipca', 'selic', 'agenda') if not (hs.get(k) or {}).get('ok')]
    out.append({'nome': 'Focus, IPCA, Selic e agenda', 'quando': hs.get('at'), 'ok': bool(hs) and not hbad,
                'nota': ('Com problema: ' + ', '.join(hbad)) if hbad else 'Tudo atualizado'})
    return out


def site(out_dir):
    try:
        urls = re.findall(r'<loc>([^<]+)</loc>', open(os.path.join(out_dir, 'sitemap.xml'), encoding='utf-8').read())
    except OSError:
        urls = []
    kinds = [('Resumos da conjuntura (dias)', r'/conjuntura/\d'), ('Big picture em inglês (dias)', r'/big-picture/\d'),
             ('Edições antigas do Morning Brief', r'/setores/[a-z]+/\d'), ('Boletim Focus (semanas)', r'/boletim-focus/\d'),
             ('IPCA (meses)', r'/ipca/\d')]
    por = [[n, sum(1 for u in urls if re.search(rx, u))] for n, rx in kinds]
    por.append(['Outras páginas', len(urls) - sum(n for _, n in por)])
    return {'paginas': len(urls), 'por_tipo': por}


def mercado(radar):
    ind = radar.get('indicadores') or {}
    out = {}
    for k in ('selic', 'dolar', 'ipca12'):
        if ind.get(k):
            out[k] = {'valor': ind[k].get('value'), 'data': ind[k].get('date')}
    try:
        import divulgacoes
        nxt = next((b for a, b, c in divulgacoes.COPOM if date.fromisoformat(b) >= TODAY), None)
        out['copom'] = nxt
    except Exception:
        pass
    return out


def collect(out_dir):
    radar = load(os.path.join(DATA, 'radar.json'), {})
    data = {'gerado': iso(NOW)}
    for name, fn in (('negocio', negocio), ('lista', lista)):
        try:
            data[name] = fn()
        except (Exception, SystemExit) as e:  # asaas.py stops with SystemExit when the key is refused
            data[name] = {'ligado': True, 'erro': quiet(e)}
            print(f'painel: {name} indisponível ({quiet(e)})')
    data['robos'] = robos(radar)
    try:
        data['actions'] = gh_runs()
    except Exception as e:
        data['actions'] = {'erro': quiet(e)}
    data['site'] = site(out_dir)
    data['mercado'] = mercado(radar)
    return data


# ---------------------------------------------------------------- encryption
def encrypt(obj, password):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    salt, iv = os.urandom(16), os.urandom(12)
    key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, ITER, 32)
    ct = AESGCM(key).encrypt(iv, json.dumps(obj, ensure_ascii=False).encode('utf-8'), None)
    b = lambda x: base64.b64encode(x).decode()
    return {'v': 1, 'kdf': 'PBKDF2-SHA256', 'iter': ITER, 'salt': b(salt), 'iv': b(iv), 'ct': b(ct)}


# ---------------------------------------------------------------- the page
def page(script):
    js_hash = base64.b64encode(hashlib.sha256(script.encode('utf-8')).digest()).decode()
    css = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'painel.css'), encoding='utf-8').read()
    csp = (f"default-src 'none'; script-src 'sha256-{js_hash}'; style-src 'unsafe-inline'; font-src 'self'; img-src 'self' data:; "
           "connect-src 'self'; base-uri 'none'; form-action 'none'; object-src 'none'")
    return f'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{csp}">
<meta name="robots" content="noindex, nofollow, noarchive">
<meta name="referrer" content="no-referrer">
<meta name="theme-color" content="#1534C9">
<title>Painel | NowHawk</title>
<style>{css}</style>
</head>
<body>
<header class="top"><div class="w"><span class="brand">NowHawk <em>Painel</em></span><button type="button" class="out" id="sair" hidden>Sair</button></div></header>
<main class="w" id="app">
<form class="lock" id="lock" autocomplete="on">
<h1>Painel do NowHawk</h1>
<p>Vendas, assinantes, envios e a saúde dos robôs. Os números ficam criptografados e só abrem com a sua senha.</p>
<input type="text" name="username" value="painel" autocomplete="username" hidden>
<label for="pw">Senha</label>
<input id="pw" name="password" type="password" autocomplete="current-password" required>
<button type="submit" id="go">Abrir o painel</button>
<p class="msg" id="msg" role="status" aria-live="polite"></p>
</form>
</main>
<script>{script}</script>
</body>
</html>
'''


def main(out_dir):
    folder = os.path.join(out_dir, 'painel')
    os.makedirs(folder, exist_ok=True)
    script = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'painel.js'), encoding='utf-8').read()
    open(os.path.join(folder, 'index.html'), 'w', encoding='utf-8').write(page(script))
    password = os.environ.get('DASH_PASSWORD', '')
    target = os.path.join(folder, 'dados.json')
    if len(password) < 12:
        if os.path.exists(target):
            os.remove(target)
        print('painel: sem senha (crie o segredo DASH_PASSWORD com 12 caracteres ou mais); só a página de entrada foi publicada')
        return 0
    data = collect(out_dir)
    with open(target, 'w', encoding='utf-8') as f:
        json.dump(encrypt(data, password), f)
    print('painel: pronto')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '_site'))
    except Exception as e:  # never stop the deploy, never print data
        print(f'painel: erro ({quiet(e)})')
        sys.exit(0)
