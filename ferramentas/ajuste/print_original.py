#!/usr/bin/env python3
"""Gera a imagem do arquivo original para o print de validação.
Uso: python3 print_original.py <arquivo .pdf|.xlsx|.xls|.csv> <saida.png>
PDF: página 1 (e 2, se houver) em PNG, cortando a margem em branco. Planilha/CSV: tabela renderizada num Chromium."""
import sys, subprocess, os, tempfile, html
from PIL import Image, ImageChops
arq, out = sys.argv[1], sys.argv[2]
def cortar(im):
    bg = Image.new(im.mode, im.size, (255, 255, 255)); bb = ImageChops.difference(im, bg).getbbox()
    return im.crop((max(bb[0]-20,0), max(bb[1]-20,0), min(bb[2]+20,im.width), min(bb[3]+20,im.height))) if bb else im
if arq.lower().endswith('.pdf'):
    d = tempfile.mkdtemp(); subprocess.run(['pdftoppm', '-r', '110', '-png', '-f', '1', '-l', '2', arq, os.path.join(d, 'p')], check=True, stderr=subprocess.DEVNULL)
    pags = [cortar(Image.open(os.path.join(d, f)).convert('RGB')) for f in sorted(os.listdir(d))]
    w = max(p.width for p in pags); h = sum(p.height for p in pags) + 10 * (len(pags) - 1)
    im = Image.new('RGB', (w, h), 'white'); y = 0
    for p in pags: im.paste(p, (0, y)); y += p.height + 10
    im.save(out)
else:
    import pandas as pd
    df = pd.read_csv(arq, sep=None, engine='python', dtype=str, header=None) if arq.lower().endswith('.csv') else pd.read_excel(arq, dtype=str, header=None)
    df = df.fillna('').head(80)
    t = '<table>' + ''.join('<tr>' + ''.join(f'<td>{html.escape(str(v))}</td>' for v in r) + '</tr>' for r in df.values.tolist()) + '</table>'
    page = f'<html><body style="margin:10px;font:12px Arial"><style>td{{border:1px solid #ccc;padding:3px 6px;white-space:nowrap}}table{{border-collapse:collapse}}</style>{t}</body></html>'
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1400, 'height': 800}); pg.set_content(page)
        pg.locator('table').screenshot(path=out); b.close()
