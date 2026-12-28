"""Barra de baixo com Finanças ou Mais abertos: visível, clicável, aba certa e nada escondido atrás dela."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
PORTA = 8801; RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FOTOS = os.environ.get('FOTOS'); falhas = []
def ok(c, n):
    print(('  ok   ' if c else '  FALHA ') + n)
    if not c: falhas.append(n)
ATIVA = "[...document.querySelectorAll('.nav-btn.active')].map(b=>b.dataset.nav).join()"
async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            b = await B.launch()
            for w, h in ((390, 844), (360, 640), (1280, 800)):
                pg = await b.new_page(viewport={'width': w, 'height': h}); erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
                await pg.goto(f'http://127.0.0.1:{PORTA}/app/?demo=1&limpo=1'); await pg.evaluate("localStorage.setItem('ff_festa',todayStr()+'|3|0|*')"); await pg.wait_for_timeout(3500)
                print(nome, w, h)
                for aba in ('planning', 'mais'):
                    await pg.click(f'.nav-btn[data-nav={aba}]'); await pg.wait_for_timeout(1000)
                    await pg.evaluate("new Promise(r=>{let a=-1,n=0;const t=setInterval(()=>{const e=document.querySelector('#painelMais>.edit-modal'),y=e?e.getBoundingClientRect().top:-2;y===a?n++:n=0;a=y;if(n>4||y===-2)clearInterval(t),r()},80)})")
                    ok(await pg.locator('#painelMais').count() == 1 and await pg.evaluate(ATIVA) == aba, f'{aba}: abre e marca a aba')
                    if FOTOS: await pg.screenshot(path=f'{FOTOS}/b_{nome}_{w}_{aba}.png')
                    ok(await pg.evaluate("(()=>{const m=document.querySelector('#painelMais>.edit-modal');m.scrollTop=m.scrollHeight;const u=[...m.querySelectorAll('button')].pop().getBoundingClientRect(),n=document.querySelector('.nav').getBoundingClientRect();return u.bottom<=n.top})()"), f'{aba}: último botão acima da barra')
                    await pg.evaluate('render()'); await pg.wait_for_timeout(200); ok(await pg.evaluate(ATIVA) == aba, f'{aba}: continua marcada depois de atualizar')
                    await pg.click(f'.nav-btn[data-nav={aba}]'); await pg.wait_for_timeout(300); ok(await pg.locator('#painelMais').count() == 0 and await pg.evaluate(ATIVA) == 'dashboard', f'{aba}: segundo toque fecha')
                await pg.click('.nav-btn[data-nav=planning]'); await pg.wait_for_timeout(300); await pg.click('.nav-btn[data-nav=mais]'); await pg.wait_for_timeout(300); ok(await pg.evaluate(ATIVA) == 'mais' and await pg.locator('#painelMais').count() == 1, 'troca de Finanças para Mais')
                await pg.fill('#buscaApp', 'cartao'); await pg.wait_for_timeout(200); ok(await pg.locator('#buscaAppRes button').count() > 0, 'busca funciona')
                await pg.evaluate("document.activeElement.blur()"); await pg.click('.nav-btn[data-nav=history]'); await pg.wait_for_timeout(400); ok(await pg.evaluate("state.view") == 'history' and await pg.locator('#painelMais').count() == 0 and await pg.evaluate(ATIVA) == 'history', 'vai para outra tela e fecha o painel')
                await pg.click('.nav-btn[data-nav=mais]'); await pg.wait_for_timeout(300); await pg.evaluate("document.querySelector('#maisBlocos button[onclick*=metas]').click()"); await pg.wait_for_timeout(400); ok(await pg.evaluate("state.view") == 'metas' and await pg.evaluate(ATIVA) == 'mais' and not await pg.evaluate("document.body.classList.contains('com-painel')"), 'abre Metas pelo Mais')
                ok(not erros, f'sem erro {erros[:1]}'); await pg.close()
            await b.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv.terminate()
print('BARRA OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
