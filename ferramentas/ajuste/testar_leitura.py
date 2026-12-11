#!/usr/bin/env python3
"""Testa a leitura de um pedido (PDF/XLSX/CSV) no HTML de importação, num Chromium sem internet.

Uso: python3 testar_leitura.py <index.html> <arquivo> <pasta_saida> [--libs <node_modules>]
  - As bibliotecas que o HTML carrega da CDN (pdf.js, xlsx-js-style, jsPDF) são servidas de node_modules.
    Instale antes:  npm install (nesta pasta; inclui o Tesseract.js usado em PDF sem texto)
  - O Supabase é substituído por um cliente falso (sem login, nada é gravado).
Saída: <pasta_saida>/resultado.json (status, erros do console, colunas lidas) e html.png (print da seção Pedido).
"""
import asyncio, json, os, sys, http.server, threading, functools, pathlib

html, arquivo, saida = sys.argv[1], sys.argv[2], sys.argv[3]
libs = sys.argv[sys.argv.index('--libs') + 1] if '--libs' in sys.argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'node_modules')
os.makedirs(saida, exist_ok=True)
pasta = os.path.dirname(os.path.abspath(html))
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=pasta))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{srv.server_address[1]}/{os.path.basename(html)}'

LIBS = {
    'xlsx-js-style@1.2.0/dist/xlsx.bundle.js': 'xlsx-js-style/dist/xlsx.bundle.js',
    'jspdf/2.5.1/jspdf.umd.min.js': 'jspdf/dist/jspdf.umd.min.js',
    'pdf.js/3.11.174/pdf.min.js': 'pdfjs-dist/build/pdf.min.js',
    'pdf.js/3.11.174/pdf.worker.min.js': 'pdfjs-dist/build/pdf.worker.min.js',
}
# Prefixos (OCR de PDF sem texto): o resto da URL vira o caminho dentro do pacote.
PREFIXOS = {
    'tesseract.js@5.1.1/': 'tesseract.js/',
    'tesseract.js-core@5.1.1/': 'tesseract.js-core/',
    '@tesseract.js-data/por@1.0.0/': '@tesseract.js-data/por/',
}
FAKE_SB = """
const q=()=>{const o={select:()=>o,eq:()=>o,neq:()=>o,in:()=>o,is:()=>o,gte:()=>o,lte:()=>o,order:()=>o,limit:()=>o,
  maybeSingle:async()=>({data:null,error:null}),single:async()=>({data:null,error:null}),insert:async()=>({data:null,error:null}),
  update:()=>o,upsert:async()=>({data:null,error:null}),delete:()=>o,then:(r)=>r({data:[],error:null})};return o;};
export function createClient(){return {auth:{getSession:async()=>({data:{session:null}}),getUser:async()=>({data:{user:null}}),
  onAuthStateChange:()=>({data:{subscription:{unsubscribe(){}}}}),signOut:async()=>({}),signInWithPassword:async()=>({error:{message:'teste'}})},
  from:()=>q(),rpc:async()=>({data:null,error:null}),functions:{invoke:async()=>({data:null,error:null})},
  storage:{from:()=>({upload:async()=>({}),createSignedUrl:async()=>({data:null})})}};}
"""

async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 1400, 'height': 1000})
        logs, todos = [], []
        pg.on('console', lambda m: (todos.append(f'{m.type}: {m.text}'[:400]), logs.append(f'{m.type}: {m.text}') if m.type in ('error', 'warning') else None))
        pg.on('pageerror', lambda e: logs.append(f'pageerror: {e}'))

        async def rota(route):
            u = route.request.url
            for k, v in LIBS.items():
                if k in u:
                    return await route.fulfill(path=os.path.join(libs, v), content_type='application/javascript')
            for k, v in PREFIXOS.items():
                if k in u:
                    arq = os.path.join(libs, v, u.split(k, 1)[1].split('?')[0])
                    tipo = 'application/wasm' if arq.endswith('.wasm') else ('application/gzip' if arq.endswith('.gz') else 'application/javascript')
                    return await route.fulfill(path=arq, content_type=tipo)
            if 'supabase-js' in u:
                return await route.fulfill(body=FAKE_SB, content_type='application/javascript')
            if u.startswith('http://127.0.0.1'):
                return await route.continue_()
            return await route.fulfill(status=204, body='')
        await pg.context.route('**/*', rota)
        await pg.goto(url)
        await pg.wait_for_timeout(1500)
        # vai para a seção Pedido, se houver navegação
        await pg.evaluate("()=>{const p=[...document.querySelectorAll('.panel')].indexOf(document.getElementById('panel1'));if(window.goTo&&p>=0)goTo(p);}")
        ext = pathlib.Path(arquivo).suffix.lower()
        alvo = '#pdf-input' if ext == '.pdf' else '#xlsx-input'
        await pg.set_input_files(alvo, arquivo)
        await pg.wait_for_timeout(4000)
        # PDF sem texto: o OCR demora mais; espera o status sair de "Lendo/reconhecendo"
        for _ in range(60):
            st = await pg.evaluate("()=>((document.getElementById('pdf-status')||{}).innerText||'')")
            if '⏳' not in st: break
            await pg.wait_for_timeout(1000)
        r = await pg.evaluate("""()=>{const v=id=>{const e=document.getElementById(id);return e?e.value.split('\\n'):[]};
          const st=document.getElementById('pdf-status')||{};const sx=document.getElementById('xlsx-status')||{};
          return {status_pdf:(st.innerText||'').trim(),status_xlsx:(sx.innerText||'').trim(),
            cnpjs:v('p-cnpjs'),eans:v('p-eans'),descs:v('p-descs'),qtds:v('p-qtds'),os:v('p-os'),
            modal_envio:!!document.querySelector('.modal-envio-arq, #modal-envio-arquivo, [id*="envio"][style*="flex"]')}}""")
        r['console'] = logs
        r['console_todos'] = todos[-60:]
        json.dump(r, open(os.path.join(saida, 'resultado.json'), 'w'), ensure_ascii=False, indent=1)
        await pg.evaluate("()=>document.querySelectorAll('#panel1 textarea').forEach(t=>{t.style.height='auto';t.style.height=(t.scrollHeight+4)+'px';})")
        el = await pg.query_selector('#panel1')
        await (el.screenshot(path=os.path.join(saida, 'html.png')) if el else pg.screenshot(path=os.path.join(saida, 'html.png'), full_page=False))
        await b.close()
    print(json.dumps(r, ensure_ascii=False, indent=1))

asyncio.run(main())
