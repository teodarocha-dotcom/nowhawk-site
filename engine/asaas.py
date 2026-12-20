"""NowHawk subscriptions, paid through Asaas, delivered by the Morning Brief.

  python3 engine/asaas.py setup    create the payment links (each sector x monthly / annual) once and save
                                   their public addresses in data/assinar.json; safe to run again
  python3 engine/asaas.py sync     find who paid, add them to the Morning Brief with a welcome email,
                                   take out who stopped paying, and end each free week (Semana grátis)
                                   after 7 days; runs with every radar update
  python3 engine/asaas.py status   print counts only

Needs the ASAAS_API_KEY secret (and RESEND_API_KEY for sync). The repository and its workflow logs are public,
so no e-mail address, name, subscriber count or sale is ever printed or written here. Asaas shows the sales.
Every sector is written each morning (data/brief-config.json "active" lists them all), so a reader can switch
sector on the preference page at any time.

The free week: the sign-up at nowhawk-api.netlify.app (api/) puts a confirmed address in "Morning Brief" and in
"Semana grátis". Seven days after that, sync takes it out of both lists and sends one e-mail with the links to
subscribe, unless the person paid: then it only leaves "Semana grátis" and gets the usual welcome.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brief  # noqa: E402

ROOT = brief.ROOT
LINKS = os.path.join(ROOT, 'data', 'assinar.json')
API = os.environ.get('ASAAS_API_URL', 'https://api.asaas.com/v3').rstrip('/')
SITE = 'https://nowhawk.com'
SUCCESS_URL = SITE + '/bem-vindo/'
BRT = timezone(timedelta(hours=-3))

# what each plan buys: the days one payment covers, plus a few days to pay a renewal late
PLANS = {
    'mensal': {'value': 19.90, 'cycle': 'MONTHLY', 'name': 'plano mensal', 'days': 31},
    'anual': {'value': 199.00, 'cycle': 'YEARLY', 'name': 'plano anual', 'days': 366},
}
GRACE_DAYS = 7
FRESH_DAYS = 3          # a sector bought this recently is switched on even for an existing reader
LAPSE_LOOKBACK = 30     # readers whose paid period ended up to this many days ago are taken out of the list
TRIAL_DAYS = 7          # the free week, counted from the confirmation (the contact's creation in Resend)
PAID = {'RECEIVED', 'CONFIRMED', 'RECEIVED_IN_CASH'}
NAMES = {s[0]: (s[1], s[2]) for s in brief.SECTORS}
EMAIL_RE = re.compile(r'[^@\s"<>]+@[^@\s"<>]+\.[^@\s"<>]+')


def scrub(text):
    return EMAIL_RE.sub('[e-mail]', str(text))


# ---------------------------------------------------------------- Asaas API
def asaas(method, path, payload=None, params=None, tries=4):
    key = os.environ.get('ASAAS_API_KEY', '').strip()
    if not key:
        raise SystemExit('Falta o segredo ASAAS_API_KEY no GitHub.')
    url = API + path + ('?' + urllib.parse.urlencode(params) if params else '')
    data = json.dumps(payload).encode() if payload is not None else None
    last = None
    for attempt in range(tries):
        req = urllib.request.Request(url, data=data, method=method, headers={
            'access_token': key, 'Content-Type': 'application/json', 'Accept': 'application/json',
            'User-Agent': 'NowHawk/1.0 (+https://nowhawk.com)'})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
            return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            body = e.read()[:400].decode('utf-8', 'replace')
            last = f'HTTP {e.code}: {scrub(body)}'
            if e.code == 401:
                raise SystemExit('O Asaas recusou a chave (401). Confira o segredo ASAAS_API_KEY: '
                                 'ela começa com $aact_prod_ e precisa ser copiada inteira.')
            if e.code not in (429, 500, 502, 503, 504):
                break
        except (urllib.error.URLError, TimeoutError) as e:
            last = str(e)
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f'Asaas {method} {path}: {last}')


def pages(path, params=None, cap=60):
    out, offset = [], 0
    for _ in range(cap):
        q = dict(params or {}, offset=offset, limit=100)
        got = asaas('GET', path, params=q)
        data = got.get('data') or []
        out += data
        if not got.get('hasMore') or not data:
            break
        offset += len(data)
    return out


def day(v):
    try:
        return date.fromisoformat(str(v)[:10])
    except (TypeError, ValueError):
        return None


def today():
    return datetime.now(BRT).date()


# ---------------------------------------------------------------- links
def ref(slug, plan):
    return f'nowhawk:{slug}:{plan}'


def link_body(slug, plan, callback=True):
    long, _ = NAMES[slug]
    p = PLANS[plan]
    body = {
        'name': f'NowHawk Morning Brief, {long}, {p["name"]}',
        'description': (f'E-mail em dias úteis, antes das 7h, com os sinais do dia para {long}, cada um com a fonte. '
                        'Informação e análise, não recomendação de investimento. Cancele quando quiser. '
                        'Você tem 7 dias para desistir e receber o valor de volta.'),
        'billingType': 'UNDEFINED', 'chargeType': 'RECURRENT', 'subscriptionCycle': p['cycle'],
        'value': p['value'], 'dueDateLimitDays': 3, 'notificationEnabled': True,
        'externalReference': ref(slug, plan),
    }
    if callback:
        body['callback'] = {'successUrl': SUCCESS_URL, 'autoRedirect': True}
    return body


def setup():
    saved = brief.load(LINKS, {})
    links = saved.get('links') or {}
    existing = {}
    for x in pages('/paymentLinks'):
        if x.get('deleted') or x.get('active') is False:
            continue
        existing.setdefault(x.get('externalReference') or '', x)
    made = reused = 0
    callback_ok = True
    for slug in NAMES:
        for plan in PLANS:
            have = existing.get(ref(slug, plan))
            if not have:
                try:
                    have = asaas('POST', '/paymentLinks', link_body(slug, plan))
                except RuntimeError as e:
                    if not re.search(r'callback|successUrl|dom[ií]nio|site', str(e), re.I):
                        raise
                    callback_ok = False
                    have = asaas('POST', '/paymentLinks', link_body(slug, plan, callback=False))
                made += 1
            else:
                reused += 1
            links.setdefault(slug, {})[plan] = {'id': have['id'], 'url': have.get('url'), 'valor': PLANS[plan]['value']}
    # links made before the site was registered in Asaas get the return to nowhawk.com/bem-vindo/ now
    if not saved.get('callback') or not callback_ok:
        callback_ok = True
        for slug in links:
            for plan, v in links[slug].items():
                try:
                    asaas('PUT', f'/paymentLinks/{v["id"]}', {'callback': {'successUrl': SUCCESS_URL, 'autoRedirect': True}})
                except RuntimeError:
                    callback_ok = False
    missing = [f'{s}/{p}' for s in links for p, v in links[s].items() if not v.get('url')]
    brief.save(LINKS, {'updated': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),
                       'callback': callback_ok, 'links': links})
    print(f'{made} links criados, {reused} já existiam. Volta para o site depois de pagar: '
          f'{"ligada" if callback_ok else "DESLIGADA"}.')
    if not callback_ok:
        print('Para ligar a volta ao site: no Asaas, abra Minha conta, aba Informações, coloque o site '
              'https://nowhawk.com e salve. Depois rode este modo de novo.')
    if missing:
        raise SystemExit('Links sem endereço: ' + ', '.join(missing))
    return 0


# ---------------------------------------------------------------- who paid
def subscriptions(links, now):
    """Return {customer_id: {slug: {'until': date, 'first': date}}} for every customer who ever paid
    through a NowHawk link (in the last 400 days), and the number of payments we could not place."""
    by_link = {v['id']: (slug, plan) for slug, plans in links.items() for plan, v in plans.items()}
    pays = [p for p in pages('/payments', {'dateCreated[ge]': (now - timedelta(days=400)).isoformat()}) if not p.get('deleted')]
    sub_link = {}
    for p in pays:
        if p.get('subscription') and p.get('paymentLink') in by_link:
            sub_link[p['subscription']] = p['paymentLink']
    # renewals made from a subscription whose first payment is older than our window
    unknown = {p['subscription'] for p in pays if p.get('subscription') and p['subscription'] not in sub_link
               and not p.get('paymentLink') and p.get('status') in PAID}
    for sid in list(unknown)[:30]:
        try:
            for q in pages('/payments', {'subscription': sid}, cap=5):
                if q.get('paymentLink') in by_link:
                    sub_link[sid] = q['paymentLink']
                    break
        except RuntimeError:
            pass
    out, skipped = {}, 0
    for p in pays:
        link = p.get('paymentLink') if p.get('paymentLink') in by_link else sub_link.get(p.get('subscription'))
        if link not in by_link:
            if p.get('subscription') in unknown or p.get('paymentLink'):
                skipped += 1
            continue
        if p.get('status') not in PAID or not p.get('customer'):
            continue
        slug, plan = by_link[link]
        paid = day(p.get('confirmedDate')) or day(p.get('paymentDate')) or day(p.get('clientPaymentDate')) or day(p.get('dateCreated'))
        due = day(p.get('dueDate')) or paid
        if not paid:
            continue
        start = max(paid, due)
        until = start + timedelta(days=PLANS[plan]['days'] + GRACE_DAYS)
        rec = out.setdefault(p['customer'], {}).setdefault(slug, {'until': until, 'first': paid, 'plan': plan})
        rec['until'] = max(rec['until'], until)
        rec['first'] = min(rec['first'], paid)
    return out, skipped


# ---------------------------------------------------------------- Resend
def segment_members(cfg):
    """E-mails (lower case) of everyone in the Morning Brief list, and whether each unsubscribed."""
    out, after = {}, None
    for _ in range(200):
        q = {'segment_id': cfg['segment_id'], 'limit': 100}
        if after:
            q['after'] = after
        got = brief.resend('GET', '/contacts?' + urllib.parse.urlencode(q))
        data = got.get('data') or []
        for c in data:
            if c.get('email'):
                out[c['email'].lower()] = bool(c.get('unsubscribed'))
        if not got.get('has_more') or not data:
            break
        after = data[-1].get('id')
    return out


def segment_contacts(seg_id):
    """{email (lower case): contact} for everyone in a Resend segment; each contact has created_at and unsubscribed."""
    out, after = {}, None
    for _ in range(200):
        q = {'segment_id': seg_id, 'limit': 100}
        if after:
            q['after'] = after
        got = brief.resend('GET', '/contacts?' + urllib.parse.urlencode(q))
        data = got.get('data') or []
        for c in data:
            if c.get('email'):
                out[c['email'].lower()] = c
        if not got.get('has_more') or not data:
            break
        after = data[-1].get('id')
    return out


def created_at(c):
    """Resend's creation time (UTC), as '2026-12-20 03:22:41.123+00' or ISO; None when it cannot be read."""
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})', str(c.get('created_at') or ''))
    if not m:
        return None
    return datetime(*map(int, m.groups()), tzinfo=timezone.utc)


def leave_segment(seg_id, email):
    """Take a contact out of a segment; not being in it counts as done."""
    try:
        brief.resend('DELETE', f'/contacts/{urllib.parse.quote(email)}/segments/{seg_id}')
    except RuntimeError as e:
        if 'HTTP 404' not in str(e):
            raise


def contact_topics(cfg, email):
    try:
        got = brief.resend('GET', f'/contacts/{urllib.parse.quote(email)}/topics')
    except RuntimeError:
        return None
    ids = {v: k for k, v in cfg['topics'].items() if v}
    return {ids[t['id']] for t in (got.get('data') or []) if t.get('id') in ids and t.get('subscription') == 'opt_in'}


def add_reader(cfg, email, slugs, known):
    topics = [{'id': cfg['topics'][s], 'subscription': 'opt_in'} for s in slugs if cfg['topics'].get(s)]
    e = urllib.parse.quote(email)
    if not known:
        try:
            brief.resend('POST', '/contacts', {'email': email, 'unsubscribed': False,
                                               'segments': [{'id': cfg['segment_id']}], 'topics': topics})
            return
        except RuntimeError:
            pass  # the contact exists outside the list: add it below
    brief.resend('POST', f'/contacts/{e}/segments/{cfg["segment_id"]}', {})
    brief.resend('PATCH', f'/contacts/{e}', {'unsubscribed': False})
    brief.resend('PATCH', f'/contacts/{e}/topics', topics)


def remove_reader(cfg, email):
    brief.resend('DELETE', f'/contacts/{urllib.parse.quote(email)}/segments/{cfg["segment_id"]}')


def email_html(title, paras, cta=None):
    font = "'Instrument Sans',Helvetica,Arial,sans-serif"
    serif = "'Instrument Serif',Georgia,'Times New Roman',serif"
    body = ''.join(f'<p style="margin:0 0 16px;font:400 17px/1.6 {font};color:#0A0F24">{p}</p>' for p in paras)
    if cta:
        body += (f'<p style="margin:28px 0 0"><a href="{cta[1]}" style="display:inline-block;background:#1534C9;color:#ffffff;'
                 f'text-decoration:none;font:600 16px {font};padding:14px 24px;border-radius:999px">{cta[0]}</a></p>')
    return f'''<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title></head><body style="margin:0;background:#EFEDE7">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#EFEDE7"><tr><td align="center" style="padding:24px 12px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px">
<tr><td style="background:#1534C9;border-radius:20px 20px 0 0;padding:28px 32px">
<img src="{SITE}/assets/email/nowhawk-white.png" width="144" height="28" alt="NowHawk" style="display:block;border:0">
<h1 style="margin:28px 0 0;font:400 40px/1.05 {serif};color:#ffffff">{title}</h1></td></tr>
<tr><td style="background:#ffffff;padding:32px">{body}</td></tr>
<tr><td style="background:#0A0F24;border-radius:0 0 20px 20px;padding:24px 32px;font:400 13px/1.6 {font};color:#AEB4CC">
Saiba antes da reunião. NowHawk, um produto NeuroplianceLAB.<br>Informação e análise, não recomendação de investimento.<br>
<a href="{SITE}/termos/" style="color:#AEB4CC">Termos</a> &nbsp; <a href="{SITE}/privacidade/" style="color:#AEB4CC">Privacidade</a></td></tr>
</table></td></tr></table></body></html>'''


def welcome(cfg, email, slugs, plan, added=False):
    names = ' e '.join(NAMES[s][0] for s in slugs)
    if added:
        title = 'Setor adicionado.'
        paras = [f'Recebemos o seu pagamento. A partir do próximo dia útil, o seu Morning Brief também traz <b>{names}</b>.']
    else:
        title = 'Bem-vindo ao Morning Brief.'
        paras = [f'Recebemos o seu pagamento. O seu primeiro Morning Brief de <b>{names}</b> chega no próximo dia útil, antes das 7h (horário de Brasília).',
                 'Ele vem deste endereço: <b>brief@nowhawk.com</b>. Para não cair no spam, salve esse endereço nos seus contatos.']
    paras += ['Para trocar de setor, use o link no fim de qualquer brief. Para cancelar ou tirar uma dúvida, é só responder este e-mail.',
              'Você tem 7 dias, a contar do pagamento, para desistir e receber todo o valor de volta.']
    payload = {'from': cfg['from'], 'to': [email], 'subject': title.rstrip('.') + ' | NowHawk',
               'html': email_html(title, paras, ('Ver o radar ao vivo', SITE + '/')),
               'text': title + '\n\n' + '\n\n'.join(re.sub('<[^>]+>', '', p) for p in paras) + f'\n\nRadar ao vivo: {SITE}/'}
    if cfg.get('reply_to'):
        payload['reply_to'] = cfg['reply_to']
    brief.resend('POST', '/emails', payload)


def trial_end(cfg, email, slug, links):
    name = NAMES[slug][0] if slug in NAMES else None
    plans = links.get(slug) or {}
    year, month = (plans.get('anual') or {}).get('url'), (plans.get('mensal') or {}).get('url')
    title = 'Sua semana grátis acabou.'
    paras = [(f'Esperamos que o Morning Brief de <b>{name}</b> tenha chegado antes das suas reuniões nesta semana.' if name
              else 'Esperamos que o Morning Brief tenha chegado antes das suas reuniões nesta semana.'),
             'Para continuar recebendo todo dia útil antes das 7h, assine por <b>R$&nbsp;199 por ano</b> (dois meses grátis) '
             + (f'ou por <a href="{month}" style="color:#1534C9">R$&nbsp;19,90 por mês</a>. ' if month else 'ou por R$&nbsp;19,90 por mês. ')
             + 'O pagamento é no Asaas, com Pix, boleto ou cartão, e você tem 7 dias para desistir e receber o valor de volta.',
             'Se não quiser continuar, não precisa fazer nada. Este é o último e-mail sobre a semana grátis.']
    cta = ('Assinar por R$ 199 por ano', year) if year else ('Assinar o Morning Brief', SITE + '/#start')
    payload = {'from': cfg['from'], 'to': [email], 'subject': 'Sua semana grátis acabou | NowHawk',
               'html': email_html(title, paras, cta),
               'text': title + '\n\n' + '\n\n'.join(re.sub('<[^>]+>', '', p).replace('&nbsp;', ' ') for p in paras)
               + f'\n\n{cta[0]}: {cta[1]}' + (f'\nPlano mensal: {month}' if month else '')}
    if cfg.get('reply_to'):
        payload['reply_to'] = cfg['reply_to']
    brief.resend('POST', '/emails', payload)


def end_trials(cfg, links, trial, paying, stats):
    """Seven days after the confirmation, a free week ends: out of both lists, then one e-mail (never twice)."""
    now = datetime.now(timezone.utc)
    done = 0
    for email, c in trial.items():
        if email in paying:
            continue
        start = created_at(c)
        if not start or now < start + timedelta(days=TRIAL_DAYS):
            continue
        if done >= 50:  # a safety limit for one run
            break
        on = contact_topics(cfg, c['email']) or set()
        try:
            leave_segment(cfg['segment_id'], c['email'])
            leave_segment(cfg['trial_segment_id'], c['email'])
        except RuntimeError as e:
            stats['erros'] += 1
            print('não deu certo encerrar uma semana grátis:', scrub(e)[:160])
            continue
        done += 1
        stats['testes encerrados'] = stats.get('testes encerrados', 0) + 1
        if c.get('unsubscribed'):
            continue
        slug = next((s for s, *_ in brief.SECTORS if s in on), None)
        try:
            trial_end(cfg, c['email'], slug, links)
        except RuntimeError as e:
            print('aviso de fim da semana grátis não enviado:', scrub(e)[:160])


def sync():
    cfg = brief.config()
    saved = brief.load(LINKS, {})
    links = saved.get('links') or {}
    if not links:
        print('Ainda não há links de assinatura. Rode o modo setup.')
        return 0
    if not cfg.get('segment_id'):
        raise SystemExit('A lista do Morning Brief não está configurada (brief_setup.py setup).')
    now = today()
    trial = segment_contacts(cfg['trial_segment_id']) if cfg.get('trial_segment_id') else {}
    subs, skipped = subscriptions(links, now)
    active = {c: {s for s, r in v.items() if r['until'] >= now} for c, v in subs.items()}
    lapsed = [c for c, v in subs.items() if not active[c] and max(r['until'] for r in v.values()) >= now - timedelta(days=LAPSE_LOOKBACK)]
    work = [c for c in subs if active[c]] + lapsed
    if not work:
        stats = {'erros': 0}
        if trial:
            end_trials(cfg, links, trial, set(), stats)
        print('Assinaturas conferidas.' + (' Houve erro; a próxima atualização tenta de novo.' if stats['erros'] else ''))
        return 1 if stats['erros'] else 0
    members = segment_members(cfg)
    stats = {'novos': 0, 'setor': 0, 'saíram': 0, 'sem e-mail': 0, 'erros': 0}  # kept out of the public log
    sent = 0
    paying = set()
    for cid in work:
        try:
            cust = asaas('GET', f'/customers/{cid}')
        except RuntimeError:
            stats['erros'] += 1
            continue
        email = (cust.get('email') or '').strip()
        if not EMAIL_RE.fullmatch(email):
            stats['sem e-mail'] += 1
            continue
        known = email.lower() in members
        slugs = sorted(active[cid])
        if slugs:
            paying.add(email.lower())
        try:
            if slugs and email.lower() in trial:
                # paid during (or right after) the free week: stays on the list, leaves "Semana grátis", gets the welcome
                on = contact_topics(cfg, email) or set()
                add_reader(cfg, email, sorted(on | set(slugs)), known=known)
                leave_segment(cfg['trial_segment_id'], email)
                trial.pop(email.lower(), None)
                stats['assinaram depois do teste'] = stats.get('assinaram depois do teste', 0) + 1
                try:
                    welcome(cfg, email, slugs, subs[cid][slugs[0]]['plan'])
                except RuntimeError as e:
                    print('boas-vindas não enviadas:', scrub(e)[:160])
                continue
            if not slugs:
                if known:
                    remove_reader(cfg, email)
                    stats['saíram'] += 1
                continue
            if not known:
                if sent >= 50:  # a safety limit for one run; the rest are handled in the next update
                    continue
                add_reader(cfg, email, slugs, known=False)
                plan = subs[cid][slugs[0]]['plan']
                try:
                    welcome(cfg, email, slugs, plan)
                except RuntimeError as e:
                    print('boas-vindas não enviadas:', scrub(e)[:160])
                sent += 1
                stats['novos'] += 1
                continue
            fresh = [s for s in slugs if subs[cid][s]['first'] >= now - timedelta(days=FRESH_DAYS)]
            if fresh:
                on = contact_topics(cfg, email)
                # act only on a clear answer that already lists a sector, so a changed reply can never repeat this email
                new = [s for s in fresh if on and s not in on]
                if new:
                    add_reader(cfg, email, sorted(on | set(new)), known=True)
                    try:
                        welcome(cfg, email, new, subs[cid][new[0]]['plan'], added=True)
                    except RuntimeError as e:
                        print('aviso de setor não enviado:', scrub(e)[:160])
                    stats['setor'] += 1
        except RuntimeError as e:
            stats['erros'] += 1
            print('não deu certo para um assinante:', scrub(e)[:160])
    # a free week ends only when every paying customer was checked, so nobody who paid loses the brief
    if trial and not stats['erros']:
        end_trials(cfg, links, trial, paying, stats)
    if os.environ.get('ASAAS_VERBOSE') == '1':  # local tests only, never in the public workflow log
        print(stats, 'sem setor:', skipped)
    print('Assinaturas conferidas.' + (' Houve erro com algum assinante; a próxima atualização tenta de novo.' if stats['erros'] else ''))
    return 1 if stats['erros'] else 0


def status():
    saved = brief.load(LINKS, {})
    links = saved.get('links') or {}
    print(f'links de assinatura: {sum(len(v) for v in links.values())} de {len(NAMES) * len(PLANS)}; '
          f'volta ao site depois de pagar: {"ligada" if saved.get("callback") else "desligada"}')
    if links and os.environ.get('ASAAS_API_KEY'):
        asaas('GET', '/payments', params={'limit': 1})
        print('a chave do Asaas funciona (vendas e assinantes aparecem no próprio Asaas)')
    return 0


def main(argv):
    mode = argv[1] if len(argv) > 1 else 'status'
    fn = {'setup': setup, 'sync': sync, 'status': status}.get(mode)
    if not fn:
        print(__doc__)
        return 2
    return fn() or 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
