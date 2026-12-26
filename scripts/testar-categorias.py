"""Busca de categoria em todas as caixas: abre, acha pelo nome e pelo que a pessoa comprou, grava certo e não mexe no que já existia."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
PORTA = 8862; RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); falhas = []
def ok(c, t):
    print('  ok  ' if c else 'FALHA ', t)
    if not c: falhas.append(t)
NOVAS = {'restaurante': 'ifood', 'filhos': 'fralda', 'beleza': 'barb', 'dividas': 'emprés', 'doacoes': 'dizimo', 'beneficio': 'vale'}
async def rodar():
    async with async_playwright() as p:
        for B in (p.webkit, p.chromium):
            b = await B.launch(); print(B.name)
            c = await b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='pt-BR', timezone_id='America/Maceio'); pg = await c.new_page(); erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
            await pg.goto(f'http://127.0.0.1:{PORTA}/app/?demo=1&limpo=1'); await pg.wait_for_timeout(2500)
            await pg.evaluate("""()=>{localStorage.setItem('ff_festa',todayStr()+'|3|0|*');state.transactions=[{id:'a',type:'expense',value:50,description:'Pizza antiga',category:'alimentacao',date:todayStr(),paymentMethod:'pix',person:'eu',timestamp:1,valid:true},{id:'b',type:'expense',value:40,description:'Barbeiro',category:'servicos',date:todayStr(),paymentMethod:'pix',person:'eu',timestamp:2,valid:true}];state.view='history';render()}""")
            await pg.evaluate("openEdit('a')"); await pg.wait_for_timeout(300)
            ok(await pg.input_value('#editCat') == 'alimentacao', 'lançamento antigo continua na categoria dele')
            abre = lambda s: pg.locator(f'.ccat:has({s}) > button').tap()
            for cat, q in NOVAS.items():
                await abre('#editCat'); await pg.fill('#fcBusca', q)
                prim = await pg.get_attribute('#fcLista button >> nth=0', 'data-cat'); ok(prim == cat, f'"{q}" acha {cat} em primeiro ({prim})')
                if cat == 'restaurante': await pg.screenshot(path=f'/tmp/c_{B.name}_2.png')
                await pg.locator('#fcLista button').first.tap(); ok(await pg.input_value('#editCat') == cat and await pg.locator('#folhaCategoria').count() == 0, f'{cat} fica escolhida e a lista fecha')
            await abre('#editCat'); await pg.wait_for_timeout(200); await pg.screenshot(path=f'/tmp/c_{B.name}_1.png'); n = await pg.locator('#fcLista button').count(); ok(n == 21, f'as 21 categorias aparecem ({n})')
            semic = await pg.evaluate("[...document.querySelectorAll('#fcLista button')].filter(b=>!b.querySelector('svg')).map(b=>b.dataset.cat)"); ok(not semic, f'todas com ícone {semic}')
            await pg.fill('#fcBusca', 'zzzz'); ok('Nenhuma categoria' in await pg.inner_text('#fcLista'), 'busca sem resultado explica'); await pg.tap('#fcFechar')
            await pg.evaluate("document.getElementById('editCat').value='filhos';saveEdit&&saveEdit()"); await pg.wait_for_timeout(600)
            ok(await pg.evaluate("state.transactions.find(t=>t.id==='a').category") == 'filhos', 'salvar grava a categoria escolhida'); ok(await pg.evaluate("state.transactions.find(t=>t.id==='b').category") == 'servicos', 'o outro lançamento não muda')
            await pg.evaluate("document.getElementById('editModal')&&(document.getElementById('editModal').style.display='none');abrirFiltrosHist()"); await abre('select[data-g="cat"]'); await pg.fill('#fcBusca', 'fral'); await pg.locator('#fcLista button').first.tap(); await pg.tap('#ffAplicar'); ok(await pg.evaluate("_histCatF+_histListaAtual.map(t=>t.id)") == 'filhosa', 'funciona também no filtro do histórico')
            r = await pg.evaluate("['Restaurante e delivery','Beleza e cuidados','Dívidas e juros','Doações','Filhos','Benefício','Educação'].map(normCat)"); ok(r == ['restaurante', 'beleza', 'dividas', 'doacoes', 'filhos', 'beneficio', 'educacao'], f'nome vindo da planilha volta para a chave certa {r}')
            await pg.evaluate("state.view='launch';_launchTab='manual';render()"); await pg.wait_for_timeout(400)
            if await pg.locator('#mCat').count(): await abre('#mCat'); await pg.fill('#fcBusca', 'juros'); await pg.locator('#fcLista button').first.tap(); ok(await pg.input_value('#mCat') == 'dividas', 'funciona no lançamento manual')
            else: ok(False, 'tela de lançamento manual não abriu')
            faltam = await pg.evaluate("Object.keys(CATS).filter(k=>!['salario','freelance','investimento','beneficio'].includes(k)&&!(k in DEFAULT_BUDGETS))"); ok(not faltam, f'todas podem ter limite no orçamento {faltam}')
            ok(not erros, f'sem erro na tela {erros[:2]}'); await b.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv.terminate()
print('CATEGORIAS OK' if not falhas else f'{len(falhas)} FALHAS'); sys.exit(1 if falhas else 0)
