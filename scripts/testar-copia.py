"""Cópia guardada do app (service worker): abre na hora com rede lenta, troca
quando há versão nova, nunca guarda página pela metade e abre sem internet."""
import asyncio, http.server, os, re, shutil, sys, tempfile, threading, time
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T = tempfile.mkdtemp(); shutil.copytree(RAIZ + '/app', T + '/app'); PORTA = 8823; falhas = []
R = {'lento': 0, 'corta': False, 'fora': False, 'paginas': 0}
def ok(c, n):
    print(('  ok   ' if c else '  FALHA ') + n)
    if not c: falhas.append(n)
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=T, **k)
    def log_message(s, *a): pass
    def do_GET(s):
        if R['fora']: s.connection.close(); return
        cam = s.path.split('?')[0]
        if cam in ('/app/', '/app/index.html'):
            R['paginas'] += 1; h = open(T + '/app/index.html', 'rb').read()
            if R['corta']: h = h[:300000]
            s.send_response(200); s.send_header('Content-Type', 'text/html; charset=utf-8'); s.send_header('Content-Length', str(len(h))); s.end_headers(); n = len(h) // 20 + 1
            for i in range(0, len(h), n):
                if R['lento']: time.sleep(R['lento'] / 20)
                try: s.wfile.write(h[i:i + n])
                except Exception: return
            return
        super().do_GET()
def versao(v):
    p = T + '/app/index.html'; h = open(p, encoding='utf-8').read(); open(p, 'w', encoding='utf-8').write(re.sub(r"VERSAO_APP = '[^']*'", f"VERSAO_APP = '{v}'", h)); open(T + '/app/versao.json', 'w').write('{"v":"%s"}' % v)
async def rodar():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel='chromium'); c = await b.new_context(viewport={'width': 390, 'height': 844})
        await c.route('https://www.gstatic.com/**', lambda r: asyncio.ensure_future(r.fulfill(content_type='text/javascript', body="self.firebase={initializeApp(){},messaging:()=>({onBackgroundMessage(){}})};")))
        async def abre():
            pg = await c.new_page(); t = time.time()
            try: await pg.goto(f'http://localhost:{PORTA}/app/?demo=1&limpo=1', wait_until='domcontentloaded', timeout=40000)
            except Exception as e: await pg.close(); return None, None, str(e)[:60]
            v = await pg.evaluate("typeof VERSAO_APP==='undefined'?'QUEBRADA':VERSAO_APP"); return v, time.time() - t, pg
        versao('1'); v, t, pg = await abre(); ok(v == '1', 'primeira visita'); await pg.wait_for_timeout(4000); await pg.close()
        R['lento'] = 10; v, t, pg = await abre(); ok(v == '1' and t < 2.5, f'rede lenta: abre da cópia em {t:.1f} s (a página levaria 10 s)'); await pg.wait_for_timeout(6000); ok(await pg.evaluate("VERSAO_APP") == '1' and 'v=' not in pg.url, 'e não recarrega sozinha'); await pg.close()
        R['lento'] = 0; versao('2'); v, t, pg = await abre(); ok(v == '2', f'versão nova entra já nesta abertura ({t:.1f} s)'); await pg.close()
        R['lento'] = 9; versao('3'); v, t, pg = await abre(); ok(v == '2' and t < 6, f'versão nova com rede lenta: abre a guardada em {t:.1f} s (veio {v})'); await pg.wait_for_timeout(9000); await pg.close()
        v, t, pg = await abre(); ok(v == '3' and t < 2.5, f'e na abertura seguinte já é a nova ({t:.1f} s)'); await pg.close()
        R['lento'] = 0; R['corta'] = True; versao('4'); v, t, pg = await abre(); ok(v == '3', 'página pela metade nunca substitui a boa'); await pg.close(); R['corta'] = False
        v, t, pg = await abre(); ok(v == '4', 'e recupera quando a página vem inteira'); await pg.close()
        R['fora'] = True; v, t, pg = await abre(); ok(v == '4' and t < 3, f'sem internet abre ({t and round(t, 1)} s) {pg if v is None else ""}'); await b.close()
s = http.server.ThreadingHTTPServer(('127.0.0.1', PORTA), H); threading.Thread(target=s.serve_forever, daemon=True).start()
try: asyncio.run(rodar())
finally: s.shutdown(); shutil.rmtree(T, ignore_errors=True)
print('COPIA OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
