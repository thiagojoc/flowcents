"""Convite para ligar os avisos: aparece ao cadastrar conta, diz datas certas,
só fala 'Combinado' se o aparelho ficou registrado, e não insiste demais."""
import asyncio, os, sys, time, subprocess
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'testar-abertura.py'), encoding='utf-8').read().split('async def rodar()')[0].replace('PORTA = 8821', 'PORTA = 8841')
_f = os.path.abspath(__file__); sys.argv = sys.argv[:1]; exec(_src)
RAIZ = os.path.dirname(os.path.dirname(_f)); FOTOS = os.environ.get('FOTOS')
IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1'
MSG = "export const isSupported=async()=>true;export const getMessaging=()=>({});export const getToken=async()=>{if(window.__semToken)throw new Error('rede');return 'tok-novo'};export const onMessage=()=>{window.__ouvintes=(window.__ouvintes||0)+1};"
def notif(perm, resp): return "(()=>{let p='%s';window.__pedidos=0;const N=function(){};Object.defineProperty(N,'permission',{get:()=>p});N.requestPermission=async()=>{window.__pedidos++;p='%s';return p};window.Notification=N;const sw={register:async()=>({}),ready:new Promise(()=>{}),addEventListener(){},controller:{}};Object.defineProperty(navigator,'serviceWorker',{value:sw,configurable:true})})()" % (perm, resp)
async def nova(br, dia, perm='default', resp='granted', ua=None, contas=None, prep='', w=390, h=844, demo=False):
    b = Banco(.03); semente(b); b.d['casas/c1']['fixedExpenses'] = contas or [conta('z', 'Aluguel', 15)]; b.d['casas/c1']['cards'] = []; b.d['casas/c1']['comprovantesIndex'] = {}; b.d['casas/c1/meses/' + MES] = {'itens': {}}
    c = await br.new_context(viewport={'width': w, 'height': h}, service_workers='block', timezone_id='America/Maceio', **({'user_agent': ua} if ua else {}))
    async def rota(r):
        u = r.request.url; await r.fulfill(content_type='text/javascript', body=APP if 'firebase-app.js' in u else AUTH if 'firebase-auth.js' in u else FS if 'firebase-firestore.js' in u else MSG)
    await c.route('https://www.gstatic.com/**', rota); await c.route('**/festa/*.mp4*', lambda r: asyncio.ensure_future(r.abort())); await c.expose_function('__srv', b)
    pg = await c.new_page(); pg.erros = []; pg.b = b; pg.on('pageerror', lambda e: pg.erros.append(str(e))); pg.on('dialog', lambda d: (pg.erros.append('alerta: ' + d.message), asyncio.ensure_future(d.dismiss())))
    await pg.add_init_script("{const D=Date,z=D.now(),a=new D('%s:00-03:00').getTime();window.Date=class extends D{constructor(...x){x.length?super(...x):super(a+D.now()-z)}static now(){return a+D.now()-z}}}" % dia)
    await pg.add_init_script(notif(perm, resp)); await pg.add_init_script("try{const d=new Date();localStorage.setItem('ff_festa',d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')+'|3|0|*')}catch(e){}" + prep)
    await pg.goto(f'http://localhost:{PORTA}/app/' + ('?demo=1&limpo=1' if demo else '')); await pg.wait_for_function(VISTO, timeout=30000, polling=50); await pg.wait_for_timeout(1200); return c, pg
async def cadastra(pg, nome, dia, quando='sempre'):
    await pg.evaluate("abrirFinancas('contas')"); await pg.wait_for_timeout(300)
    await pg.evaluate("([n,d])=>{const s=(i,v)=>{document.getElementById(i).value=v};s('fName',n);s('fAmount','900,00');s('fDay',d);addFixed()}", [nome, str(dia)])
    await pg.wait_for_selector('#folhaEscolha', timeout=5000); await pg.click('#folhaEscolha button[data-i="%d"]' % {'sempre': 0, 'uma': 2}[quando]); await pg.wait_for_timeout(500)
folha = lambda pg: pg.evaluate("(()=>{const f=document.getElementById('folhaAviso');return f?f.innerText:''})()")
def conta(i, n, d, **k): return {'id': i, 'name': n, 'amount': 100, 'dueDay': d, 'category': 'moradia', 'active': True, 'desde': '2026-01', **k}
async def foto(pg, n):
    if FOTOS: await pg.wait_for_timeout(500); await pg.screenshot(path=f'{FOTOS}/cv_{n}.png')
async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            print(nome); br = await B.launch()
            c, pg = await nova(br, '2027-01-10T10:00'); await cadastra(pg, 'Escola <b>x</b>', 28); t = await folha(pg)
            ok('Quer que eu te avise' in t and 'vence dia 28. Eu te aviso no dia 27' in t and '<b>' not in t, f'convite com as datas certas {t[:150]!r}'); await foto(pg, f'{nome}_1convite')
            ok(await pg.evaluate("window.__pedidos") == 0, 'o pedido do celular só vem depois do toque')
            await pg.click('#folhaAviso [data-b="1"]'); await pg.wait_for_timeout(1800); t = await folha(pg); ok('Combinado!' in t and 'chega no dia 27' in t, f'aceitou {t!r}'); await foto(pg, f'{nome}_2combinado')
            ok(pg.b.d['users/u1'].get('fcmTokens') == ['tok-novo'], 'aparelho registrado de verdade na nuvem'); ok(any(x['name'].startswith('Escola') for x in pg.b.d['casas/c1']['fixedExpenses']), 'a conta foi salva')
            await pg.click('#folhaAviso [data-b="1"]'); await cadastra(pg, 'Luz', 20); ok(await folha(pg) == '', 'quem já ligou não é convidado de novo'); await pg.evaluate("setupPushNotifications()"); ok(await pg.evaluate("window.__ouvintes") == 1, 'não registra duas vezes'); ok(not pg.erros, f'sem erro {pg.erros[:1]}'); await c.close()
            c, pg = await nova(br, '2027-01-10T10:00', prep="window.__semToken=1"); await cadastra(pg, 'Escola', 28); await pg.click('#folhaAviso [data-b="1"]'); await pg.wait_for_timeout(1500); t = await folha(pg); ok('ainda não terminou' in t and 'Combinado' not in t, 'não diz Combinado se o registro falhou'); await c.close()
            c, pg = await nova(br, '2027-01-10T10:00', resp='denied'); await cadastra(pg, 'Escola', 28); await pg.click('#folhaAviso [data-b="1"]'); await pg.wait_for_timeout(700); ok(await folha(pg) == '' and 'Mais > Ajustes' in await pg.inner_text('body'), 'recusou: some e diz onde ligar'); await cadastra(pg, 'Luz', 20); ok(await folha(pg) == '', 'e não insiste'); await c.close()
            c, pg = await nova(br, '2027-01-10T10:00'); await cadastra(pg, 'Escola', 28); await pg.click('#folhaAviso [data-b="2"]'); await cadastra(pg, 'Luz', 20); ok(await folha(pg) == '', 'agora não: não repete na conta seguinte')
            v = []
            for _ in range(4): v.append(await pg.evaluate("(()=>{const x=localStorage.getItem('ff_convite_aviso').split('|');localStorage.setItem('ff_convite_aviso',x[0]+'|'+(Date.now()-8*86400000));return convidarAviso(state.settings.fixedExpenses[0])})()"))
            ok(v == [True, True, False, False], f'no máximo 3 convites, um por semana {v}'); await c.close()
            for dia, d, quando, quer in (('2027-01-10T10:00', 11, 'sempre', 'vence dia 11. Eu te aviso nesse dia, às 8h'), ('2027-01-10T07:00', 11, 'sempre', 'Eu te aviso no dia 10 e'), ('2027-01-10T10:00', 10, 'sempre', 'vence hoje. Das próximas vezes'), ('2027-01-31T10:00', 1, 'sempre', 'vence dia 1/02. Eu te aviso nesse dia'), ('2027-01-10T10:00', 5, 'sempre', 'vence dia 5/02. Eu te aviso no dia 4/02 e'), ('2027-02-10T10:00', 31, 'sempre', 'vence dia 28. Eu te aviso no dia 27'), ('2026-12-30T10:00', 1, 'sempre', 'vence dia 1/01. Eu te aviso no dia 31 e'), ('2027-01-10T10:00', 5, 'uma', None)):
                c, pg = await nova(br, dia); await cadastra(pg, 'Escola', d, quando); t = await folha(pg); ok(quer in t if quer else t == '', f'{dia}, vence {d}, {quando}: {t.splitlines()[2] if len(t.splitlines()) > 2 else t!r}'); ok(not pg.erros, f'sem erro {pg.erros[:1]}'); await c.close()
            c, pg = await nova(br, '2027-01-10T10:00', ua=IPHONE); await cadastra(pg, 'Escola', 28); await pg.click('#folhaAviso [data-b="1"]'); t = await folha(pg); ok('Adicionar à Tela de Início' in t and await pg.evaluate("window.__pedidos") == 0, 'iPhone fora da tela de início: ensina a instalar'); await foto(pg, f'{nome}_3iphone'); await c.close()
            tres = [conta('a', 'Luz', 10), conta('b', 'Agua', 10), conta('d', 'Net', 25)]
            c, pg = await nova(br, '2027-01-10T10:00', contas=tres); t = await pg.evaluate("(document.getElementById('cartaoAviso')||{}).innerText||''"); ok('2 contas vencem hoje' in t, f'cartão no início {t!r}'); await foto(pg, f'{nome}_4inicio')
            await pg.click('#cartaoAviso button >> nth=0'); await pg.wait_for_timeout(1500); ok('Combinado!' in await folha(pg), 'Ligar pelo cartão funciona'); await pg.click('#folhaAviso [data-b="1"]'); ok(await pg.locator('#cartaoAviso').count() == 0, 'e o cartão some'); await c.close()
            c, pg = await nova(br, '2027-01-10T10:00', contas=tres); await pg.click('#cartaoAviso button >> nth=1'); ok(await pg.locator('#cartaoAviso').count() == 0, 'dispensar esconde o cartão'); await c.close()
            c, pg = await nova(br, '2027-01-10T10:00', contas=[conta('d', 'Net', 25)]); ok(await pg.locator('#cartaoAviso').count() == 0, 'sem conta perto de vencer, sem cartão'); await c.close()
            c, pg = await nova(br, '2027-01-10T10:00', perm='granted', contas=tres); ok(await pg.locator('#cartaoAviso').count() == 0, 'avisos ligados, sem cartão'); await c.close()
            c, pg = await nova(br, '2027-01-10T10:00', perm='denied', contas=tres); await pg.click('#cartaoAviso button >> nth=0'); ok('bloqueando' in await folha(pg), 'bloqueado: ensina a liberar'); await c.close()
            c, pg = await nova(br, '2027-01-10T10:00', w=320, h=568); await cadastra(pg, 'Mensalidade da escola do Nicolas e do Thomas', 28); r = await pg.evaluate("(()=>{const f=document.querySelector('#folhaAviso>div'),b=f.querySelector('[data-b=\"2\"]').getBoundingClientRect();f.scrollTop=9999;const b2=f.querySelector('[data-b=\"2\"]').getBoundingClientRect();return [b2.bottom<=innerHeight,f.scrollWidth<=f.clientWidth]})()"); ok(r == [True, True], f'cabe no celular pequeno {r}'); await foto(pg, f'{nome}_5pequeno'); await c.close()
            c, pg = await nova(br, '2026-12-25T10:00', prep=";localStorage.removeItem('ff_festa')")
            try: await pg.wait_for_selector('.festa', timeout=12000); v = await pg.inner_text('.festa-txt')
            except Exception: v = ''
            ok('Hoje nasceu Jesus' in v, f'com login de verdade o Natal aparece {v!r}'); await c.close()
            c, pg = await nova(br, '2027-01-11T10:00', demo=True)
            await pg.evaluate("configurarCasa()"); await pg.wait_for_selector('#cfgCasa'); await pg.evaluate("cfgIr(1);cfgIr(1);cfgAlterna('conta','Energia')")
            cp = pg.locator('#cfgCasa [data-c="Energia|valor"]'); await cp.click(); await cp.press_sequentially('123456'); v = await cp.input_value()
            ok(v == '1.234,56' and 'R$' in await pg.locator('#cfgCasa label.input').inner_text(), f'primeiro acesso: valor da conta em reais enquanto digita {v!r}')
            await pg.evaluate("cfgAlterna('conta','Internet')"); ok(await cp.input_value() == '1.234,56' and await pg.evaluate("_cfgNum(_cfg.contas.Energia.valor)") == 1234.56, 'e o valor certo é guardado'); await pg.locator('#cfgCasa').screenshot(path='/tmp/cfg.png'); await c.close()
            c, pg = await nova(br, '2027-01-10T10:00', demo=True); await cadastra(pg, 'Escola', 28); ok('Quer que eu te avise' in await folha(pg), 'aparece na demonstração'); await pg.click('#folhaAviso [data-b="1"]'); await pg.wait_for_timeout(300); ok(await pg.evaluate("window.__pedidos") == 0 and 'demonstração' in await pg.inner_text('body'), 'e lá não pede permissão de verdade'); await c.close()
            await br.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv.terminate()
print('CONVITE OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
