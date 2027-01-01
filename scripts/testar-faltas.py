"""Não deu para avançar: o campo que falta fica vermelho, com a razão escrita, e volta ao normal quando a pessoa mexe."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PORTA = 8901; falhas = []; FOTOS = os.environ.get('FOTOS')
def ok(c, t):
    print(('  ok   ' if c else '  FALHA ') + t)
    if not c: falhas.append(t)
VER = """()=>[...document.querySelectorAll('.falta')].map(e=>{const i=e.matches('input,select,textarea')?e:e.querySelector('input,select,textarea'),c=getComputedStyle(e);return [e.dataset.falta||(i&&(i.id||Object.values(i.dataset)[0]))||e.id||'caixa',c.borderTopColor==='rgb(255, 77, 109)']})"""
TXT = "()=>[...document.querySelectorAll('.faltaTxt')].map(e=>e.textContent)"
# (nome, preparo, ação, campos esperados)
T = [('Rápido vazio', "_launchTab='quick';_qTipo='expense';_qPlace='';_qPay='';navigate('launch')", 'handleQuickSubmit()', ['qAmount', 'lugar', 'pagou']),
  ('Rápido recebi', "_launchTab='quick';_qTipo='income';_qFonte='';navigate('launch')", 'handleQuickSubmit()', ['qAmount', 'fonte']),
  ('Manual vazio', "_launchTab='manual';navigate('launch')", 'handleManualSubmit()', ['mValue', 'mDesc']),
  ('Por voz vazio', "_launchTab='text';navigate('launch')", 'handleTextSubmit()', ['cmdInput']),
  ('Conta nova', "abrirFinancas('contas')", 'addFixed()', ['fName', 'fAmount', 'fDay']),
  ('Cartão novo', "abrirFinancas('cartoes');setTimeout(()=>document.getElementById('btnNovoCartao')?.click(),100)", 'addCartao()', ['cdNome', 'cdFecha', 'cdVence']),
  ('Assinatura', "abrirFinancas('assinaturas')", 'addAssinatura()', ['asNome', 'asValor', 'asDia']),
  ('Renda mensal', "abrirFinancas('renda')", 'addRenda()', ['reNome', 'reValor', 'reDia']),
  ('Investimento', "abrirFinancas('investimentos')", 'addInvestimento()', ['invNome', 'invValor']),
  ('Me devem', "abrirFinancas('devendo')", 'addDivida()', ['divQuem', 'divValor']),
  ('Meta nova', "navigate('metas');abrirFormMeta(null)", 'salvarFormMeta()', ['mNome', 'mAlvo']),
  ('Cliente novo', "state.settings.modoPro=true;state.settings.profissao='Professor';state.view='clients';abrirCliente()", 'salvarCliente()', ['cliNome', 'cliDia']),
  ('Editar lançamento', "navigate('history');openEdit(state.transactions.find(t=>!foraDoMes(t)).id);editValue.value='';editDesc.value='';editDate.value=''", 'saveEdit()', ['editDesc', 'editValue', 'editDate']),
  ('Editar conta', "abrirFinancas('contas');abrirEd()", 'saveEditFixed()', ['efName', 'efAmount', 'efDay']),
  ('Relato', "contarProblema()", "enviarRelato('enviar')", ['relatoTxt']),
  ('Saldo', "informarSaldo()", "document.getElementById('saldoOk').click()", ['saldoValor'])]
LIMPA = "()=>{document.querySelectorAll('#formMeta,#folhaSaldo,#telaRelato,#caixaValor,#painelMais').forEach(e=>e.remove());try{closeEdit();closeEditFixed()}catch(e){}limparFaltas()}"
async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            b = await B.launch()
            for w in (390, 320):
                print(nome, w); pg = await b.new_page(viewport={'width': w, 'height': 780}); erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
                await pg.goto(f'http://127.0.0.1:{PORTA}/app/?demo=1&limpo=1'); await pg.evaluate("localStorage.setItem('ff_festa',todayStr()+'|3|0|*');window.abrirEd=()=>{const i=state.settings.fixedExpenses.findIndex(f=>!f.fatura);editFixed(i);efName.value='';efAmount.value='';efDay.value=''}"); await pg.wait_for_timeout(2600)
                for t, prep, acao, esp in T:
                    await pg.evaluate(LIMPA); await pg.evaluate(f"(()=>{{{prep}}})()"); await pg.wait_for_timeout(450); antes = await pg.evaluate("state.transactions.length+state.settings.fixedExpenses.length")
                    await pg.evaluate(f"(()=>{{{acao}}})()"); await pg.wait_for_timeout(350)
                    try: await pg.wait_for_function("(()=>{const v=(%s)();return v.length&&v.every(x=>x[1])})()" % VER, timeout=4000)   # a cor entra com transição; máquina ocupada demora
                    except Exception: pass
                    v = await pg.evaluate(VER); tx = await pg.evaluate(TXT)
                    ok([x[0] for x in v] == esp and all(x[1] for x in v) and len(tx) == len(esp), f'{t}: {v} {tx}')
                    ok(await pg.evaluate("state.transactions.length+state.settings.fixedExpenses.length") == antes and await pg.evaluate("document.documentElement.scrollWidth<=innerWidth") and await pg.evaluate("(()=>{const r=document.querySelector('.falta').getBoundingClientRect();return r.top>=0&&r.top<innerHeight})()"), f'{t}: nada foi salvo, cabe na tela e o primeiro está visível')
                    tortos = await pg.evaluate("()=>[...document.querySelectorAll('input.falta')].filter(i=>{const r=[...i.parentElement.children].find(x=>x!==i&&x.textContent.trim()==='R$'&&getComputedStyle(x).position==='absolute');if(!r)return false;const a=i.getBoundingClientRect(),b=r.getBoundingClientRect();return Math.abs((a.top+a.bottom-b.top-b.bottom)/2)>3}).map(i=>i.id)")
                    ok(not tortos, f'{t}: R$ no lugar {tortos}')
                    if FOTOS and nome == 'webkit': await pg.screenshot(path=f"{FOTOS}/falta-{w}-{t.replace(' ', '_')}.png")
                    if esp[0] not in ('lugar', 'fonte', 'pagou'):
                        await pg.evaluate("i=>{const e=document.getElementById(i);e.value=e.inputMode==='numeric'?'5':'Teste';e.dispatchEvent(new Event('input',{bubbles:true}))}", esp[0]); v = await pg.evaluate(VER); ok(esp[0] not in [x[0] for x in v] and len(v) == len(esp) - 1, f'{t}: mexeu no primeiro, só ele volta ao normal')
                # toque num local tira o vermelho do grupo
                await pg.evaluate(LIMPA); await pg.evaluate("_launchTab='quick';_qTipo='expense';_qPlace='';_qPay='';navigate('launch')"); await pg.wait_for_timeout(300); await pg.evaluate("handleQuickSubmit()"); await pg.locator('#qLocaisTop button').first.click(); await pg.wait_for_timeout(300); ok('lugar' not in [x[0] for x in await pg.evaluate(VER)], 'escolheu o lugar: sai o vermelho dele')
                # perguntas curtas: conferem com a folha aberta
                for a, x, y in (("pedirValor('Dia?','','dia')", '45', '12'), ("pedirValor('Quanto?','')", '', '10,00')):
                    await pg.evaluate(LIMPA); await pg.evaluate(f"(()=>{{window._r='nada';{a}.then(v=>window._r=v)}})()"); await pg.wait_for_timeout(200); await pg.fill('#caixaValorIn', x); await pg.click('#caixaValorOk'); ok(await pg.locator('#caixaValor.falta,#caixaValor .falta').count() == 1 and await pg.evaluate('_r') == 'nada', f'pergunta: {x!r} não passa e a folha continua')
                    await pg.fill('#caixaValorIn', y); await pg.click('#caixaValorOk'); await pg.wait_for_timeout(100); ok(await pg.evaluate('_r') == y, f'{y} passa')
                await pg.evaluate("(()=>{window._r='nada';pedirValor('Limite?\\nDeixe em branco para tirar','').then(v=>window._r=v)})()"); await pg.click('#caixaValorOk'); ok(await pg.evaluate('_r') == '', 'quando pode em branco, passa')
                ok(not erros, f'sem erro {erros[:2]}'); await pg.close()
            await b.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv.terminate()
print('FALTAS OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
