"""Copy the public ids the sign-up needs (Resend lists and sectors) into lib/config.json before a deploy.

  python3 api/sync_config.py
Nothing secret: the same ids are in data/brief-config.json. The Resend key lives only in Netlify's
environment variables (RESEND_API_KEY).
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'engine'))
import brief  # noqa: E402

cfg = brief.load(brief.CONFIG, {})
assert cfg.get('segment_id') and cfg.get('trial_segment_id'), 'rode o setup da Resend antes'
out = {
    'segment_id': cfg['segment_id'],
    'trial_segment_id': cfg['trial_segment_id'],
    'from': cfg.get('from') or brief.DEFAULT_CONFIG['from'],
    'reply_to': cfg.get('reply_to_public') or 'contato@nowhawk.com',
    'sectors': {s[0]: {'name': s[1], 'topic': cfg['topics'].get(s[0])} for s in brief.SECTORS
                if cfg['topics'].get(s[0]) and s[0] in (cfg.get('active') or [x[0] for x in brief.SECTORS])},
    'trial_days': 7,
}
with open(os.path.join(ROOT, 'api', 'lib', 'config.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
    f.write('\n')
print('lib/config.json:', len(out['sectors']), 'setores')
