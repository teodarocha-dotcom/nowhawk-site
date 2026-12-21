"""WhatsApp test: sends today's Morning Brief of one sector as a text message and a voice note.

Runs only by hand (workflow "WhatsApp teste"), from Meta's free test number to the numbers registered on it.
Environment (all GitHub secrets, never printed): WHATSAPP_TOKEN, WHATSAPP_PHONE_ID, WHATSAPP_TO (one or more
numbers, comma separated, digits only with country code), WHATSAPP_NOME (optional first name for the greeting),
GEMINI_API_KEY (voice). Inputs: SETOR, VOZ, MODO (texto_e_audio | so_texto | modelo).
The phone number and the name never go to the log or to the repository.
"""
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import wave
from datetime import datetime, timedelta, timezone

GRAPH = 'https://graph.facebook.com/v25.0'
BRT = timezone(timedelta(hours=-3))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIAS = ['segunda-feira', 'terça-feira', 'quarta-feira', 'quinta-feira', 'sexta-feira', 'sábado', 'domingo']
MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro',
         'novembro', 'dezembro']
SETORES = {'varejo', 'financas', 'tecnologia', 'energia', 'saude', 'midia', 'industria', 'agro', 'publico'}
ESTILO = ('Leia em português do Brasil, como um homem maduro e experiente, um analista que conhece o assunto: '
          'tom sério, calmo e seguro, ritmo pausado, frases bem terminadas, sem entusiasmo de propaganda. '
          'O nome da marca, NowHawk, é dito em inglês: náu-hók.')
AVISO = 'Informação e análise, não recomendação de investimento.'


def latest_brief(setor):
    base = os.path.join(ROOT, 'data', 'briefs')
    days = sorted(d for d in os.listdir(base) if re.fullmatch(r'\d{4}-\d{2}-\d{2}', d))
    for d in reversed(days):
        p = os.path.join(base, d, setor + '.json')
        if os.path.exists(p):
            return json.load(open(p, encoding='utf-8'))
    sys.exit('Nenhuma edição encontrada para ' + setor)


def data_extenso(iso):
    d = datetime.strptime(iso, '%Y-%m-%d')
    return f'{DIAS[d.weekday()]}, {d.day} de {MESES[d.month - 1]}'


def texto(b):
    linhas = [f'*NowHawk Morning Brief*', f'*{b["name"]}*, {data_extenso(b["date"])}', '', b['abertura'], '']
    for s in b['sinais']:
        linhas += [f'*Peso {s["peso"]}.* {s["titulo"]}', s['por_que'], f'Fonte: {s["fonte"]}, {s["url"]}', '']
    nums = [f'{n[0]} {n[1]}' for n in b.get('numeros', [])[:3]]
    if nums:
        linhas += ['*Números:* ' + '; '.join(nums) + '.', '']
    linhas += [f'Edição completa: https://nowhawk.com/setores/{b["sector"]}/', '', f'_{AVISO}_']
    out = '\n'.join(linhas)
    return out[:4000]


def roteiro(b, nome):
    oi = f'Bom dia, {nome}.' if nome else 'Bom dia.'
    partes = [f'{oi} Este é o Morning Brief do NowHawk para {b["name"]}, {data_extenso(b["date"])}.', b['abertura']]
    for i, s in enumerate(b['sinais']):
        abre = 'Primeiro' if i == 0 else 'Depois' if i < len(b['sinais']) - 1 else 'Por fim'
        partes.append(f'{abre}, com peso {s["peso"]}: {s["titulo"].rstrip(".")}. {s["por_que"]}')
    partes.append('As fontes de cada fato estão na mensagem de texto. ' + AVISO)
    return '\n\n'.join(partes)


def voz(script, voice, out_wav):
    key = os.environ.get('GEMINI_API_KEY', '').strip()
    if not key:
        sys.exit('Falta o segredo GEMINI_API_KEY')
    model = 'gemini-3.8-flash-tts'
    url = f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
    tries = [(voice, False), ('Charon', False), ('Charon', True)] if voice != 'Charon' else [('Charon', False), ('Charon', True)]
    for name, legacy in tries:
        if legacy:
            part = {'text': f'{ESTILO}\n\n{script}'}
            vc = {'prebuiltVoiceConfig': {'voiceName': name}}
        else:
            part = {'text': script, 'speech_metadata': {'style': ESTILO}}
            vc = {'voice': name}
        body = {'contents': [{'role': 'user', 'parts': [part]}],
                'generationConfig': {'responseModalities': ['AUDIO'], 'speechConfig': {'voiceConfig': vc}}}
        for attempt in range(4):
            req = urllib.request.Request(url, data=json.dumps(body).encode(), method='POST',
                                         headers={'x-goog-api-key': key, 'Content-Type': 'application/json'})
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    res = json.load(r)
                data = next(p['inlineData'] for p in res['candidates'][0]['content']['parts'] if 'inlineData' in p)
                raw = base64.b64decode(data['data'])
                if raw[:4] == b'RIFF':
                    open(out_wav, 'wb').write(raw)
                else:
                    m = re.search(r'rate=(\d+)', data.get('mimeType', ''))
                    with wave.open(out_wav, 'wb') as w:
                        w.setnchannels(1); w.setsampwidth(2); w.setframerate(int(m.group(1)) if m else 24000)
                        w.writeframes(raw)
                print('voz:', name, 'ok')
                return
            except urllib.error.HTTPError as e:
                msg = e.read()[:300].decode('utf-8', 'replace')
                print('voz:', name, 'HTTP', e.code, msg)
                if e.code in (429, 500, 502, 503, 504):
                    time.sleep(15 * (attempt + 1))
                    continue
                break
            except Exception as e:  # noqa: BLE001
                print('voz:', name, 'erro', type(e).__name__)
                time.sleep(5)
    sys.exit('Não consegui gerar o áudio')


def ogg(wav_path, ogg_path):
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', wav_path, '-ac', '1', '-ar', '48000',
                    '-c:a', 'libopus', '-b:a', '32k', '-application', 'voip', ogg_path], check=True)
    with wave.open(wav_path) as w:
        secs = w.getnframes() / w.getframerate()
    print(f'áudio: {secs:.0f} s, {os.path.getsize(ogg_path) // 1024} KB')


def graph(path, payload=None, files=None):
    token = os.environ['WHATSAPP_TOKEN'].strip()
    if files:  # multipart upload through curl, the token goes in a header file so it never shows in ps
        with tempfile.NamedTemporaryFile('w', delete=False) as h:
            h.write(f'Authorization: Bearer {token}\n')
        cmd = ['curl', '-sS', '-H', f'@{h.name}', f'{GRAPH}/{path}']
        for k, v in files.items():
            cmd += ['-F', f'{k}=@{v[0]};type={v[1]}']
        for k, v in (payload or {}).items():
            cmd += ['--form-string', f'{k}={v}']
        try:
            res = json.loads(subprocess.run(cmd, check=True, capture_output=True, text=True).stdout)
        finally:
            os.unlink(h.name)
        return res
    req = urllib.request.Request(f'{GRAPH}/{path}', data=json.dumps(payload).encode(), method='POST',
                                 headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read())
        except ValueError:
            return {'error': {'code': e.code, 'message': 'HTTP ' + str(e.code)}}


def report(what, res):
    if 'error' in res:
        err = res['error']
        code = err.get('code')
        print(f'{what}: erro {code}: {str(err.get("message", ""))[:160]}')
        if code == 131047 or 'Re-engagement' in str(err):
            print('  A conversa não está aberta. Mande "oi" do seu WhatsApp para o número de teste e rode de novo.')
        if code == 131030:
            print('  Esse número não está na lista de destinatários do número de teste.')
        if code in (190, 401):
            print('  O token venceu ou está errado. Gere outro na página API Setup e troque o segredo WHATSAPP_TOKEN.')
        return False
    print(f'{what}: enviado')
    return True


def main():
    for k in ('WHATSAPP_TOKEN', 'WHATSAPP_PHONE_ID', 'WHATSAPP_TO'):
        if not os.environ.get(k, '').strip():
            sys.exit(f'Falta o segredo {k}')
    phone_id = re.sub(r'\D', '', os.environ['WHATSAPP_PHONE_ID'])
    tos = [re.sub(r'\D', '', t) for t in os.environ['WHATSAPP_TO'].split(',') if re.sub(r'\D', '', t)]
    setor = (os.environ.get('SETOR') or 'financas').strip()
    if setor not in SETORES:
        sys.exit('setor inválido')
    modo = (os.environ.get('MODO') or 'texto_e_audio').strip()
    voice = re.sub(r'[^A-Za-z0-9_\-]', '', os.environ.get('VOZ') or 'Charon') or 'Charon'
    nome = re.sub(r'[^\wÀ-ÿ \-]', '', os.environ.get('WHATSAPP_NOME', '')).strip()[:30]
    b = latest_brief(setor)
    print('edição:', b['date'], b['name'], len(b['sinais']), 'sinais')

    ok = True
    for i, to in enumerate(tos, 1):
        who = f'destinatário {i}'
        if modo == 'modelo':
            ok &= report(f'{who}, modelo hello_world', graph(f'{phone_id}/messages', {
                'messaging_product': 'whatsapp', 'to': to, 'type': 'template',
                'template': {'name': 'hello_world', 'language': {'code': 'en_US'}}}))
            continue
        ok &= report(f'{who}, texto', graph(f'{phone_id}/messages', {
            'messaging_product': 'whatsapp', 'recipient_type': 'individual', 'to': to, 'type': 'text',
            'text': {'body': texto(b), 'preview_url': False}}))
    if modo != 'texto_e_audio' or not ok:
        sys.exit(0 if ok else 1)

    work = tempfile.mkdtemp()
    wav, oggp = os.path.join(work, 'brief.wav'), os.path.join(work, 'brief.ogg')
    script = roteiro(b, nome)
    print('roteiro:', len(script.split()), 'palavras')
    voz(script, voice, wav)
    ogg(wav, oggp)
    up = graph(f'{phone_id}/media', {'messaging_product': 'whatsapp', 'type': 'audio/ogg'},
               files={'file': (oggp, 'audio/ogg')})
    if 'id' not in up:
        report('upload do áudio', up)
        sys.exit(1)
    print('upload do áudio: ok')
    for i, to in enumerate(tos, 1):
        ok &= report(f'destinatário {i}, áudio', graph(f'{phone_id}/messages', {
            'messaging_product': 'whatsapp', 'recipient_type': 'individual', 'to': to, 'type': 'audio',
            'audio': {'id': up['id'], 'voice': True}}))
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
