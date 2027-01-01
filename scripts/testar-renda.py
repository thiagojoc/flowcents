"""Renda mensal: pergunta no dia, lança só no toque, não conta duas vezes e não mexe no saldo antes."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PORTA = 8903; falhas = []; FOTOS = os.environ.get('FOTOS')
def ok(c, t):
    print(('  ok   ' if c else '  FALHA ') + t)
    if not c: falhas.append(t)
REL = "{const D=Date,z=D.now(),a=new D('%s:00-03:00').getTime();window.Date=class extends D{constructor(...x){x.length?super(...x):super(a+D.now()-z)}static now(){return a+D.now()-z}}}"
CASA = "([rendas,mov,eu])=>{document.querySelectorAll('#caixaValor,#folhaEscolha').forEach(e=>e.remove());localStorage.removeItem('ff_renda_depois');state.month=mesAtualReal();Object.assign(state.settings,{person:eu||'patrão',cards:[],fixedExpenses:[],assinaturas:[],clientes:[],rendas:rendas.map((r,i)=>({id:'r'+i,nome:r[0],valor:r[1],dia:r[2],pessoa:r[3]||'eu',...(r[4]||{})}))});state.transactions=(mov||[]).map((m,i)=>({id:'m'+i,type:m[0],value:m[1],description:m[2],date:m[3],person:m[4]||'eu',category:'outros',paymentMethod:'pix',timestamp:i+1,installments:1}));navigate('dashboard');render()}"
async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            b = await B.launch()
            async def abre(dia, w=390, h=844):
                c = await b.new_context(viewport={'width': w, 'height': h}, timezone_id='America/Maceio', locale='pt-BR', service_workers='block'); pg = await c.new_page(); pg.erros = []; pg.on('pageerror', lambda e: pg.erros.append(str(e)))
                await pg.add_init_script(REL % (dia + 'T10:00') + "try{localStorage.setItem('ff_festa','%s|3|0|*')}catch(e){}" % dia); await pg.goto(f'http://127.0.0.1:{PORTA}/app/?demo=1&limpo=1'); await pg.wait_for_timeout(2500); return c, pg
            for w, h in ((390, 844), (320, 568), (1280, 800)):
                print(nome, w); c, pg = await abre('2027-02-10', w, h); saldo = lambda: pg.evaluate('saldoDoMes(mesAtualReal())'); tela = lambda: pg.inner_text('#content')
                ok(await pg.evaluate("rendasAReceber(mesAtualReal()).length") == 0 and 'já caiu?' not in await tela(), 'demonstração: salários do mês já entraram')
                await pg.evaluate(CASA, [[['Salário', 3000, 10], ['Aluguel', 800, 25]], [['income', 500, 'Saldo inicial', '2027-02-01']]]); await pg.wait_for_timeout(300); t = await tela()
                ok('Salário: já caiu?' in t and 'Aluguel: já caiu?' not in t, 'pergunta a de hoje e não a do dia 25'); ok(await saldo() == 500 and await pg.evaluate("document.querySelector('[data-entra]').dataset.entra+'|'+document.querySelector('[data-entra]').dataset.com") == '3800|4300', 'saldo 500, ainda entram 3.800, com isso 4.300')
                ok(await pg.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'cabe na tela')
                if FOTOS: await pg.screenshot(path=f'{FOTOS}/renda-inicio-{nome}-{w}.png')
                card = pg.locator('[data-rendacaiu]'); await card.get_by_role('button', name='Caiu', exact=True).click(); await pg.wait_for_timeout(150)
                if FOTOS and w == 390: await pg.screenshot(path=f'{FOTOS}/renda-caiu-{nome}.png')
                await pg.click('#caixaValorOk'); await pg.wait_for_timeout(500)
                ok(await saldo() == 3500 and await card.count() == 0 and await pg.evaluate("document.querySelector('[data-entra]').dataset.entra") == '800', f'Caiu: lança 3.000, saldo {await saldo()}, falta 800'); x = await pg.evaluate("state.transactions.find(t=>t.renda)"); ok(x['category'] == 'salario' and x['rendaMes'] == '2027-02' and x['date'] == '2027-02-10' and x['type'] == 'income', 'entrada de salário, com o dia de hoje')
                await pg.evaluate("rendaCaiu('r0')"); await pg.wait_for_timeout(200); ok(await pg.locator('#caixaValor').count() == 0 and await saldo() == 3500, 'tocar de novo não lança duas vezes')
                await pg.evaluate("state.transactions=state.transactions.filter(t=>!t.renda);render()"); ok(await card.count() == 1, 'apagou a entrada: volta a perguntar')
                await card.get_by_role('button', name='Ainda não').click(); ok(await card.count() == 0 and await saldo() == 500, 'Ainda não: some hoje e nada é lançado'); await pg.evaluate("localStorage.setItem('ff_renda_depois',JSON.stringify({'r02027-02':'2027-02-09'}));render()"); ok(await card.count() == 1, 'e volta no dia seguinte')
                await card.get_by_role('button', name='Já está no meu saldo').click(); ok(await card.count() == 0 and await saldo() == 500 and await pg.evaluate("document.querySelector('[data-entra]').dataset.entra") == '800', 'Já está no saldo: não soma de novo')
                await pg.evaluate(CASA, [[['Salário', 3000, 10]], [['income', 3100, 'salario', '2027-02-09']]]); ok(await card.count() == 0 and await pg.locator('[data-entra]').count() == 0, 'quem lançou por voz, valor parecido: não pergunta'); await pg.evaluate(CASA, [[['Salário', 3000, 10]], [['income', 1000, 'adiantamento', '2027-02-09']]]); ok(await card.count() == 1, 'adiantamento não conta como salário')
                await pg.evaluate(CASA, [[['Salário', 3000, 10], ['Pensão', 3000, 10, 'esposa']], [['income', 3000, 'Salário', '2027-02-09', 'eu']]]); ok(await card.count() == 0 and await pg.evaluate("rendasAReceber(mesAtualReal()).length") == 1, 'casal: a da outra pessoa fica para ela confirmar'); await pg.evaluate("state.settings.person='patroa';render()"); ok('Pensão: já caiu?' in await tela(), 'e aparece no celular dela')
                # cadastro
                async def cad(n, v, d):
                    await pg.evaluate("abrirFinancas('renda')"); await pg.fill('#reNome', n); await pg.locator('#reValor').press_sequentially(v); await pg.select_option('#reDia', d); await pg.get_by_role('button', name='+ Adicionar renda').click(); await pg.wait_for_timeout(250)
                await pg.evaluate(CASA, [[], []]); await cad('Aposentadoria', '200000', '28'); ok(await pg.locator('#folhaEscolha').count() == 0 and await pg.evaluate("rendasAReceber(mesAtualReal()).length") == 1, 'dia ainda não chegou: só cadastra')
                if FOTOS and w != 1280: await pg.screenshot(path=f'{FOTOS}/renda-lista-{nome}-{w}.png', full_page=True)
                ok(await pg.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'a tela da renda cabe')
                await cad('Salário', '300000', '5'); ok(await pg.locator('#folhaEscolha').count() == 1, 'dia já passou: pergunta se caiu'); await pg.get_by_role('button', name='Caiu, lançar agora').click(); await pg.wait_for_timeout(500); ok(await saldo() == 3000, 'lançar agora')
                await cad('Aluguel', '80000', '3'); await pg.get_by_role('button', name='Caiu, e já está no meu saldo').click(); await pg.wait_for_timeout(200); ok(await saldo() == 3000 and await pg.evaluate("rendasAReceber(mesAtualReal()).map(r=>r.nome).join()") == 'Aposentadoria', 'já está no saldo: começa no mês que vem'); ok('começa em março' in await tela(), 'diz quando começa')
                await cad('Extra', '10000', '2'); await pg.get_by_role('button', name='Cancelar').click(); await pg.wait_for_timeout(150); ok(await pg.evaluate("state.settings.rendas.length") == 3, 'cancelar não cadastra')
                await pg.evaluate("void tirarRenda(0)"); await pg.wait_for_timeout(200); await pg.locator('[data-r="1"]').last.click(); await pg.wait_for_timeout(300); ok('Aposentadoria' not in await pg.evaluate("rendasAReceber(mesAtualReal()).map(r=>r.nome).join()") and await saldo() == 3000, 'não recebo mais: sai da lista e o histórico fica')
                # lembrete para cadastrar: volta todo dia até cadastrar ou dizer que não tem
                await pg.evaluate("window.__simulador=true;localStorage.removeItem('ff_pend_adiadas');state.settings.semRenda={}"); await pg.evaluate(CASA, [[], [['expense', 50, 'Feira', '2027-02-03']]]); q = 'Você recebe algo todo mês?'; ok(q in await tela() and 'Nenhuma entrada' not in await tela(), 'sem renda cadastrada: lembra, um aviso de cada vez')
                if FOTOS and w == 390: await pg.screenshot(path=f'{FOTOS}/renda-lembrete-{nome}.png', full_page=True)
                await pg.evaluate("adiarPendencia('renda')"); ok(q not in await tela(), 'Depois: some hoje'); await pg.evaluate("localStorage.setItem('ff_pend_adiadas',JSON.stringify({renda:'2027-02-09'}));render()"); ok(q in await tela(), 'amanhã volta')
                await pg.get_by_role('button', name='Não tenho renda fixa').click(); await pg.wait_for_timeout(200); ok(q not in await tela() and await pg.evaluate("localStorage.removeItem('ff_pend_adiadas'),faltaRenda()") is False, 'Não tenho renda fixa: não lembra mais'); ok(await pg.evaluate("(()=>{state.settings.person='patroa';return faltaRenda()})()") is True, 'a resposta vale só para quem respondeu')
                ok(not pg.erros, f'sem erro {pg.erros[:2]}'); await c.close()
            # virada do mês: a do dia 30 ainda é perguntada, e cai no mês certo
            c, pg = await abre('2027-03-02'); await pg.evaluate(CASA, [[['Salário', 3000, 31]], []]); await pg.wait_for_timeout(200); t = await pg.inner_text('#content'); ok('dia 28 de fevereiro' in t, 'virada: pergunta a de fevereiro, dia 31 vira 28')
            await pg.locator('[data-rendacaiu]').get_by_role('button', name='Caiu', exact=True).click(); await pg.click('#caixaValorOk'); await pg.wait_for_timeout(400); ok(await pg.evaluate("rendasAReceber('2027-02').length+'|'+rendasAReceber('2027-03').length+'|'+calcIncome(getMonthTx())") == '0|1|3000', 'conta como a de fevereiro, entra no saldo de março, e março continua a receber'); ok(not pg.erros, 'sem erro'); await c.close(); await b.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv.terminate()
print('RENDA OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
