"""Tutorial, saldo inicial e dúvidas do app respondidas pelo Nick."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PORTA = 8893; falhas = []; FOTOS = os.environ.get('FOTOS')
def ok(c, t):
    print(('  ok   ' if c else '  FALHA ') + t)
    if not c: falhas.append(t)
# (pergunta, trecho que a resposta precisa ter)
NICK = [('como mudo a categoria de um gasto', 'CATEGORIA'), ('como crio uma categoria nova', 'fixas'), ('por que perguntou meu saldo', 'ponto de partida'), ('como corrijo o saldo', 'Histórico'), ('como funciona o saldo da casa', 'Saldo de cada um'),
  ('minha esposa vê meus gastos?', 'os dois veem'), ('como convido minha esposa', 'CÓDIGO DE CONVITE'), ('o app funciona sem internet?', 'sobe sozinho'), ('o app conecta no meu banco?', 'não se conecta'), ('meus dados estão seguros?', 'não vende'),
  ('como apago minha conta', 'suporte@flowcents.com.br'), ('como peço reembolso', '7 dias'), ('tem mensalidade?', 'uma vez só'), ('troquei de celular e agora', 'mesmo e-mail'), ('como apago um cartão', 'lixeira'), ('como mudo o dia do vencimento', 'Editar conta'),
  ('paguei a conta com outro valor', 'VALOR PAGO'), ('como lanço um saque', 'Não lance'), ('receita que se repete todo mês', 'Renda mensal'), ('preciso lançar meu salário?', 'Precisa, sim'), ('por que tenho que lançar o que recebi', 'Precisa, sim'), ('como lanço meu salário', 'recebi 3000'), ('não recebo notificação', 'Lembretes neste aparelho'), ('quero ver o tutorial', 'tutorial'), ('como desligo o som', 'SOM DO APP'),
  # e estas continuam sendo números ou conselho, não ajuda do app
  ('quanto tenho de saldo', 'R$'), ('quanto sobra este mês?', 'R$'), ('posso comprar uma tv de 2000', 'R$'), ('como sair das dívidas', 'Dívidas'), ('vale a pena antecipar parcela', 'parcelas'), ('como dividir as contas do casal', 'proporcional'), ('como está a fatura', 'fatura')]
CASA = "([eu,mov])=>{const h=mesAtualReal();state.month=h;state.settings.cards=[];state.settings.fixedExpenses=[];state.settings.assinaturas=[];state.settings.paidFixed={};state.settings.person=eu;_casaDoc={plano:'casal',membros:['a','b']};if(mov)state.transactions=mov.map((m,i)=>({id:'m'+i,type:m[0],value:m[1],description:m[2],person:m[3],category:'outros',paymentMethod:'pix',installments:1,date:todayStr(),timestamp:i}));localStorage.removeItem('ff_saldo_dito');localStorage.removeItem('ff_saldo_falta');navigate('dashboard')}"
async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            b = await B.launch()
            for w, h in ((390, 844), (360, 600), (1280, 800)):
                print(nome, w, h); pg = await b.new_page(viewport={'width': w, 'height': h}); erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
                await pg.goto(f'http://127.0.0.1:{PORTA}/app/?demo=1&limpo=1'); await pg.evaluate("localStorage.setItem('ff_festa',todayStr()+'|3|0|*')"); await pg.wait_for_timeout(2800)
                ok(await pg.locator('#tutorial').count() == 0, 'não abre sozinho na demonstração')
                await pg.evaluate("navigate('settings')"); await pg.wait_for_timeout(300); ok('Ver o tutorial' not in await pg.inner_text('#content'), 'não fica em Ajustes'); await pg.evaluate("navigate('dashboard');abrirMais()"); await pg.wait_for_timeout(300)
                if FOTOS: await pg.screenshot(path=f'{FOTOS}/mais-{nome}-{w}.png')
                await pg.locator('#maisBlocos button', has_text='Tutorial').click(); n = await pg.evaluate("_tut.l.length"); vistos = []
                for i in range(n):
                    await pg.wait_for_timeout(750)
                    m = await pg.evaluate("""(()=>{const p=_tut.l[_tut.i],e=document.querySelector(p.q),L=document.querySelector('#tutorial .luz').getBoundingClientRect(),K=document.querySelector('#tutorial .bl').getBoundingClientRect(),r=e&&e.getBoundingClientRect();
                      return {t:p.t,alvo:!!r&&r.width>0,luz:!!r&&L.left<=r.left+1&&L.top<=Math.max(r.top,5)&&L.right>=r.right-9&&L.bottom>=Math.min(r.bottom,innerHeight)-9,tela:K.top>=0&&K.bottom<=innerHeight&&K.left>=0&&K.right<=innerWidth,cobre:!!r&&!(K.bottom<=L.top+1||K.top>=L.bottom-1)}})()""")
                    vistos.append(m['t']); ok(m['alvo'] and m['luz'] and m['tela'] and not m['cobre'], f"passo {i+1}/{n}: {m}")
                    if FOTOS: await pg.screenshot(path=f'{FOTOS}/tut-{nome}-{w}-{i+1}.png')
                    await pg.locator('#tutorial .b').click()
                    if await pg.locator('#tutorial').count() == 0: break
                ok(len(set(vistos)) == len(vistos) and await pg.evaluate("state.view") == 'launch' and await pg.locator('#tutorial').count() == 0, f'{len(vistos)} passos, termina em Lançar')
                await pg.evaluate("abrirTutorial()"); await pg.wait_for_timeout(300); await pg.keyboard.press('ArrowRight'); await pg.wait_for_timeout(200); await pg.get_by_role('button', name='Voltar', exact=True).click(); await pg.keyboard.press('Escape'); ok(await pg.locator('#tutorial').count() == 0, 'teclado: avança, volta e fecha')
                if w == 390:
                    for q, tem in NICK:
                        x = await pg.evaluate("q=>{const r=respostaMascote(q);return r.naoSei?'NAO SEI':r.texto}", q); ok(tem in x, f'{q} -> {x[:80]}')
                    await pg.evaluate("respostaMascote('quero ver o tutorial').ir[1]()"); ok(await pg.locator('#tutorial').count() == 1, 'o Nick abre o tutorial'); await pg.evaluate("fecharTutorial()")
                    # casal: cada um informa o próprio saldo, e a casa soma os dois
                    saldo = lambda: pg.evaluate("(()=>{const m=mesAtualReal();return saldoDoMes(m)})()")
                    await pg.evaluate("window.__simulador=true"); await pg.evaluate(CASA, ['patrão', [['income', 1000, 'Saldo inicial', 'eu'], ['expense', 50, 'Feira', 'esposa']]])
                    ok('Falta o seu' not in await pg.inner_text('#content'), 'quem já informou não é perguntado'); await pg.evaluate(CASA, ['patroa', None]); await pg.wait_for_timeout(300)
                    ok('Falta o seu' in await pg.inner_text('#content'), 'a segunda pessoa é perguntada no Início'); await pg.evaluate("informarSaldo()"); await pg.wait_for_timeout(200)
                    ok('o app junta as duas' in await pg.inner_text('#folhaSaldo'), 'explica que cada um informa o seu'); await pg.click('#saldoOk'); ok(await pg.locator('#folhaSaldo').count() == 1, 'vazio não salva')
                    if FOTOS: await pg.screenshot(path=f'{FOTOS}/saldo-{nome}.png')
                    await pg.locator('#saldoValor').press_sequentially('40000'); await pg.click('#saldoOk'); await pg.wait_for_timeout(900); ok(await saldo() == 1400, f'eu 1.000 + ela 400 (a feira de 50 já tinha saído) = {await saldo()}')
                    ok('Falta o seu' not in await pg.inner_text('#content'), 'não pergunta de novo'); await pg.evaluate("informarSaldo()"); await pg.locator('#saldoValor').press_sequentially('10000'); await pg.check('#saldoNeg'); await pg.click('#saldoOk'); await pg.wait_for_timeout(900)
                    ok(await saldo() == 900, f'informou de novo, no negativo: troca o dela e não mexe no meu = {await saldo()}'); ok(await pg.evaluate("state.transactions.filter(ehSaldoInicial).length") == 2, 'um registro por pessoa')
                # as entradas: aviso só quando faz falta, e o atalho abre em Recebi
                ENT = "([dia,mov])=>{const m=mesAtualReal(),D=m+'-'+String(dia).padStart(2,'0');window.todayStr=()=>D;window._dn=window._dn||Date.now;Date.now=()=>new Date(D+'T12:00:00').getTime();state.month=m;state.settings.fixedExpenses=[];state.settings.rendas=[];state.settings.cards=[];state.transactions=mov.map((x,i)=>({id:'e'+i,type:x[0],value:x[1],description:x[2],category:'outros',paymentMethod:'pix',person:'eu',date:m+'-'+String(x[3]).padStart(2,'0'),timestamp:i+1}));localStorage.removeItem('ff_pend_adiadas');const r=faltaEntrada();Date.now=window._dn;return r}"
                G = ['expense', 50, 'Feira', 3]; S = lambda d: ['income', 1000, 'Saldo inicial', d]
                for dia, mov, esp, t in ((5, [G], False, 'primeira semana: espera o salário cair'), (12, [G], True, 'dia 12 só com gasto: avisa'), (12, [G, ['income', 3000, 'Salário', 5]], False, 'com entrada lançada: não avisa'), (12, [], False, 'sem movimento: não avisa'),
                                         (12, [G, S(10)], False, 'saldo informado há 2 dias: não avisa'), (20, [G, S(2)], True, 'saldo informado há 18 dias e nenhuma entrada: avisa')):
                    r = await pg.evaluate(ENT, [dia, mov]); ok(r is esp, f'{t} ({r})')
                await pg.evaluate("state.settings.semRenda={eu:true,esposa:true};window.__simulador=true;window._fe=faltaEntrada;window.faltaEntrada=()=>true;navigate('dashboard');render()"); await pg.wait_for_timeout(300)
                ok('Nenhuma entrada em' in await pg.inner_text('#content'), 'o aviso aparece no Início'); await pg.get_by_role('button', name='Lançar o que recebi').scroll_into_view_if_needed()
                if FOTOS: await pg.screenshot(path=f'{FOTOS}/entrada-{nome}-{w}.png')
                await pg.get_by_role('button', name='Lançar o que recebi').click(); await pg.wait_for_timeout(300); ok(await pg.evaluate("state.view+_launchTab+_qTipo") == 'launchquickincome', 'o botão abre em Recebi')
                await pg.evaluate("window.faltaEntrada=window._fe;_qTipo='expense';navigate('dashboard')"); await pg.wait_for_timeout(200); await pg.locator('#lancaEntrada').click(); await pg.wait_for_timeout(200); ok(await pg.evaluate("state.view+_qTipo") == 'launchincome', 'tocar em Receitas também abre')
                ok(await pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), 'cabe na tela'); await pg.evaluate("_qTipo='expense'")
                ok(not erros, f'sem erro {erros[:2]}'); await pg.close()
            await b.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv.terminate()
print('TUTORIAL OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
