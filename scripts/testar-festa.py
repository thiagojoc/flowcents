"""Efeito de data especial ao abrir o app (app/festa.js): aparece no dia certo,
uma vez, com o texto certo, fecha no toque e não encosta nos dados."""
import asyncio, datetime, os, subprocess, sys, time
from playwright.async_api import async_playwright
PORTA = 8811
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TXT = 'Nesta noite nasceu Jesus. Que a paz que Ele trouxe ao mundo esteja com você e com a sua família.'
FOTOS = os.environ.get('FOTOS')
falhas = []
def ok(c, nome):
    print(('  ok   ' if c else '  FALHA ') + nome)
    if not c: falhas.append(nome)

async def abrir(b, dia, reduz=False, q=''):
    c = await b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, timezone_id='America/Maceio', service_workers='block', reduced_motion='reduce' if reduz else 'no-preference')
    pg = await c.new_page(); pg.erros = []
    pg.on('pageerror', lambda e: pg.erros.append(str(e)))
    # Estes navegadores de teste não tocam mp4: aqui se testa o caminho sem vídeo.
    await pg.route('**/festa/*.mp4*', lambda r: asyncio.ensure_future(r.abort()))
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
            await pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); ok(not await espera(pg, 4), 'não repete logo em seguida')
            await pg.evaluate("localStorage.setItem('ff_festa',todayStr()+'|3|'+Date.now());verFesta()"); v = await espera(pg, 6); ok(v, 'quem já viu o desenho antigo hoje vê o novo na hora')
            if v: await pg.wait_for_timeout(600); await pg.touchscreen.tap(195, 700); await pg.wait_for_timeout(1500)
            await pg.evaluate("document.body.insertAdjacentHTML('beforeend','<div id=ffNicoBalao style=\"position:fixed;inset:0;z-index:901\"></div>');localStorage.removeItem('ff_festa');verFesta()"); v = await espera(pg, 6); ok(v, 'balão do Nick não segura o efeito'); await pg.evaluate("document.getElementById('ffNicoBalao').remove()")
            if v: await pg.wait_for_timeout(600); await pg.touchscreen.tap(195, 700); await pg.wait_for_timeout(1500)
            for n, quer in ((2, 1), (3, 1), (4, 0)):
                await pg.evaluate("{const k='ff_festa',v=localStorage.getItem(k).split('|');v[2]=Date.now()-3*3600000-1000;localStorage.setItem(k,v.join('|'));verFesta()}")
                v = await espera(pg, 6); ok(v == bool(quer), f'{n}ª vez, 3 horas depois: ' + ('aparece' if quer else 'não aparece'))
                if v: await pg.wait_for_timeout(600); await pg.touchscreen.tap(195, 700); await pg.wait_for_timeout(1500)
            await pg.evaluate("localStorage.setItem('ff_festa', todayStr());verFesta()"); ok(await espera(pg, 6), 'quem viu na versão anterior vê de novo'); await c.close()
            c, pg = await abrir(b, '2026-12-24'); await espera(pg); await pg.wait_for_timeout(9200); ok(await pg.locator('.festa').count() == 0, 'some sozinho'); await c.close()
            c, pg = await abrir(b, '2026-12-24', reduz=True); await espera(pg); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("+document.querySelector('.festa-txt').style.opacity") == 1, 'sem animação: mostra a mensagem'); await pg.touchscreen.tap(195, 700); await pg.wait_for_timeout(200); ok(await pg.locator('.festa').count() == 0, 'sem animação: toque fecha'); await c.close()
            c, pg = await abrir(b, '2026-12-24'); await pg.wait_for_timeout(400); await pg.evaluate("document.body.insertAdjacentHTML('beforeend','<div id=cap style=\"position:fixed;inset:0;z-index:99999;background:#000\"></div>')")
            ok(not await espera(pg, 7), 'espera quando há janela por cima (PIN)'); await pg.evaluate("document.getElementById('cap').remove()"); ok(await espera(pg, 5), 'aparece depois que a janela fecha'); await c.close()
            c, pg = await abrir(b, '2026-12-24'); await pg.wait_for_timeout(300); await pg.evaluate("navigate('history')"); ok(not await espera(pg, 7), 'não atrapalha quem está em outra tela'); await c.close()
            # As outras datas: (dia, preparo, título, trecho do texto) ou None quando não pode aparecer
            CASOS = [('2026-12-25', '', 'Feliz Natal, Zé!', 'Hoje nasceu Jesus'), ('2026-12-31', '', 'Feliz Ano\u00a0Novo, Zé!', 'Que 2027 venha'), ('2027-01-01', '', 'Feliz Ano\u00a0Novo, Zé!', 'Que 2027 venha'), ('2027-01-02', '', None, ''),
                ('2027-03-28', '', 'Feliz Páscoa, Zé!', 'recomeço'), ('2028-04-16', '', 'Feliz Páscoa, Zé!', 'recomeço'), ('2027-06-12', '', 'Feliz Dia dos Namorados, Zé!', 'quem se ama'),
                ('2027-06-12', "_casaDoc.membros=['a']", None, ''), ('2027-06-24', '', 'Bom São\u00a0João, Zé!', 'fogueira'), ('2027-11-25', '', 'Amanhã é Black\u00a0Friday', 'quanto ainda sobra'),
                ('2027-11-26', '', None, ''), ('2027-11-25', "state.transactions.unshift(higienizar({id:'x9',type:'expense',value:90000,description:'x',category:'outros',paymentMethod:'débito',date:todayStr(),valid:true,person:'eu',timestamp:Date.now()}));render()", 'Amanhã é Black\u00a0Friday', None),
                ('2027-11-25', "document.querySelector('[data-sobra=contas]').remove()", 'Amanhã é Black\u00a0Friday', 'quanto ainda sobra'),
                ('2027-08-10', "window._nascimento='1990-08-10';verFesta()", 'Hoje é o seu\u00a0dia, Zé!', 'O mundo ficou melhor'), ('2027-02-28', "window._nascimento='1988-02-29';verFesta()", 'Hoje é o seu\u00a0dia, Zé!', 'O mundo'),
                ('2028-02-28', "window._nascimento='1988-02-29';verFesta()", None, ''), ('2027-08-11', "window._nascimento='1990-08-10';verFesta()", None, '')]
            async def caso(i, dia, prep, tit, trecho):
                c, pg = await abrir(b, dia); await pg.evaluate("state.settings.apelido='Zé'")
                if prep: await pg.evaluate(prep)
                v = await espera(pg, 16 if tit else 7); nome_ = f'{dia} {prep[:28]}'
                if not tit: ok(not v, nome_ + ': não aparece')
                elif not v: ok(False, nome_ + ': deveria aparecer')
                else:
                    await pg.wait_for_timeout(3600)
                    t = await pg.evaluate("(()=>{const x=document.querySelector('.festa-txt'),r=x.getBoundingClientRect(),q=document.querySelector('[data-sobra=contas]')||document.querySelector('[data-sobra=saldo]').parentElement,a=q.getBoundingClientRect(),bf=document.querySelector('.festa').dataset.tipo==='blackfriday';return [x.children[0].textContent,x.children[1].textContent,r.top>=0&&r.bottom<=innerHeight,!bf||(r.bottom<=a.top||r.top>=a.bottom)]})()")
                    if trecho is None: trecho = 'olha como está o seu mês' if await pg.evaluate("(document.querySelector('[data-sobra=contas]')||{dataset:{}}).dataset.ok==='0'") else 'SALDO DEVERIA ESTAR NEGATIVO'
                    ok(t[0] == tit and trecho in t[1] and t[2] and t[3], f'{nome_}: {t}')
                    if FOTOS: await pg.screenshot(path=f'{FOTOS}/z_{nome}_{i:02d}.png')
                ok(not pg.erros, f'{nome_}: sem erro {pg.erros[:1]}'); await c.close()
            for k in range(0, len(CASOS), 2): await asyncio.gather(*[caso(k + j, *x) for j, x in enumerate(CASOS[k:k + 2])])
            await b.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv.terminate()
print('FESTA OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
