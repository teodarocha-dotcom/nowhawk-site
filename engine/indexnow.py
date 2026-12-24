"""Tell IndexNow search engines (Bing, Yandex, Seznam, Naver and others) that
NowHawk's pages changed, right after a deploy, including the dated pages that are new today. Bing's index also feeds
answers in ChatGPT search and Copilot.

Pings on every push, and on scheduled runs only every 6 hours, so engines
are not asked to recrawl every 15 minutes. Standard library only.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

HOST = 'nowhawk.com'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = open(os.path.join(ROOT, 'engine', 'indexnow.key')).read().strip()
URLS = [f'https://{HOST}/', f'https://{HOST}/en/', f'https://{HOST}/es/', f'https://{HOST}/indicadores/', f'https://{HOST}/expectativas/', f'https://{HOST}/exemplo/', f'https://{HOST}/setores/']
URLS += [f'https://{HOST}/setores/{s}/' for s in ('varejo', 'financas', 'tecnologia', 'energia', 'saude', 'midia', 'industria', 'agro', 'publico')]

URLS += [f'https://{HOST}/conjuntura/', f'https://{HOST}/en/big-picture/', f'https://{HOST}/llms-full.txt', f'https://{HOST}/llms.txt']
URLS += [f'https://{HOST}/{p}/' for p in ('copom', 'agenda', 'boletim-focus', 'ipca', 'seu-site', 'calendario-economico', 'reforma-tributaria-2027', 'termometro', 'radar-executivo', 'imprensa', 'termos', 'privacidade', 'metodo', 'quem-faz', 'videos', 'artigos')]
try:  # dated pages that are new or changed today, listed by render.py
    URLS += [u for u in json.load(open(os.path.join(os.environ.get('RUNNER_TEMP') or '/tmp', 'nowhawk-fresh.json')))
             if u.startswith(f'https://{HOST}/') and u not in URLS]
except (OSError, ValueError):
    pass

event = os.environ.get('GITHUB_EVENT_NAME', 'manual')
now = datetime.now(timezone.utc)
if event == 'schedule' and not (now.hour % 6 == 0 and now.minute < 15):
    print('IndexNow: skipped on this scheduled run')
    sys.exit(0)

body = json.dumps({'host': HOST, 'key': KEY, 'keyLocation': f'https://{HOST}/{KEY}.txt', 'urlList': URLS}).encode()
req = urllib.request.Request('https://api.indexnow.org/indexnow', data=body, method='POST',
                             headers={'Content-Type': 'application/json; charset=utf-8',
                                      'User-Agent': 'NowHawkRadar/1.0 (+https://nowhawk.com)'})
try:
    with urllib.request.urlopen(req, timeout=20) as r:
        print('IndexNow:', r.status)
except urllib.error.HTTPError as e:
    print('IndexNow:', e.code, e.read()[:200])
except Exception as e:  # never fail the deploy over a ping
    print('IndexNow error:', e)
