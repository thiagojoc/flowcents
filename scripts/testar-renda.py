"""Renda mensal: pergunta no dia, lança só no toque, não conta duas vezes e não mexe no saldo antes."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PORTA = 8903; falhas = []; FOTOS = os.environ.get('FOTOS')
if subprocess.run(['sh', '-c', 'cp "%s/scripts/testar-renda-aviso.js" /tmp/tra.cjs && node /tmp/tra.cjs "%s/scripts/check-and-notify.mjs" "%s/app/index.html"' % (RAIZ, RAIZ, RAIZ)]).returncode: print('FALHA servidor'); sys.exit(1)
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
                # triângulo na foto, igual ao da foto que falta
                await pg.evaluate("adiarPendencia('renda')"); ok(await pg.locator('#semFoto').is_visible() and 'renda mensal' in await pg.get_attribute('#semFoto', 'aria-label'), 'sem foto e sem renda: um triângulo só, cobra os dois')
                await pg.click('#semFoto'); f = await pg.inner_text('#folhaEscolha'); ok('Cadastrar a minha renda' in f and 'Colocar a minha foto' in f, 'a folha mostra o que falta'); await pg.get_by_role('button', name='Agora não').last.click()
                await pg.evaluate("localStorage.setItem('ff_avatar','data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7');render()"); ok(await pg.locator('#faltaNoCadastro svg').is_visible(), 'com foto e sem renda: o triângulo continua, mesmo depois do "Depois"'); ok(await pg.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'cabe no topo')
                if FOTOS and w == 390: await pg.screenshot(path=f'{FOTOS}/renda-tri-{nome}.png')
                await pg.click('#faltaNoCadastro'); await pg.get_by_role('button', name='Cadastrar a minha renda').click(); ok(await pg.locator('#reNome').is_visible(), 'leva para a Renda mensal')
                await pg.evaluate("state.settings.rendas=[{id:'z',nome:'Salário',valor:1,dia:5,pessoa:'eu'}];render()"); ok(await pg.locator('#faltaNoCadastro').count() == 0, 'cadastrou: some'); await pg.evaluate("state.settings.rendas=[];localStorage.removeItem('ff_avatar');localStorage.removeItem('ff_pend_adiadas');navigate('dashboard');render()")
                await pg.get_by_role('button', name='Não tenho renda fixa').click(); await pg.wait_for_timeout(200); ok('renda' not in await pg.get_attribute('#semFoto', 'aria-label') and q not in await tela() and await pg.evaluate("localStorage.removeItem('ff_pend_adiadas'),faltaRenda()") is False, 'Não tenho renda fixa: não lembra mais'); ok(await pg.evaluate("(()=>{state.settings.person='patroa';return faltaRenda()})()") is True, 'a resposta vale só para quem respondeu')
                ok(not pg.erros, f'sem erro {pg.erros[:2]}'); await c.close()
            # 5º dia útil
            c, pg = await abre('2027-01-07'); ms = [(a, m) for a in range(2026, 2047) for m in range(1, 13)]; r = await pg.evaluate("l=>l.map(m=>diaUtil(m,5))", [f'{a}-{m:02d}' for a, m in ms]); e = [quinto(a, m) for a, m in ms]; ok(r == e, f'252 meses iguais ao calendário refeito por fora {[x for x in zip(r, e) if x[0] != x[1]][:3]}'); ok(r[ms.index((2026, 4))] == '2026-04-07' and r[ms.index((2027, 1))] == '2027-01-07', 'abril de 2026 dia 7 (Sexta-feira Santa) e janeiro de 2027 dia 7')
            await pg.evaluate(CASA, [[['Salário', 3000, '5u']], [['income', 100, 'Saldo inicial', '2027-01-01']]]); await pg.wait_for_timeout(200); ok('5º dia útil, hoje' in await pg.inner_text('#content'), 'dia 7 de janeiro: pergunta'); ok(await pg.evaluate("(()=>{const f=window.todayStr;window.todayStr=()=>'2027-01-06';const x=cartaoRenda();window.todayStr=f;return x})()") == '', 'dia 6 ainda não'); ok(await pg.evaluate("[perguntaDaRenda({dia:'5u'},'2027-06'),dataDaRenda({dia:'5u'},'2027-06')]") == ['2027-06-04', '2027-06-05'], 'caiu no sábado: pergunta já na sexta')
            await pg.evaluate("abrirFinancas('renda')"); await pg.wait_for_timeout(200); ok('5º dia útil · em janeiro, dia 7' in await pg.inner_text('#content'), 'a lista mostra a data do mês'); await pg.get_by_role('button', name='Mudar', exact=True).click(); await pg.get_by_role('button', name='Cai num dia fixo').click(); await pg.fill('#caixaValorIn', '20'); await pg.click('#caixaValorOk'); await pg.wait_for_timeout(200); ok(await pg.evaluate("state.settings.rendas[0].dia") == 20, 'troca para dia fixo'); await pg.get_by_role('button', name='Mudar', exact=True).click(); await pg.get_by_role('button', name='Cai no 5º dia útil').click(); await pg.wait_for_timeout(200); ok(await pg.evaluate("state.settings.rendas[0].dia") == '5u', 'e volta para o 5º dia útil')
            await pg.evaluate("state.settings.rendas=[];render()"); await pg.fill('#reNome', 'Salário'); await pg.locator('#reValor').press_sequentially('300000'); await pg.select_option('#reDia', '5u'); await pg.get_by_role('button', name='+ Adicionar renda').click(); await pg.wait_for_timeout(200); await pg.get_by_role('button', name='Ainda não caiu').click(); await pg.wait_for_timeout(200); ok(await pg.evaluate("state.settings.rendas[0].dia") == '5u', 'cadastra pelo formulário')
            if FOTOS: await pg.screenshot(path=f'{FOTOS}/renda-util-{nome}.png')
            ok(not pg.erros, f'sem erro {pg.erros[:2]}'); await c.close()
            # virada do mês: a do dia 30 ainda é perguntada, e cai no mês certo
            c, pg = await abre('2027-03-02'); await pg.evaluate(CASA, [[['Salário', 3000, 31]], []]); await pg.wait_for_timeout(200); t = await pg.inner_text('#content'); ok('dia 28 de fevereiro' in t, 'virada: pergunta a de fevereiro, dia 31 vira 28')
            await pg.locator('[data-rendacaiu]').get_by_role('button', name='Caiu', exact=True).click(); await pg.click('#caixaValorOk'); await pg.wait_for_timeout(400); ok(await pg.evaluate("rendasAReceber('2027-02').length+'|'+rendasAReceber('2027-03').length+'|'+calcIncome(getMonthTx())") == '0|1|3000', 'conta como a de fevereiro, entra no saldo de março, e março continua a receber'); ok(not pg.erros, 'sem erro'); await c.close(); await b.close()
def quinto(a, m):   # refeito por fora, com o calendário do Python
    import datetime as dt
    g=a%19; c=a//100; h=(19*g+c-c//4-(c-(c+8)//25+1)//3+15)%30; l=(32+2*(c%4)+2*((a%100)//4)-h-(a%100)%4)%7; k=(g+11*h+22*l)//451; pas=dt.date(a,(h+l-7*k+114)//31,(h+l-7*k+114)%31+1)
    fer={dt.date(a,*x) for x in ((1,1),(4,21),(5,1),(9,7),(10,12),(11,2),(11,15),(11,20),(12,25))}|{pas-dt.timedelta(2)}; d=dt.date(a,m,1); n=0
    while True:
        if d.weekday()!=6 and d not in fer: n+=1
        if n==5: return d.isoformat()
        d+=dt.timedelta(1)
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv.terminate()
print('RENDA OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
