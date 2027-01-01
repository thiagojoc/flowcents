#!/usr/bin/env python3
"""Marcas na lista de compras: até 3 por produto, na ordem, para quem está no mercado não precisar ligar."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PORTA = 8882; falhas = []
def ok(c, t):
    print(('  ok   ' if c else '  FALHA ') + t)
    if not c: falhas.append(t)
async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            print(nome); b = await B.launch(); pg = await b.new_page(viewport={'width': 390, 'height': 844}); erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
            await pg.goto(f'http://127.0.0.1:{PORTA}/app/?demo=1&limpo=1'); await pg.evaluate("localStorage.setItem('ff_festa',todayStr()+'|3|0|*')"); await pg.wait_for_timeout(3000); ev = pg.evaluate
            await ev("()=>{irDoMais('compras');window.open=u=>{window._u=u}}"); await pg.wait_for_timeout(500)
            tx = lambda: ev("document.getElementById('content').innerText")
            t = await tx(); ok('Pilão' in t and 'sempre compramos' in t.lower() and 'Não levar: extraforte' in t, 'a demonstração mostra as marcas')
            if os.environ.get('FOTOS'): await pg.screenshot(path=f"{os.environ['FOTOS']}/marcas-{nome}.png", full_page=True)
            await ev("()=>{state.settings.compras=[];state.settings.marcasCompra={};render()}")
            await pg.fill('#cpNome', 'Café (Alfa, Beta, Gama, Delta), arroz,  feijão'); await pg.press('#cpNome', 'Enter'); await pg.wait_for_timeout(300)
            r = await ev("[listaCompras().map(x=>x.nome),marcasDe(fichaMarca('CAFE'))]"); ok(r == [['Café', 'arroz', 'feijão'], ['Alfa', 'Beta', 'Gama']], f'parênteses dizem as marcas, no máximo 3 {r}')
            alt = await ev("Math.min(...[...document.querySelectorAll('.marca-op')].map(x=>x.getBoundingClientRect().height))"); ok(alt >= 44, f'botões grandes para o dedo ({alt}px)')
            await pg.locator('.marca-op', has_text='Beta').click(); await pg.wait_for_timeout(300); r = await ev("listaCompras()[0]"); t = await tx(); ok(r['ok'] and r['levou'] == 'Beta' and 'Levou Beta, a 2ª opção' in t, 'tocar na marca marca o item e guarda qual foi')
            await ev("marcarCompra(listaCompras()[0].id)"); ok(await ev("!listaCompras()[0].ok&&!('levou' in listaCompras()[0])"), 'desmarcar volta para a lista')
            await pg.locator('.marca-op', has_text='Não tinha').click(); await pg.wait_for_timeout(200); ok('Não tinha nenhuma' in await tx(), 'avisa que não tinha'); await pg.locator('.marca-op', has_text='Alfa').click()
            ok(await ev("!listaCompras()[0].falta"), 'achou depois: o aviso some'); await ev("limparComprados()"); ok(await ev("!listaCompras().some(x=>x.nome==='Café')&&marcasDe(fichaMarca('café')).length===3"), 'saiu da lista e as marcas ficaram')
            await pg.locator('.sempre-op', has_text='Café').click(); await pg.wait_for_timeout(200); ok(await ev("listaCompras().filter(x=>x.nome==='Café').length") == 1, 'comprar de novo num toque'); await pg.locator('.sempre-op', has_text='Café').click(); await pg.wait_for_timeout(200); ok(await ev("listaCompras().filter(x=>x.nome==='Café').length") == 0, 'outro toque tira')
            await ev("editarCompra(listaCompras().find(x=>x.nome==='arroz').id)"); await pg.fill('#fcNome', 'Arroz branco'); await pg.fill('#fc2', 'Só a segunda'); await pg.fill('#fcD', '5 kg'); await pg.fill('#fcNao', '<b>x</b>'); await pg.click('#fcOk'); await pg.wait_for_timeout(300)
            r = await ev("[listaCompras().map(x=>x.nome),marcasCompra()['arroz branco'],!!marcasCompra()['arroz'],document.querySelectorAll('#content b').length&&document.getElementById('content').innerHTML.includes('<b>x</b>')]"); ok('Arroz branco' in r[0] and r[1]['m1'] == 'Só a segunda' and r[1]['d'] == '5 kg' and not r[2] and not r[3], f'editar: muda o nome, não deixa buraco na ordem e texto não vira código')
            await pg.fill('#cpNome', 'ARROZ BRANCO'); await pg.press('#cpNome', 'Enter'); ok(await ev("listaCompras().filter(x=>chaveMarca(x.nome)==='arroz branco').length") == 1, 'não repete item que já está na lista')
            await ev("mandarLista()"); u = await ev("decodeURIComponent(window._u)"); ok('Arroz branco (5 kg)' in u and '1ª Só a segunda' in u, 'manda a lista no WhatsApp com as marcas')
            # dois celulares: ela troca a marca enquanto ele marca o item
            r = await ev("""()=>{const J=x=>JSON.parse(JSON.stringify(x));const base={cafe:{n:'Café',m1:'Alfa',m2:'Beta',m3:'',v:1}},ela=J(base),ele=J(base);ela.cafe.m2='Nova';ele.leite={n:'Leite',v:1};
              const lb=[{id:'1',nome:'Café',ok:false}],l1=J(lb).concat([{id:'2',nome:'Pão',ok:false}]),l2=J(lb);l2[0].ok=true;l2[0].levou='Alfa';return [mesclar3(base,ele,ela),mesclar3(lb,l2,l1),CAMPOS_CASA.includes('marcasCompra')]}""")
            ok(r[0]['cafe']['m2'] == 'Nova' and 'leite' in r[0] and [x['ok'] for x in r[1]] == [True, False] and r[2], 'dois celulares ao mesmo tempo: nada se perde')
            r = await ev("[respostaMascote('como digo qual marca comprar?').texto,respostaMascote('quanto gastei em alimentação?').texto]"); ok('até 3' in r[0] and ('gastou' in r[1] or 'não há compra lançada em Alimentação' in r[1]), 'o Nick explica')
            for w, h in ((320, 568), (430, 932)):
                await pg.set_viewport_size({'width': w, 'height': h}); await ev("render()"); ok(await ev("document.documentElement.scrollWidth<=innerWidth"), f'cabe em {w}')
                await ev("editarCompra(listaCompras()[0].id)"); ok(await ev("document.getElementById('fcOk').getBoundingClientRect().width<=innerWidth"), 'a ficha cabe'); await pg.click('#fcX')
            ok(not erros, f'sem erro {erros[:2]}'); await b.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv.terminate()
print('MARCAS OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
