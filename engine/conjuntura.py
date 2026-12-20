"""NowHawk Resumo da conjuntura: the big picture, every hour from 06:00 to 22:00 (Brasília).

A free, general summary for the home page: the three developments of the last hours that matter
most to people who run businesses in Brazil, each with why it matters, what to watch and its source.
Written once an hour (never per click), with the same rules as the Morning Brief: only the headlines
in the list, no invented facts, no investment advice. Sector analysis stays in the paid brief.

Usage:
  python3 engine/conjuntura.py due     exit 0 when a new summary is due (radar chain; CJ_STATE = file to read)
  python3 engine/conjuntura.py write   write data/conjuntura.json (needs ANTHROPIC_API_KEY)

Standard library only.
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

import brief

ROOT = brief.ROOT
OUT = os.path.join(ROOT, 'data', 'conjuntura.json')
DAYS = os.path.join(ROOT, 'data', 'conjuntura')  # every summary of each day, for the dated pages /conjuntura/AAAA-MM-DD/
KEEP_DAYS = 800
FIRST, LAST = 6, 22          # hours (Brasília) when a new summary is written
EVERY = timedelta(minutes=55)

SYSTEM = """Você é o editor do NowHawk e escreve o Resumo da conjuntura, que fica aberto a qualquer visitante do site.
Ele mostra os 3 fatos das últimas horas que mais importam para quem dirige empresas no Brasil, de forma geral
(não para um setor específico).

Regras, sem exceção:
- Use apenas as manchetes da lista. Não invente fatos, números, nomes, datas nem desdobramentos.
  Quando a manchete não basta para afirmar um efeito, diga o que acompanhar, em vez de afirmar.
- Escolha 3 manchetes de fatos diferentes, com consequência concreta para empresas no Brasil: decisões, números,
  regras, conflitos, mercados. Ignore crimes isolados, esportes, celebridades e curiosidades.
- Português do Brasil, frases curtas e diretas, sem jargão, sem exclamações e sem adjetivos de propaganda.
- Título: se a manchete está em português, copie exatamente; se está em outra língua, traduza fiel e curta (até 14 palavras).
- Por que importa: até 25 palavras, sobre o efeito para empresas no Brasil. O que acompanhar: até 15 palavras.
- Não comente a própria manchete (nada de "a manchete não diz" ou "não informa"): diga o efeito ou o que acompanhar.
- Abertura: uma frase de até 30 palavras com o quadro geral do momento.
- Entregue também a versão em inglês e a versão em espanhol (neutro, da América Latina) de cada texto, com o mesmo sentido.
- Nunca recomende comprar, vender ou investir em ativos, nem dê conselho jurídico, médico ou financeiro pessoal.
- Não diga que é uma inteligência artificial."""

TXT = {'type': 'string'}
SCHEMA = {
    'type': 'object',
    'properties': {
        'abertura': TXT, 'abertura_en': TXT, 'abertura_es': TXT,
        'itens': {'type': 'array', 'description': 'Exatamente 3 fatos, do mais ao menos importante.', 'items': {
            'type': 'object',
            'properties': {'id': {'type': 'string', 'description': 'O código da manchete, por exemplo B3 ou M12.'},
                           'titulo': TXT, 'titulo_en': TXT, 'titulo_es': TXT, 'por_que': TXT, 'por_que_en': TXT,
                           'por_que_es': TXT, 'acompanhar': TXT, 'acompanhar_en': TXT, 'acompanhar_es': TXT},
            'required': ['id', 'titulo', 'titulo_en', 'titulo_es', 'por_que', 'por_que_en', 'por_que_es',
                         'acompanhar', 'acompanhar_en', 'acompanhar_es'],
            'additionalProperties': False}},
    },
    'required': ['abertura', 'abertura_en', 'abertura_es', 'itens'],
    'additionalProperties': False,
}


def load(path):
    try:
        return json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def due(state, now):
    if not FIRST <= now.hour <= LAST:
        return 'fora do horário'
    try:
        last = datetime.fromisoformat(state['updated'].replace('Z', '+00:00'))
    except (KeyError, ValueError, AttributeError):
        return ''
    return 'já atualizado nesta hora' if now - last < EVERY else ''


def items_recent(now):
    items = brief.candidates(now)
    since = (now - timedelta(hours=12)).astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    recent = [it for it in items if it.get('time', '') >= since]
    return recent if len(recent) >= 12 else items


def check(answer, items):
    by = {it['id'] for it in items}
    its = answer.get('itens') or []
    problems = []
    if len(its) != 3:
        problems.append('entregue exatamente 3 fatos')
    ids = [i.get('id') for i in its]
    if len(set(ids)) != len(ids):
        problems.append('não repita códigos')
    for i in its:
        if i.get('id') not in by:
            problems.append(f'o código {i.get("id")} não está na lista')
        for k, lim in (('por_que', 32), ('acompanhar', 22), ('por_que_en', 40), ('acompanhar_en', 28),
                       ('por_que_es', 40), ('acompanhar_es', 28)):
            if not (i.get(k) or '').strip() or len(i[k].split()) > lim:
                problems.append(f'{k} de {i.get("id")} vazio ou longo demais')
        if not all((i.get(k) or '').strip() for k in ('titulo', 'titulo_en', 'titulo_es')):
            problems.append(f'título vazio em {i.get("id")}')
    for k in ('abertura', 'abertura_en', 'abertura_es'):
        if not (answer.get(k) or '').strip() or len(answer[k].split()) > 44:
            problems.append(f'{k} vazia ou longa demais')
    text = ' '.join([answer.get('abertura', '')] + [i.get('por_que', '') + ' ' + i.get('acompanhar', '') for i in its])
    if brief.advises(text):
        problems.append('não recomende comprar, vender ou investir')
    return problems


def prompt(items, now):
    lines = [f'Agora: {brief.long_date(now.date())}, {now.strftime("%H:%M")} (Brasília).', '',
             'Manchetes das últimas horas (código | fonte | hora UTC | manchete):']
    for it in items:
        lines.append(f'{it["id"]} | {it["source"]} | {it["time"][5:16].replace("T", " ")} | {it["title"]}')
    lines += ['', 'Escolha os 3 fatos e entregue o Resumo da conjuntura.']
    return '\n'.join(lines)


def write(now):
    cfg = brief.config()
    items = items_recent(now)
    if len(items) < 8:
        raise RuntimeError(f'poucas manchetes ({len(items)})')
    user = prompt(items, now)
    answer, _ = brief.ask_claude(cfg['model'], SYSTEM, user, schema=SCHEMA)
    problems = check(answer, items)
    if problems:
        answer, _ = brief.ask_claude(cfg['model'], SYSTEM, user + '\n\nA resposta anterior tinha problemas: ' +
                                     '; '.join(problems) + '. Entregue de novo, corrigida.', schema=SCHEMA)
        problems = check(answer, items)
        if problems:
            raise RuntimeError('; '.join(problems))
    by = {it['id']: it for it in items}
    rec = {'updated': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
           'abertura': answer['abertura'].strip(), 'abertura_en': answer['abertura_en'].strip(),
           'abertura_es': answer['abertura_es'].strip(),
           'itens': [{k: i[k].strip() for k in ('titulo', 'titulo_en', 'titulo_es', 'por_que', 'por_que_en', 'por_que_es',
                                                 'acompanhar', 'acompanhar_en', 'acompanhar_es')}
                     | {'fonte': by[i['id']].get('source', ''), 'url': by[i['id']].get('url', ''), 'hora': by[i['id']].get('time', '')}
                     for i in answer['itens']]}
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    keep_day(rec, now)
    print('conjuntura: ' + rec['abertura'])
    return 0


def keep_day(rec, now):
    """Adds the summary to data/conjuntura/AAAA-MM-DD.json (Brasília date) and drops days older than KEEP_DAYS."""
    os.makedirs(DAYS, exist_ok=True)
    path = os.path.join(DAYS, now.date().isoformat() + '.json')
    recs = [r for r in brief.load(path, []) if isinstance(r, dict) and r.get('updated') != rec['updated']]
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(recs + [rec], f, ensure_ascii=False, indent=1)
    oldest = (now.date() - timedelta(days=KEEP_DAYS)).isoformat()
    for name in os.listdir(DAYS):
        if name.endswith('.json') and name[:10] < oldest:
            os.remove(os.path.join(DAYS, name))


def main(argv):
    mode = argv[1] if len(argv) > 1 else 'due'
    now = brief.now_brt()
    if mode == 'due':
        why = due(load(os.environ.get('CJ_STATE') or OUT), now)
        print('conjuntura: ' + (why or 'na hora de escrever'))
        return 1 if why else 0
    if mode == 'write':
        why = due(load(OUT), now)
        if why and not os.environ.get('CJ_FORCE'):
            print('conjuntura: ' + why)
            return 0
        return write(now)
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
