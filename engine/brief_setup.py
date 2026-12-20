"""One-time and occasional Resend setup for the Morning Brief.

  python3 engine/brief_setup.py setup     add nowhawk.com, the "Morning Brief" and "Semana grátis" segments and one topic per sector;
                                          prints the DNS records to add at the domain registrar
  python3 engine/brief_setup.py verify    ask Resend to check the DNS records and save the result
  python3 engine/brief_setup.py contacts  add or update the readers listed in the BRIEF_CONTACTS secret,
                                          one per line: email;setor[,setor]  (setor = varejo, financas, ...)
  python3 engine/brief_setup.py status    print what is configured

IDs go to data/brief-config.json (they are not secret). E-mail addresses are never printed.
"""
import hashlib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brief  # noqa: E402

TOPIC_NOTE = 'Morning Brief do NowHawk: os sinais do dia para {}, em dias úteis às 7h.'


def listing(path):
    out = brief.resend('GET', path)
    return out.get('data', out if isinstance(out, list) else [])


def masked(email):
    return 'leitor-' + hashlib.sha256(email.lower().encode()).hexdigest()[:8]


def print_records(dom):
    print('\nRegistros de DNS para a GoDaddy (domínio nowhawk.com):')
    for r in dom.get('records') or []:
        name = r.get('name', '')
        prio = f' prioridade {r["priority"]}' if r.get('priority') is not None else ''
        print(f'  [{r.get("status", "?")}] {r.get("record", "")} {r.get("type")} nome="{name}"{prio} valor="{r.get("value")}"')
    print(f'Situação do domínio: {dom.get("status")}\n')


def setup(cfg):
    d = cfg['domain']
    found = next((x for x in listing('/domains') if x.get('name') == d['name']), None)
    if not found:
        found = brief.resend('POST', '/domains', {'name': d['name'], 'region': d.get('region', 'sa-east-1')})
        print(f'domínio {d["name"]} adicionado na Resend')
    d['id'] = found['id']
    dom = brief.resend('GET', f'/domains/{d["id"]}')
    d['verified'] = dom.get('status') == 'verified'
    print_records(dom)

    seg = next((x for x in listing('/segments') if x.get('name') == 'Morning Brief'), None)
    if not seg:
        seg = brief.resend('POST', '/segments', {'name': 'Morning Brief'})
        print('lista "Morning Brief" criada')
    cfg['segment_id'] = seg['id']
    # people on the free week: also in "Morning Brief", so they get the e-mail; this list only marks when the week ends
    trial = next((x for x in listing('/segments') if x.get('name') == 'Semana grátis'), None)
    if not trial:
        trial = brief.resend('POST', '/segments', {'name': 'Semana grátis'})
        print('lista "Semana grátis" criada')
    cfg['trial_segment_id'] = trial['id']

    existing = {x.get('name'): x.get('id') for x in listing('/topics')}
    for slug, name, *_ in brief.SECTORS:
        if existing.get(name):
            cfg['topics'][slug] = existing[name]
            continue
        body = {'name': name, 'description': TOPIC_NOTE.format(name.lower()), 'default_subscription': 'opt_out',
                'visibility': 'public'}
        try:
            out = brief.resend('POST', '/topics', body)
        except RuntimeError as e:
            if '422' not in str(e) and '400' not in str(e):
                raise
            body.pop('visibility')
            out = brief.resend('POST', '/topics', body)
        cfg['topics'][slug] = out['id']
        print(f'setor "{name}" criado')
    brief.save(brief.CONFIG, cfg)
    print('configuração salva em data/brief-config.json')


def verify(cfg):
    d = cfg['domain']
    if not d.get('id'):
        raise SystemExit('Rode o modo setup antes.')
    try:
        brief.resend('POST', f'/domains/{d["id"]}/verify', {})
    except RuntimeError as e:
        print(f'pedido de verificação: {e}')
    dom = brief.resend('GET', f'/domains/{d["id"]}')
    d['verified'] = dom.get('status') == 'verified'
    print_records(dom)
    brief.save(brief.CONFIG, cfg)


def contacts(cfg):
    raw = os.environ.get('BRIEF_CONTACTS', '')
    if not raw.strip():
        raise SystemExit('O segredo BRIEF_CONTACTS está vazio.')
    if not cfg.get('segment_id'):
        raise SystemExit('Rode o modo setup antes.')
    ok = bad = 0
    active = set(cfg.get('active') or [])
    for line in raw.splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        email, _, sectors = line.partition(';')
        email = email.strip()
        slugs = [s.strip() for s in re.split(r'[,\s]+', sectors) if s.strip() in cfg['topics']] or ['financas']
        if not re.fullmatch(r'[^@\s;,]+@[^@\s;,]+\.[^@\s;,]+', email):
            print('linha ignorada: e-mail inválido')
            bad += 1
            continue
        topics = [{'id': cfg['topics'][s], 'subscription': 'opt_in'} for s in slugs if cfg['topics'].get(s)]
        tag = masked(email)
        try:
            brief.resend('POST', '/contacts', {'email': email, 'unsubscribed': False,
                                               'segments': [{'id': cfg['segment_id']}], 'topics': topics})
            print(f'{tag}: adicionado ({", ".join(slugs)})')
            ok += 1
            active |= set(slugs)
            continue
        except RuntimeError as e:
            first = str(e).replace(email, tag)
        try:  # already there: make sure the segment and the sectors are right
            brief.resend('POST', f'/contacts/{email}/segments/{cfg["segment_id"]}', {})
        except RuntimeError as e:
            print(f'{tag}: segmento: {str(e).replace(email, tag)[:160]}')
        try:
            brief.resend('PATCH', f'/contacts/{email}/topics', topics)
            print(f'{tag}: atualizado ({", ".join(slugs)})')
            ok += 1
            active |= set(slugs)
        except RuntimeError as e:
            print(f'{tag}: não deu certo: {first[:160]} / {str(e).replace(email, tag)[:160]}')
            bad += 1
    cfg['active'] = sorted(active)  # only these sectors are written and sent each morning
    brief.save(brief.CONFIG, cfg)
    print(f'{ok} leitores prontos, {bad} com problema; setores com leitores: {", ".join(cfg["active"])}')
    return 0 if not bad else 1


def status(cfg):
    d = cfg['domain']
    print(f'envio ligado: {cfg.get("enabled")}; remetente: {cfg.get("from")}; horário: {cfg.get("send_at")}')
    print(f'domínio: {d.get("name")} verificado: {d.get("verified")}; lista: {bool(cfg.get("segment_id"))}; '
          f'setores com id: {sum(1 for v in cfg["topics"].values() if v)} de {len(brief.SECTORS)}')
    if d.get('id') and os.environ.get('RESEND_API_KEY'):
        print_records(brief.resend('GET', f'/domains/{d["id"]}'))


def main(argv):
    mode = argv[1] if len(argv) > 1 else 'status'
    cfg = brief.config()
    fn = {'setup': setup, 'verify': verify, 'contacts': contacts, 'status': status}.get(mode)
    if not fn:
        print(__doc__)
        return 2
    return fn(cfg) or 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
