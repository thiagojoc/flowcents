"""Efeito de data especial ao abrir o app (app/festa.js): aparece no dia certo,
uma vez, com o texto certo, fecha no toque e não encosta nos dados."""
import asyncio, datetime, os, subprocess, sys, time
from playwright.async_api import async_playwright
PORTA = 8799
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TXT = 'O que mais vale na vida nunca vai aparecer num extrato. Que esta noite você tenha tudo isso por perto.'
FOTOS = os.environ.get('FOTOS')
falhas = []
def ok(c, nome):
    print(('  ok   ' if c else '  FALHA ') + nome)
    if not c: falhas.append(nome)

async def abrir(b, dia, reduz=False, q=''):
    c = await b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, timezone_id='America/Maceio', service_workers='block', reduced_motion='reduce' if reduz else 'no-preference')
    pg = await c.new_page(); pg.erros = []
    pg.on('pageerror', lambda e: pg.erros.append(str(e)))
    await pg.add_init_script("{const D=Date,z=D.now(),a=new D('%sT20:45:00-03:00').getTime();window.Date=class extends D{constructor(...x){x.length?super(...x):super(a+D.now()-z)}static now(){return a+D.now()-z}}}" % dia)
    await pg.goto(f'http://127.0.0.1:{PORTA}/app/?demo=1&limpo=1' + q)
    return c, pg
async def espera(pg, s=14):
    try: await pg.wait_for_selector('.festa', timeout=s * 1000); return True
    except Exception: return False

async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            print(nome); b = await B.launch()
            for dia, quer in (('2026-12-24', 1), ('2026-12-25', 1), ('2027-12-24', 1), ('2026-12-23', 0), ('2026-12-26', 0)):
                c, pg = await abrir(b, dia); ok(await espera(pg, 14 if quer else 7) == bool(quer), f'{dia}: ' + ('aparece' if quer else 'não aparece')); ok(not pg.erros, f'{dia}: sem erro {pg.erros[:1]}'); await c.close()
            c, pg = await abrir(b, '2026-12-24')
            await pg.evaluate("state.settings.apelido='Thiago'"); antes = await pg.evaluate("JSON.stringify([state.transactions,state.settings,state.view])")
            await espera(pg); await pg.wait_for_timeout(3000)
            t = await pg.evaluate("(()=>{const x=document.querySelector('.festa-txt');return [x.children[0].textContent,x.children[1].textContent,+x.style.opacity,document.querySelector('.festa').getBoundingClientRect().height]})()")
            ok(t[:2] == ['Feliz Natal, Thiago!', TXT] and t[2] == 1 and t[3] == 844, f'texto e tamanho {t}')
            if FOTOS: await pg.screenshot(path=f'{FOTOS}/app_{nome}.png')
            await pg.touchscreen.tap(195, 700); await pg.wait_for_timeout(1500)
            ok(await pg.locator('.festa').count() == 0, 'toque fecha')
            ok(await pg.evaluate("JSON.stringify([state.transactions,state.settings,state.view])") == antes, 'dados e tela intactos')
            await pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); ok(not await espera(pg, 4), 'não repete ao voltar para o app'); await c.close()
            c, pg = await abrir(b, '2026-12-24'); await espera(pg); await pg.wait_for_timeout(9200); ok(await pg.locator('.festa').count() == 0, 'some sozinho'); await c.close()
            c, pg = await abrir(b, '2026-12-24', reduz=True); await espera(pg); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("+document.querySelector('.festa-txt').style.opacity") == 1, 'sem animação: mostra a mensagem'); await pg.touchscreen.tap(195, 700); await pg.wait_for_timeout(200); ok(await pg.locator('.festa').count() == 0, 'sem animação: toque fecha'); await c.close()
            c, pg = await abrir(b, '2026-12-24'); await pg.wait_for_timeout(400); await pg.evaluate("document.body.insertAdjacentHTML('beforeend','<div id=cap style=\"position:fixed;inset:0;z-index:99999;background:#000\"></div>')")
            ok(not await espera(pg, 7), 'espera quando há janela por cima (PIN)'); await pg.evaluate("document.getElementById('cap').remove()"); ok(await espera(pg, 5), 'aparece depois que a janela fecha'); await c.close()
            c, pg = await abrir(b, '2026-12-24'); await pg.wait_for_timeout(300); await pg.evaluate("navigate('history')"); ok(not await espera(pg, 7), 'não atrapalha quem está em outra tela'); await c.close()
            await b.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv.terminate()
print('FESTA OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
