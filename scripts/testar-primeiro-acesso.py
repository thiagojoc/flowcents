"""Primeiro acesso: tela de instalar por aparelho, código colado, boas-vindas, a casa
que se constrói e, principalmente, se o que a pessoa respondeu foi gravado certo."""
import asyncio, os, sys, time, subprocess
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'testar-abertura.py'), encoding='utf-8').read().split('async def rodar()')[0].replace('PORTA = 8821', 'PORTA = 8863')
_f = os.path.abspath(__file__); sys.argv = sys.argv[:1]; exec(_src)
RAIZ = os.path.dirname(os.path.dirname(_f)); FOTOS = os.environ.get('FOTOS'); MSG = "export const isSupported=async()=>false;export const getMessaging=()=>({});export const getToken=async()=>'';export const onMessage=()=>{};"
UA = {'ios': 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1',
      'android': 'Mozilla/5.0 (Linux; Android 14; SM-A155M) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Mobile Safari/537.36',
      'insta': 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 Instagram 360.0.0.0',
      'chromeios': 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/130.0 Mobile/15E148 Safari/604.1'}
async def nova(br, dia='2027-01-20T10:00', ua=None, logado=True, w=390, h=844, prep='', videos=True, q='', dados=None):
    b = Banco(.02); b.d = {'users/u1': {'casaId': 'c1', 'pessoa': 'patroa'}, 'casas/c1': {'plano': 'individual', 'membros': ['u1'], 'licenca': 'L1', 'fixedExpenses': [], 'cards': [], 'paidFixed': {}, 'budgets': {}, 'comprovantesIndex': {}}}
    if dados: b.d['casas/c1'].update(dados)
    if not logado:
        b.user = None
        if not ua: prep = "try{localStorage.setItem('ff_inst_pulou','1')}catch(e){}" + prep
    c = await br.new_context(viewport={'width': w, 'height': h}, has_touch=True, service_workers='block', timezone_id='America/Maceio', locale='pt-BR', **({'user_agent': ua} if ua else {}))
    async def rota(r):
        u = r.request.url; await r.fulfill(content_type='text/javascript', body=APP if 'firebase-app.js' in u else AUTH if 'firebase-auth.js' in u else FS if 'firebase-firestore.js' in u else MSG)
    await c.route('https://www.gstatic.com/**', rota); await c.route('**/festa/*.mp4*', lambda r: asyncio.ensure_future(r.abort())); await c.expose_function('__srv', b)
    if not videos: await c.route('**/casa/*.mp4*', lambda r: asyncio.ensure_future(r.abort()))
    pg = await c.new_page(); pg.erros = []; pg.b = b; pg.on('pageerror', lambda e: pg.erros.append(str(e))); pg.on('dialog', lambda d: (pg.erros.append('alerta: ' + d.message), asyncio.ensure_future(d.dismiss())))
    await pg.add_init_script("{const D=Date,z=D.now(),a=new D('%s:00-03:00').getTime();window.Date=class extends D{constructor(...x){x.length?super(...x):super(a+D.now()-z)}static now(){return a+D.now()-z}}}" % dia)
    await pg.add_init_script("try{const d=new Date();localStorage.setItem('ff_festa',d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')+'|3|0|*')}catch(e){}" + prep)
    await pg.goto(f'http://localhost:{PORTA}/app/' + q); return c, pg
async def foto(pg, n):
    if FOTOS: await pg.screenshot(path=f'{FOTOS}/pa_{n}.png')
quadro = lambda pg: pg.evaluate("Math.round(document.querySelector('#cfgCasa video').currentTime*24+.5)")
async def ate(pg, q, t=25000):
    try: await pg.wait_for_function("q=>Math.abs(document.querySelector('#cfgCasa video').currentTime*24+.5-q)<.6&&document.querySelector('#cfgCasa video').paused", arg=q, timeout=t)
    except Exception: pass
    return await quadro(pg)
async def toca(pg, txt): await pg.locator('#cfgCasa,#telaInst,#login-screen:visible').last.get_by_role('button', name=txt, exact=True).tap()
async def campo(pg, sel, v): await pg.fill(f'#cfgCasa {sel}', ''); await pg.locator(f'#cfgCasa {sel}').press_sequentially(v)
toca_t = lambda pg, t: pg.locator('#tutorial').get_by_role('button', name=t, exact=True).tap()
async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            print(nome); br = await B.launch()
            # 1. tela de instalar
            for k, titulo, tem in (('ios', 'Primeiro, coloque', 'Adicionar à Tela de Início'), ('android', 'Primeiro, coloque', 'três pontinhos'), ('insta', 'Abra no navegador', 'Abrir no Safari'), ('chromeios', 'Abra no Safari', 'só funciona pelo')):
                c, pg = await nova(br, ua=UA[k], logado=False, h=664); await pg.wait_for_selector('#telaInst', timeout=9000); await pg.wait_for_timeout(700); t = await pg.inner_text('#telaInst'); ok(titulo in t and tem in t and 'Não consegui instalar' in t, f'instalar, {k}'); await foto(pg, f'{nome}_inst_{k}')
                ok(await pg.evaluate("(()=>{const c=document.querySelector('#telaInst .cp');return c.scrollHeight-c.clientHeight})()") <= 0, 'cabe sem rolar')
                if k == 'ios':
                    await toca(pg, 'Já instalei'); ok('pelo ícone' in await pg.inner_text('#telaInst'), 'já instalei: manda abrir pelo ícone'); await toca(pg, 'Continuar por aqui')
                    ok(await pg.locator('#telaInst').count() == 0 and await pg.locator('#loginCard').is_visible(), 'saída leva ao login'); await pg.reload(); await pg.wait_for_selector('#loginCard', state='visible'); await pg.wait_for_timeout(400); ok(await pg.locator('#telaInst').count() == 0, 'quem pulou não é barrado de novo')
                if k == 'android':
                    await pg.evaluate("(()=>{const e=new Event('beforeinstallprompt');e.prompt=()=>{window.__p=1};e.userChoice=Promise.resolve({outcome:'accepted'});window.dispatchEvent(e)})()"); await toca(pg, 'Instalar o FlowCents'); await pg.wait_for_timeout(200); ok(await pg.evaluate("window.__p") == 1 and 'pelo ícone' in await pg.inner_text('#telaInst'), 'Android: um botão instala')
                ok(not pg.erros, f'sem erro {pg.erros[:1]}'); await c.close()
            c, pg = await nova(br, logado=False, w=1280, h=800); await pg.wait_for_selector('#loginCard', state='visible'); await pg.wait_for_timeout(500); ok(await pg.evaluate("(()=>{Object.defineProperty(navigator,'userAgent',{configurable:true,get:()=>'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130'});localStorage.removeItem('ff_inst_pulou');telaInstalar();return document.querySelectorAll('#telaInst').length})()") == 0, 'computador não vê a tela de instalar'); await c.close()
            c, pg = await nova(br, ua=UA['ios'], logado=False, prep="Object.defineProperty(navigator,'standalone',{get:()=>true});"); await pg.wait_for_selector('#loginCard', state='visible'); await pg.wait_for_timeout(500); ok(await pg.locator('#telaInst').count() == 0, 'app instalado não vê a tela de instalar'); await c.close()
            c, pg = await nova(br, ua=UA['ios'], logado=False, q='?convite=AB3CD4EFG'); await pg.wait_for_selector('#telaInst'); ok('AB3CD4EFG' in await pg.inner_text('#telaInst'), 'convite: o código aparece para levar ao app instalado'); await toca(pg, 'Não consegui instalar'); ok(await pg.evaluate("document.getElementById('loginCodigo').value+document.querySelectorAll('#loginCodigoWrap .cxCod i').length") == 'AB3CD4EFG9', 'convite: 9 quadradinhos preenchidos'); await c.close()
            # 2. código
            c, pg = await nova(br, logado=False); await pg.wait_for_selector('#loginCard', state='visible'); await toca(pg, 'Criar conta'); await toca(pg, 'Continuar'); await pg.wait_for_timeout(300)
            v = await pg.evaluate("()=>[...document.querySelectorAll('#cfgCasa .falta,#login-screen .falta')].map(e=>{const i=e.matches('input,select')?e:e.querySelector('input,select');return i.id||i.dataset.c||i.dataset.k||i.dataset.a})"); ok(v == ['loginEmail', 'loginPassword'], f'cadastro vazio: e-mail e senha vermelhos {v}'); await foto(pg, f'{nome}_login'); await pg.fill('#loginEmail', 'novo@casa.com'); await pg.fill('#loginPassword', 'segredo1'); await toca(pg, 'Continuar'); await pg.wait_for_timeout(700)
            cod = lambda: pg.evaluate("document.getElementById('loginCodigo').value+'|'+[...document.querySelectorAll('#loginCodigoWrap .cxCod i')].map(x=>x.textContent).join('')")
            await pg.evaluate("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{readText:async()=>'  fc7k-2m9q xh4t \\n'}})"); await toca(pg, 'Colar o código'); await pg.wait_for_timeout(200); ok(await cod() == 'FC7K2M9QXH4T|FC7K2M9QXH4T', f'botão Colar limpa espaço, traço e minúscula {await cod()}'); await foto(pg, f'{nome}_codigo')
            await pg.fill('#loginCodigo', ''); await pg.locator('#loginCodigo').press_sequentially('fc-12 ab'); ok(await cod() == 'FC12AB|FC12AB', f'digitando também {await cod()}'); await pg.locator('#loginCodigo').press('Backspace'); ok(await cod() == 'FC12A|FC12A', 'apagar funciona')
            await pg.evaluate("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{readText:async()=>{throw 1}}})"); await toca(pg, 'Colar o código'); await pg.wait_for_timeout(200); ok('Segure o dedo' in await pg.inner_text('#loginCodigoWrap'), 'sem permissão, explica como colar')
            await toca(pg, 'Continuar'); ok(await pg.locator('#loginNome').is_visible(), 'segue para o nome'); ok(not pg.erros, f'sem erro {pg.erros[:1]}'); await c.close()
            # 3. do vídeo à casa, com respostas de verdade
            c, pg = await nova(br); await pg.wait_for_selector('#ffBoas', timeout=15000); await pg.wait_for_timeout(1900); ok('Boas-vindas ao FlowCents, Ana.' in await pg.inner_text('#ffBoas'), 'vídeo chama pelo nome'); await foto(pg, f'{nome}_boas')
            await pg.wait_for_selector('#cfgCasa', timeout=14000); await pg.wait_for_timeout(1700); ok(await pg.locator('#ffBoas').count() == 0, 'o vídeo sai sozinho e a casa entra'); ok(await quadro(pg) == 1, 'terreno parado, nada se move antes da hora'); await foto(pg, f'{nome}_0')
            await toca(pg, 'Começar'); await toca(pg, 'Aluguel'); ok(await ate(pg, 29) == 29, 'uma conta: um terço da parede'); await toca(pg, 'Aluguel'); ok(await ate(pg, 1) <= 2, 'desmarcou: desmonta')   # o Safari pode parar um quadro (1/24 s) antes
            await toca(pg, 'Aluguel'); await toca(pg, 'Continuar'); ok('Falta o valor' in await pg.inner_text('body') and await pg.evaluate("_cfg.passo") == 1, 'não avança com conta sem valor')
            verm = "()=>[...document.querySelectorAll('#cfgCasa .falta,#login-screen .falta')].map(e=>{const i=e.matches('input,select')?e:e.querySelector('input,select');return i.id||i.dataset.c||i.dataset.k||i.dataset.a})"; v = await pg.evaluate(verm); ok(v == ['Aluguel|valor', 'Aluguel|dia'], f'os dois campos que faltam ficam vermelhos {v}'); await foto(pg, f'{nome}_falta')
            ok('Falta o valor: Aluguel' in await pg.inner_text('#cfgCasa') and await pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), 'o aviso aparece embaixo do campo e cabe na tela')
            await campo(pg, '[data-c="Aluguel|valor"]', '95000'); await campo(pg, '[data-c="Aluguel|dia"]', '5'); ok(await pg.locator('#cfgCasa [data-paga="Aluguel"]').is_visible(), 'venceu dia 5, hoje é 20: pergunta se já pagou'); await pg.check('#cfgCasa [data-c="Aluguel|paga"]')
            await toca(pg, 'Energia'); await campo(pg, '[data-c="Energia|valor"]', '18990'); await campo(pg, '[data-c="Energia|dia"]', '25'); ok(not await pg.locator('#cfgCasa [data-paga="Energia"]').is_visible(), 'vence dia 25: não pergunta'); ok(await pg.input_value('#cfgCasa [data-c="Aluguel|valor"]') == '950,00' and await pg.is_checked('#cfgCasa [data-c="Aluguel|paga"]'), 'o que já foi digitado continua'); await foto(pg, f'{nome}_1')
            await pg.fill('#cfgOutra', "Jardineiro d'Ávila"); await pg.click('#cfgCasa .ou button'); await campo(pg, '''[data-c="Jardineiro d'Ávila|valor"]''', '10000'); await campo(pg, '''[data-c="Jardineiro d'Ávila|dia"]''', '28')
            # fechar o app no meio não perde nada
            await pg.reload(); await pg.wait_for_selector('#cfgCasa', timeout=15000); await pg.wait_for_timeout(600); ok(await pg.input_value('#cfgCasa [data-c="Energia|valor"]') == '189,90', 'fechou o app no meio: volta de onde parou')
            await toca(pg, 'Continuar'); await toca(pg, 'Nubank'); await campo(pg, '[data-k="Nubank|fecha"]', '10'); await campo(pg, '[data-k="Nubank|vence"]', '17'); ok(await ate(pg, 111) == 111, 'cartão: laje no lugar'); await foto(pg, f'{nome}_2'); await toca(pg, 'Continuar')
            await toca(pg, 'Netflix'); await campo(pg, '[data-a="Netflix|valor"]', '4490'); await campo(pg, '[data-a="Netflix|dia"]', '12'); await toca(pg, 'Spotify'); await campo(pg, '[data-a="Spotify|valor"]', '2390'); await campo(pg, '[data-a="Spotify|dia"]', '27'); await pg.select_option('#cfgCasa [data-a="Spotify|cartao"]', ''); await foto(pg, f'{nome}_3'); await toca(pg, 'Continuar')
            ok('Por que perguntamos?' in await pg.inner_text('#cfgCasa') and 'lance tudo o que entrar' in await pg.inner_text('#cfgCasa'), 'saldo: explica o porquê'); ok('quanto entrou' not in (await pg.inner_text('#cfgCasa')).lower() and await pg.locator('#cfgCasa').get_by_role('button', name='Agora não', exact=True).count() == 1, 'não pergunta mais quanto entrou'); await pg.check('#cfgNeg'); await pg.uncheck('#cfgNeg')
            await pg.locator('#cfgSaldo').press_sequentially('265000'); await foto(pg, f'{nome}_4'); await toca(pg, 'Continuar'); await pg.wait_for_function("_cfg.passo===5", timeout=8000); await ate(pg, 325, 14000); await pg.wait_for_timeout(2300); await foto(pg, f'{nome}_5')
            fim = await pg.inner_text('#cfgSobra'); casa = pg.b.d['casas/c1']
            await toca(pg, 'Ver minha casa'); await pg.wait_for_timeout(900); ok(await pg.locator('#cfgCasa,.cfgSai').count() == 0, 'fecha e mostra o início'); home = await pg.evaluate("document.querySelector('[data-sobra=contas]').innerText"); ok(fim.replace('\\xa0', ' ') in home.replace('\\xa0', ' '), f'número do fim é o mesmo do início: {fim} / {home[:40]!r}'); ok('2.650,00' in await pg.inner_text('.card-hero .big-num'), 'o saldo do Início é o que a pessoa informou, com o aluguel já pago'); await pg.wait_for_selector('#tutorial', timeout=5000); ok(True, 'tutorial abre sozinho no primeiro acesso'); await foto(pg, f'{nome}_6'); await toca_t(pg, 'Pular'); ok(await pg.locator('#tutorial').count() == 0, 'e dá para pular')
            d = await pg.evaluate("({f:state.settings.fixedExpenses.map(f=>[f.name,f.amount,f.dueDay,f.category,!!f.fatura]),k:state.settings.cards.map(c=>[c.nome,c.fechamento,c.vencimento]),a:state.settings.assinaturas.map(a=>[a.nome,a.valor,a.cartao,a.dia]),t:state.transactions.map(t=>[t.description,t.value,t.type,t.category,t.date]),ids:new Set(state.transactions.map(t=>t.id)).size,p:getPaidFixed().map(i=>(state.settings.fixedExpenses.find(f=>f.id===i)||{}).name)})")
            f = {x[0].replace('&#39;', "'").replace('’', "'"): x for x in d['f']}; print('     nomes', [x[0] for x in d['f']]); ok(f['Aluguel'][1:4] == [950, 5, 'moradia'] and f['Energia'][1:3] == [189.9, 25] and f["Jardineiro d'Ávila"][1:3] == [100, 28] and f['Spotify'][1:4] == [23.9, 27, 'assinaturas'], f'contas gravadas certas {sorted(f)}'); ok(d['p'] == ['Aluguel'], f'só a que a pessoa disse que pagou está paga {d["p"]}')
            ok(d['k'] == [['Nubank', 10, 17]] and d['a'] == [['Netflix', 44.9, 'Nubank', 12]], f'cartão e assinatura no cartão {d["k"]} {d["a"]}')
            t = sorted(d['t']); ok(t == [['Netflix', 44.9, 'expense', 'assinaturas', '2027-01-12'], ['Saldo inicial', 3600, 'income', 'outros', '2027-01-20']] and d['ids'] == 2, f'lançamentos certos e sem repetir {t}')
            await pg.wait_for_timeout(1500); casa = pg.b.d['casas/c1']; ok(len([x for x in casa['fixedExpenses'] if not x.get('fatura')]) == 4 and casa.get('assinaturas') and casa.get('cards'), 'tudo chegou na nuvem')
            await pg.reload(); await pg.wait_for_function(VISTO, timeout=30000, polling=50); await pg.wait_for_timeout(2500); ok(await pg.locator('#cfgCasa,#ffBoas').count() == 0, 'não aparece de novo'); ok(len(await pg.evaluate("state.transactions")) == 2, 'nada duplicou ao reabrir'); ok(not pg.erros, f'sem erro {pg.erros[:2]}'); await c.close()
            # 4. pulando tudo, tela pequena, sem os vídeos (internet ruim)
            for w, h in ((360, 560), (390, 664)):
                c, pg = await nova(br, w=w, h=h, videos=False); await pg.wait_for_selector('#ffBoas', timeout=15000); await pg.wait_for_timeout(300); await pg.click('#ffBoas'); await pg.wait_for_selector('#cfgCasa', timeout=8000); await pg.wait_for_timeout(1500); ok(await pg.evaluate("(()=>{const c=document.querySelector('#cfgCasa .cp'),i=document.querySelector('#cfgCasa img');return c.scrollHeight<=c.clientHeight&&i.complete&&i.naturalWidth>0})()"), f'{w}x{h}: abertura cabe sem rolar e a foto do terreno aparece'); await foto(pg, f'{nome}_p{h}')
                for b in ('Começar', 'Agora não', 'Não uso', 'Não tenho', 'Agora não'): await toca(pg, b); await pg.wait_for_timeout(450)
                ok('uma conta de cada vez' in await pg.inner_text('#cfgCasa') and 'etapa4' in await pg.get_attribute('#cfgCasa img', 'src'), 'dá para pular tudo, e a casa fica completa'); await toca(pg, 'Ver minha casa'); await pg.wait_for_timeout(700); ok(await pg.evaluate("state.settings.fixedExpenses.length+state.transactions.length") == 0, 'pulou tudo: nada inventado'); ok(not pg.erros, f'sem erro {pg.erros[:2]}'); await c.close()
            # 5. casa que já tem movimento não vê nada disso
            c, pg = await nova(br, dados={'cards': [{'nome': 'Inter', 'fechamento': 5, 'vencimento': 12}]}); await pg.wait_for_function(VISTO, timeout=30000, polling=50); await pg.wait_for_timeout(2500); ok(await pg.locator('#cfgCasa,#ffBoas').count() == 0, 'casa com cartão cadastrado não passa pelo primeiro acesso')
            # 6. triângulo da foto
            ok(await pg.locator('#semFoto').is_visible(), 'sem foto: triângulo de alerta'); await foto(pg, f'{nome}_foto'); await pg.evaluate("localStorage.setItem('ff_avatar','data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7');render()"); ok(await pg.locator('#semFoto').count() == 0, 'com foto: some'); ok(not pg.erros, f'sem erro {pg.erros[:2]}'); await c.close()
            await br.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv.terminate()
print('PRIMEIRO ACESSO OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
