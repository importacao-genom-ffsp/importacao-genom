#!/usr/bin/env python3
"""Manda para o app o resultado de um ajuste: texto + prints. Marca o arquivo como "aguardando validação" e avisa o administrador.
Uso: AJUSTE_TOKEN=... python3 enviar_ajuste.py <id> <texto.txt> <img1.png> [img2.png ...]"""
import os, sys, io, json, base64, urllib.request
from PIL import Image
URL = 'https://hrqsohrhebynjsnmxjkb.supabase.co/functions/v1/ajuste-pronto'
def b64(p):
    im = Image.open(p).convert('RGB')
    if im.width > 1400: im = im.resize((1400, int(im.height * 1400 / im.width)))
    buf = io.BytesIO(); im.save(buf, 'JPEG', quality=85); return base64.b64encode(buf.getvalue()).decode()
body = {'token': os.environ['AJUSTE_TOKEN'], 'id': int(sys.argv[1]), 'texto': open(sys.argv[2], encoding='utf-8').read().strip(),
        'imagens': [{'b64': b64(p), 'tipo': 'image/jpeg'} for p in sys.argv[3:]]}
r = urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), {'Content-Type': 'application/json'}), timeout=120)
print(r.read().decode())
