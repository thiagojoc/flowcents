"""Orçamento vazio: triângulo no quadrado, aviso no sino, e some com o primeiro limite. Página do plano da meta."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PORTA = 8905; falhas = []; FOTOS = os.environ.get('FOTOS')
def ok(c, t):
    print(('  ok   ' if c else '  FALHA ') + t)
    if not c: falhas.append(t)
CASA = "([n,eu])=>{window.__simulador=true;localStorage.removeItem('ff_notif_lidas');Object.assign(state.settings,{person:eu||'patrão',cards:[],fixedExpenses:[],budgets:{...DEFAULT_BUDGETS},semOrcamento:{}});state.transactions=Array.from({length:n},(_,i)=>({id:'m'+i,type:'expense',value:10+i,description:'x',date:todayStr(),person:'eu',category:'lazer',paymentMethod:'pix',timestamp:i+1,installments:1}));state.financa=null;navigate('planning');render()}"
async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            b = await B.launch()
            for w, h in ((390, 844), (320, 568), (1280, 800)):
                print(nome, w); c = await b.new_context(viewport={'width': w, 'height': h}, timezone_id='America/Maceio', locale='pt-BR', service_workers='block'); pg = await c.new_page(); erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
                await pg.add_init_script("try{const d=new Date();localStorage.setItem('ff_festa',d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')+'|3|0|*')}catch(e){}"); await pg.goto(f'http://127.0.0.1:{PORTA}/app/?demo=1&limpo=1'); await pg.wait_for_timeout(2500)
                sino = lambda: pg.evaluate("gerarNotificacoes().filter(n=>n.id.startsWith('orc_')).length"); tri = pg.locator('#content [data-faltaorc]')
                ok(await pg.evaluate('cobraOrcamento()') is False, 'demonstração não cobra')
                await pg.evaluate(CASA, [2]); await pg.wait_for_timeout(200); ok(await tri.count() == 0 and await sino() == 0, 'quem acabou de chegar não é cobrado')
                await pg.evaluate(CASA, [3]); await pg.wait_for_timeout(200); ok(await tri.count() == 1 and await sino() == 1, 'com três gastos e nenhum limite: triângulo e um aviso no sino')
                ok('Defina o primeiro limite' in await pg.inner_text('#content'), 'o quadrado diz o que falta')
                x = await pg.evaluate("(()=>{const t=document.querySelector('#content [data-faltaorc]').getBoundingClientRect(),b=document.querySelector('#content [data-faltaorc]').closest('button'),r=b.getBoundingClientRect();return [b.innerText.includes('Orçamento'),t.left>=r.left&&t.right<=r.right&&t.top>=r.top&&t.bottom<=r.bottom,document.documentElement.scrollWidth<=innerWidth]})()"); ok(x == [True, True, True], f'triângulo dentro do quadrado do Orçamento {x}')
                if FOTOS: await pg.screenshot(path=f'{FOTOS}/orc-quadrado-{nome}-{w}.png')
                await pg.evaluate('abrirPainelFinancas()'); await pg.wait_for_timeout(500); ok(await pg.locator('#painelMais [data-faltaorc]').count() == 1, 'e também no menu de Finanças')
                if FOTOS and w == 390: await pg.screenshot(path=f'{FOTOS}/orc-menu-{nome}.png')
                await pg.locator('#painelMais button', has_text='Orçamento').click(); await pg.wait_for_timeout(600); ok(await pg.locator('#dicaOrc').count() == 1, 'dentro, a dica de começar por uma')
                if FOTOS: await pg.screenshot(path=f'{FOTOS}/orc-dentro-{nome}-{w}.png')
                ok(await pg.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'a tela cabe')
                await pg.evaluate("navigate('dashboard');abrirNotificacoes()"); await pg.wait_for_timeout(300)
                if FOTOS and w != 1280: await pg.screenshot(path=f'{FOTOS}/orc-sino-{nome}-{w}.png')
                await pg.locator('#painelNotif').get_by_role('button', name='Definir').click(); await pg.wait_for_timeout(600); ok(await pg.evaluate("state.view+state.financa") == 'planningorcamento' and await pg.locator('#painelNotif').count() == 0, 'o botão do aviso abre o Orçamento'); ok(await pg.evaluate("notifLidas().has('orc_'+mesAtualReal())"), 'e o aviso fica lido no mês')
                await pg.evaluate("void definirLimite('lazer')"); await pg.wait_for_timeout(250); await pg.locator('#caixaValor input').first.press_sequentially('30000'); await pg.click('#caixaValorOk'); await pg.wait_for_timeout(300)
                ok(await pg.evaluate('state.settings.budgets.lazer') in (300, 30000) and await pg.locator('#dicaOrc').count() == 0 and await sino() == 0, 'primeiro limite: a dica e o aviso somem'); await pg.evaluate("state.financa=null;render()"); ok(await tri.count() == 0 and '1 limite definido' in await pg.inner_text('#content'), 'e o triângulo também')
                await pg.evaluate(CASA, [5]); await pg.evaluate("abrirFinancas('orcamento')"); await pg.get_by_role('button', name='Não quero usar limites').click(); await pg.wait_for_timeout(200); ok(await pg.evaluate('cobraOrcamento()') is False and await sino() == 0, 'quem não quer não é mais cobrado'); await pg.evaluate("state.settings.person='patroa';render()"); ok(await pg.evaluate('ehSolo()||cobraOrcamento()') is True, 'e a escolha de um não vale pelo outro')
                ok(await pg.evaluate("CAMPOS_CASA.includes('semOrcamento')&&'semOrcamento' in PADRAO_CASA"), 'a escolha vai para a conta'); ok(not erros, f'sem erro na tela {erros[:1]}')
                # página do plano
                erros.clear(); await pg.goto(f'http://127.0.0.1:{PORTA}/plano/?m=viagem'); await pg.wait_for_timeout(600); await pg.select_option('#ate', '12'); await pg.click('#f .ir'); await pg.wait_for_timeout(500)
                ok(await pg.inner_text('.gr b') == 'R$ 500' and 'Em 12 meses você junta R$ 6.000' in (await pg.inner_text('.gr')).replace('\xa0', ' ') or 'R$ 500' in (await pg.inner_text('.gr b')).replace('\xa0', ' '), 'viagem de 6.000 em 12 meses: 500')
                soma = await pg.evaluate("[...document.querySelectorAll('.qd button')].reduce((a,b)=>a+lerDinheiro(b.textContent),0)"); ok(soma == 600000, f'os quadrinhos somam 6.000 ({soma})')
                await pg.locator('.qd button').first.click(); await pg.reload(); await pg.wait_for_timeout(500); await pg.click('#f .ir'); await pg.wait_for_timeout(300); ok(True, 'recarregar não quebra')
                await pg.locator('#met button', has_text='Juntar R$ 5.000').click(); await pg.click('#f .ir'); await pg.wait_for_timeout(300); q = await pg.evaluate("[...document.querySelectorAll('.qd.d10 button')].map(b=>lerDinheiro(b.textContent)/100)"); ok(len(q) == 100 and sum(q) == 5000 and sum(q[:10]) == 500, 'quadro dos 5.000: 100 números, 500 por linha')
                await pg.locator('.qd button').nth(1).click(); ok('R$ 20 de R$ 5.000' in (await pg.inner_text('#pt')).replace('\xa0', ' '), 'riscar soma'); await pg.click('#f .ir'); await pg.wait_for_timeout(200); ok(await pg.locator('.qd button[aria-pressed=true]').count() == 1, 'e continua riscado')
                if FOTOS: await pg.screenshot(path=f'{FOTOS}/plano-{nome}-{w}.png', full_page=True)
                ok(await pg.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'a página cabe'); await pg.fill('#valor', 'abc'); await pg.click('#f .ir'); ok(await pg.inner_text('#erro') != '' and await pg.locator('#res').is_hidden(), 'valor inválido avisa')
                await pg.fill('#valor', '40.000'); await pg.fill('#tem', '40.000'); await pg.click('#f .ir'); await pg.wait_for_timeout(200); ok('já chegou' in await pg.inner_text('#res'), 'quem já tem o valor')
                await pg.fill('#sal', '2.310'); await pg.click('#fh .ir'); t = (await pg.inner_text('#rh')).replace('\xa0', ' '); ok('R$ 10,50' in t and 'R$ 11' in t and 'R$ 16,50' in t, 'hora: 10,50 antes, 11 agora, 16,50 extra'); ok(not erros, f'sem erro na página {erros[:1]}')
                await c.close()
            await b.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA), '-d', RAIZ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv.terminate()
print('FALHAS: ' + '; '.join(falhas) if falhas else 'ORÇAMENTO OK'); sys.exit(1 if falhas else 0)
