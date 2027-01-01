"""Parcelas faladas por extenso não são perguntadas de novo, e o botão Falar tem o tamanho do Lançar."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PORTA = 8906; falhas = []; FOTOS = os.environ.get('FOTOS')
def ok(c, t):
    print(('  ok   ' if c else '  FALHA ') + t)
    if not c: falhas.append(t)
PREP = """()=>{window.__simulador=true;state.settings.cards=[{nome:'Mercado Pago',fecha:10,vence:17},{nome:'Nubank',fecha:5,vence:12}];
window.__p=[];window.__s=[];escolherNaFolha=async t=>{__p.push(t);return 1};confirmarRepetido=async()=>true;saveTx=async p=>{__s.push({v:p.value,n:p.installments,c:p.cardName,d:p.description,t:p.paymentMethod});return {id:'x',...p,date:'2027-01-01',type:'expense'}};_launchTab='text';navigate('launch')}"""
# frase, parcelas, valor, pergunta?
FRASES = [('Gastei 89 no Mercado Livre paguei no cartão de crédito do Mercado pago em três vezes', 3, 89, 0), ('Tênis de 300 no Nubank em 3x', 3, 300, 0), ('Comprei um sofá de 2400 no Nubank em vinte e quatro vezes', 24, 2400, 0),
 ('Gastei 500 no Nubank parcelado em dez vezes', 10, 500, 0), ('Gastei 120 no Nubank em duas parcelas', 2, 120, 0), ('Gastei 90 no Nubank em doze vezes sem juros', 12, 90, 0), ('Gastei 90 no Nubank à vista', 1, 90, 0), ('Gastei 90 no Nubank em uma vez', 1, 90, 0),
 ('Gastei três mil no Nubank em seis vezes', 6, 3000, 0), ('Gastei 89 no mercado no Nubank', 1, 89, 1)]
async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            b = await B.launch()
            for w, h in ((390, 844), (320, 568), (1280, 800)):
                print(nome, w); c = await b.new_context(viewport={'width': w, 'height': h}, timezone_id='America/Maceio', locale='pt-BR', service_workers='block'); pg = await c.new_page(); erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
                await pg.add_init_script("try{const d=new Date();localStorage.setItem('ff_festa',d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')+'|3|0|*')}catch(e){}"); await pg.goto(f'http://127.0.0.1:{PORTA}/app/?demo=1&limpo=1'); await pg.wait_for_function("typeof state!=='undefined'&&document.querySelector('#content')?.innerText.length>50"); await pg.wait_for_timeout(900)
                await pg.evaluate(PREP); await pg.wait_for_selector('#voiceBtn')
                m = await pg.evaluate("(()=>{const a=document.querySelector('#vozLinha .btn-primary').getBoundingClientRect(),v=document.getElementById('voiceBtn').getBoundingClientRect(),f=document.getElementById('voiceBtn');return [a.width,v.width,a.height,v.height,a.top,v.top,f.scrollWidth<=f.clientWidth,document.documentElement.scrollWidth<=innerWidth]})()")
                ok(abs(m[0]-m[1]) < 1 and abs(m[2]-m[3]) < 1 and abs(m[4]-m[5]) < 1 and m[6] and m[7], f'Falar e Lançar do mesmo tamanho {[round(x) for x in m[:4]]}')
                await pg.fill('#cmdInput', FRASES[0][0]); ok(await pg.evaluate("[quickCard.value,quickInstallments.value].join()") == 'Mercado Pago,3', 'a caixa já mostra Mercado Pago em 3x')
                if FOTOS: await pg.screenshot(path=f'{FOTOS}/falar-{nome}-{w}.png')
                await pg.evaluate("pintarVoz(true)"); ok('Toque para parar' in await pg.inner_text('#voiceBtn'), 'gravando, o botão vira parar'); g = await pg.evaluate("[voiceBtn.getBoundingClientRect().width,vozLinha.clientWidth]"); ok(g[0] > g[1]*.97, 'e ocupa a linha inteira');
                if FOTOS and w == 390: await pg.screenshot(path=f'{FOTOS}/gravando-{nome}.png')
                await pg.evaluate("pintarVoz(false)")
                for f, n, v, q in FRASES:
                    await pg.evaluate("__p.length=0;__s.length=0;state.lastResult=null;_launchTab='text';render()"); await pg.fill('#cmdInput', f); await pg.click('#vozLinha .btn-primary'); await pg.wait_for_function('__s.length===1&&!state.processing'); r = await pg.evaluate('[__s[0],__p]')
                    ok(r[0]['n'] == n and abs(r[0]['v']-v) < .01 and len(r[1]) == q and r[0]['t'] == 'crédito', f'{f}: {n}x, {v}, perguntas {q}' + ('' if r[0]['n'] == n and len(r[1]) == q and r[0]['v'] == v else f' -> {r}'))
                await pg.evaluate("__p.length=0;__s.length=0;state.lastResult=null;_launchTab='text';render()"); await pg.fill('#cmdInput', 'Gastei 200 no cartão'); await pg.select_option('#quickCard', 'Nubank'); await pg.select_option('#quickInstallments', '5'); await pg.click('#vozLinha .btn-primary'); await pg.wait_for_function('__s.length===1&&!state.processing'); r = await pg.evaluate('[__s[0],__p]')
                ok(r[0]['n'] == 5 and r[0]['c'] == 'Nubank' and not r[1], f'o que foi escolhido na caixa vale, sem perguntar de novo {r}')
                ok(await pg.evaluate("parcelasFaladas('Fui duas vezes ao mercado e gastei 50')") == 'Fui duas vezes ao mercado e gastei 50', 'duas vezes ao mercado não é parcela'); ok(not erros, f'sem erro na tela {erros[:1]}'); await c.close()
            await b.close()
s = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA), '--bind', '127.0.0.1'], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: s.terminate()
print('PARCELAS OK' if not falhas else f'{len(falhas)} FALHAS'); sys.exit(bool(falhas))
