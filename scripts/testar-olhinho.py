#!/usr/bin/env python3
"""O olhinho em toda tela que mostra dinheiro: aparece com o valor à vista, esconde tudo e devolve tudo."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PORTA = 8854; FOTOS = os.environ.get('FOTOS'); falhas = []
def ok(c, t):
    print(('  ok   ' if c else '  FALHA ') + t)
    if not c: falhas.append(t)
TXT = "document.getElementById('content').innerText"
async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            b = await B.launch()
            for w, h in ((390, 844), (320, 568)):
                print(nome, w); pg = await b.new_page(viewport={'width': w, 'height': h}); erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
                await pg.goto(f'http://127.0.0.1:{PORTA}/app/?demo=1&limpo=1'); await pg.evaluate("localStorage.setItem('ff_festa',todayStr()+'|3|0|*')"); await pg.wait_for_timeout(3000)
                telas = [('planning', k) for k in await pg.evaluate("SECOES_FIN.map(x=>x.k)")] + [(v, None) for v in ('dashboard', 'history', 'charts', 'planning')]
                for v, k in telas:
                    n = k or v
                    async def abre(): await pg.evaluate("([v,k])=>{state.view=v;state.financa=k;state.orcCat=null;state.cartaoAberto=null;render();scrollTo(0,0)}", [v, k]); await pg.wait_for_timeout(350)
                    await abre(); t = await pg.evaluate(TXT)
                    if not __import__('re').search(r'R\$\s?\d', t): continue
                    q = await pg.locator('#content .ff-olho').count(); ok(q == 1, f'{n}: um olhinho com os valores à vista ({q})')
                    if q != 1: continue
                    r = await pg.evaluate("(()=>{const e=document.querySelector('#content .ff-olho').getBoundingClientRect();const a=document.elementFromPoint(e.x+e.width/2,e.y+e.height/2);return [e.left>=0,e.right<=innerWidth,e.bottom<innerHeight,e.width>=36&&e.height>=36,!!(a&&a.closest('.ff-olho')),document.documentElement.scrollWidth<=innerWidth]})()"); ok(all(r), f'{n}: na tela, sem nada por cima e fácil de tocar {r}')
                    if FOTOS: await pg.screenshot(path=f'{FOTOS}/ol_{nome}_{w}_{n}.png')
                    await pg.click('#content .ff-olho'); await pg.wait_for_timeout(300); e = await pg.evaluate(TXT); import re
                    ok('••••' in e and not re.search(r'R\$\s?\d', e), f'{n}: tocou, escondeu tudo'); await pg.click('#content .ff-olho'); await pg.wait_for_timeout(300); ok('••••' not in await pg.evaluate(TXT), f'{n}: tocou de novo, voltou')
                ok(not erros, f'sem erro {erros[:2]}'); await pg.close()
            await b.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv.terminate()
print('OLHINHO OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
