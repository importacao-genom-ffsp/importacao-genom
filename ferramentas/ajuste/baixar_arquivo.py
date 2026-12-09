#!/usr/bin/env python3
"""Baixa o arquivo original de um envio (arquivos_recebidos.caminho) pelo edge function ajuste-pronto.
Uso: AJUSTE_TOKEN=<app_secrets.claude_ajuste_token> python3 baixar_arquivo.py "<caminho>" <saida>"""
import os, sys, json, base64, urllib.request
URL = 'https://hrqsohrhebynjsnmxjkb.supabase.co/functions/v1/ajuste-pronto'
body = json.dumps({'token': os.environ['AJUSTE_TOKEN'], 'acao': 'baixar', 'caminho': sys.argv[1]}).encode()
r = json.load(urllib.request.urlopen(urllib.request.Request(URL, body, {'Content-Type': 'application/json'}), timeout=60))
open(sys.argv[2], 'wb').write(base64.b64decode(r['b64'])); print('ok', sys.argv[2], r.get('tipo'))
