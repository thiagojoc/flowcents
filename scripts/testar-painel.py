#!/usr/bin/env python3
"""Painel de vendas: aparece só para o dono, nunca para quem divide a casa, e os
números e a baixa do Pix conferem."""
import asyncio, hashlib, json, os, sys, subprocess, time
_p = os.path.dirname(os.path.abspath(__file__))
if subprocess.run('cp "%s/testar-painel.js" /tmp/tp.cjs && node /tmp/tp.cjs "%s/greenn/webhook.gs"' % (_p, os.path.dirname(_p)), shell=True).returncode: print('FALHA servidor'); sys.exit(1)
_src = open(os.path.join(_p, 'testar-convite.py'), encoding='utf-8').read().split('\nasync def rodar()')[0].replace("'PORTA = 8841'", "'PORTA = 8851'")
exec(compile(_src.replace('__file__', repr(os.path.join(_p, 'testar-convite.py'))), 'convite', 'exec'))
import re
_app, _gs = open(os.path.join(RAIZ, 'app/index.html'), encoding='utf-8').read(), open(os.path.join(RAIZ, 'greenn/webhook.gs'), encoding='utf-8').read(); _H = "DONO_DIGITAL = '([0-9a-f]{64})'"
ok(re.search(_H, _app).group(1) == re.search(_H, _gs).group(1), 'app e servidor falam do mesmo dono')
V = lambda em, nome, sit, plano='individual', valor=47: {'em': em, 'nome': nome, 'plano': plano, 'valor': valor, 'liquido': round(valor - valor * .0499 - 1, 2) if valor else 0, 'situacao': sit, 'id': 'v' + em[:10] + nome[:2]}
def dados(): return {'premio': 10, 'vendas': [V('2027-01-10T12:00:00Z', 'Lia', 'problema'), V('2027-01-10T01:30:00Z', 'Marina <b>', 'ativada', 'casal', 57), V('2027-01-08T15:00:00Z', 'Rafael', 'parada'), V('2027-01-05T15:00:00Z', 'Júlia', 'reembolsada'), V('2026-12-25T23:42:00Z', 'Teo', 'parada', 'individual', 0)],
    'indicacoes': [{'codigo': 'ANA7K2', 'nome': 'Ana Lima', 'pix': 'ana@pix', 'itens': [{'venda': '1', 'nome': 'Carla', 'situacao': 'confirmada', 'faltam': 0}, {'venda': '2', 'nome': 'Léo', 'situacao': 'confirmada', 'faltam': 0}, {'venda': '3', 'nome': 'Bia', 'situacao': 'aguardando', 'faltam': 3}]}, {'codigo': 'PAX4TM', 'nome': 'Paulo', 'pix': '', 'itens': [{'venda': '4', 'nome': 'Rui', 'situacao': 'confirmada', 'faltam': 0}]}]}
async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            print(nome); br = await B.launch(); srv = {'d': dados(), 'cai': False, 'pedidos': []}
            async def script(r):
                h = {'Access-Control-Allow-Origin': '*'}
                if 'acao=painel' not in r.request.url: return await r.fulfill(body='ok', headers=h)
                d = json.loads(r.request.post_data); srv['pedidos'].append(d); await asyncio.sleep(.15)
                if srv['cai']: return await r.abort()
                if 'venda' in d:
                    x = srv.get('det'); return await r.fulfill(body=json.dumps({'detalhe': x} if x != 'velho' else srv['d']), headers=h)
                out = srv['d']
                if d.get('pagar'):
                    n = 0
                    for q in out['indicacoes']:
                        for x in q['itens']:
                            if q['codigo'] == d['pagar'] and x['venda'] in d['vendas'] and x['situacao'] == 'confirmada': x['situacao'] = 'paga'; n += 1
                    out = {**out, 'baixas': n}
                await r.fulfill(body=json.dumps(out), headers=h)
            # o mundo inteiro menos o dono (inclusive quem divide a casa)
            c, pg = await nova(br, '2027-01-10T10:00', perm='granted'); await c.route('https://script.google.com/**', script)
            await pg.evaluate('abrirMais()'); await pg.wait_for_timeout(300); a = await pg.locator('#btnPainel').count(); m = await pg.inner_text('#painelMais')
            await pg.evaluate("fecharMais();navigate('painel')"); await pg.wait_for_timeout(600); t = await pg.inner_text('#content'); await pg.evaluate('buscarPainel()'); await pg.wait_for_timeout(300)
            ok(a == 0 and 'Painel de vendas' not in m and 'não está disponível' in t and not srv['pedidos'], 'outra conta não vê o atalho, nem abrindo a tela na marra, nem pergunta ao servidor'); await c.close()
            c, pg = await nova(br, '2027-01-10T10:00', demo=True); await pg.evaluate('abrirMais()'); ok(await pg.locator('#btnPainel').count() == 0, 'não existe na demonstração'); await c.close()
            # o dono
            c, pg = await nova(br, '2027-01-10T10:00', perm='granted'); await c.route('https://script.google.com/**', script); T = lambda: pg.evaluate("document.getElementById('content').innerText.replace(/\\u00a0/g,' ')")
            await pg.evaluate("(async()=>{const o=crypto.subtle.digest.bind(crypto.subtle);crypto.subtle.digest=async(a,b)=>Uint8Array.from(DONO_DIGITAL.match(/../g).map(x=>parseInt(x,16))).buffer;await conferirSeEDono();crypto.subtle.digest=o})()")
            await pg.evaluate('abrirMais()'); await pg.wait_for_timeout(300); await foto(pg, nome + '_pmais'); srv['cai'] = True; await pg.click('#btnPainel'); await pg.wait_for_timeout(800); ok('Tentar de novo' in await T(), 'sem internet: avisa'); srv['cai'] = False; await pg.click('text=Tentar de novo'); await pg.wait_for_timeout(700); t = await T()
            ok('R$ 96,81' in t, 'líquido do mês: 57 e 47 menos a taxa, sem reembolso nem falha'); ok('09/01 às 22h30' in t and 'Marina <b>' in t, 'hora daqui, nome sem virar código'); ok('1 venda precisa de você' in t and 'Cupom 100%' in t and 'Código não usado' in t, 'falha na entrega em destaque; cupom de 100% dito como é'); await foto(pg, nome + '_pvendas')
            F = lambda: pg.evaluate("(document.getElementById('folhaVenda')||{innerText:''}).innerText")
            srv['det'] = {'id': 'v1', 'estado': 'ok', 'compra': [['Nome', 'Marina <b> Souza'], ['E-mail', 'marina.com.um.email.bem.comprido.mesmo@provedorlongo.com.br'], ['Celular', '+55 (82) 99999-0000'], ['CPF ou CNPJ', '111.222.333-44'], ['Rua', 'Rua das Palmeiras Imperiais do Litoral Sul']], 'pedido': [['Venda', '70'], ['Plano', 'Casal']], 'cadastro': [['Nascimento', '04/05/1990']]}
            await pg.click('.vendaLin >> nth=1'); await pg.wait_for_timeout(500); f = await F(); ok(srv['pedidos'][-1].get('venda') == 'v2027-01-10Ma' and 'Marina <b> Souza' in f and '111.222.333-44' in f and '04/05/1990' in f and 'CADASTRO NO APP' in f, 'toque na venda abre tudo o que a pessoa preencheu'); await foto(pg, nome + '_pvenda')
            await pg.evaluate("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async x=>{window.__c=x}}});window.open=u=>{window.__u=u}"); await pg.click('[aria-label="Copiar CPF ou CNPJ"]'); await pg.click('#vendaZap'); ok(await pg.evaluate("window.__c==='111.222.333-44'&&window.__u==='https://wa.me/5582999990000'"), 'copia o dado e abre o WhatsApp dela')
            for w in (320, 390): await pg.set_viewport_size({'width': w, 'height': 700}); await pg.wait_for_timeout(150); ok(await pg.evaluate("[...document.querySelectorAll('#folhaVenda *')].every(e=>{const b=e.getBoundingClientRect();return b.right<=innerWidth+1&&b.left>=-1})&&[...document.querySelectorAll('#folhaVenda button')].every(b=>b.offsetHeight>=44)"), f'folha cabe em {w}')
            n = len(srv['pedidos']); await pg.click('#folhaVenda [aria-label="Fechar"]'); await pg.click('.vendaLin >> nth=1'); await pg.wait_for_timeout(200); ok(len(srv['pedidos']) == n and 'Marina' in await F(), 'abrir de novo não busca outra vez'); await pg.keyboard.press('Escape'); ok(await F() == '', 'Esc fecha')
            srv['det'] = {'id': 'x', 'estado': 'nao usou', 'compra': [['Nome', 'Rafael']], 'pedido': [], 'cadastro': []}; await pg.click('.vendaLin >> nth=2'); await pg.wait_for_timeout(400); f = await F(); ok('Ainda não usou o código' in f and await pg.locator('#vendaZap').is_disabled(), 'sem cadastro e sem celular: diz e desliga o botão'); await pg.mouse.click(200, 10); ok(await F() == '', 'tocar fora fecha')
            srv['cai'] = True; await pg.click('.vendaLin >> nth=3'); await pg.wait_for_timeout(500); a = await F(); srv['cai'] = False; srv['det'] = None; await pg.click('#folhaVenda >> text=Tentar de novo'); await pg.wait_for_timeout(400); b = await F(); srv['det'] = 'velho'; await pg.click('#folhaVenda >> text=Tentar de novo'); await pg.wait_for_timeout(400); ok('Não consegui buscar' in a and 'Não achei' in b and 'Não consegui buscar' in await F(), 'sem internet, venda sumida e servidor antigo: avisa sem quebrar'); await pg.evaluate('fecharVenda()')
            await pg.click('[aria-label="Mês anterior"]'); await pg.wait_for_timeout(200); t = await T(); ok('Dezembro 2026' in t and 'R$ 0,00' in t, 'mês anterior'); await pg.click('[aria-label="Próximo mês"]'); await pg.wait_for_timeout(200)
            await pg.click('[role=tab]:has-text("Indicações")'); await pg.wait_for_timeout(300); t = await T(); ok('R$ 30,00' in t and '2 amigos: Carla, Léo' in t and 'Ainda não informou' in t, 'para pagar confere'); await foto(pg, nome + '_pind')
            await pg.evaluate("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async x=>{window.__c=x}}})"); await pg.click('text=Copiar Pix >> nth=0'); ok(await pg.evaluate('window.__c') == 'ana@pix' and await pg.locator('button:has-text("Copiar Pix")').nth(1).is_disabled(), 'copia a chave; sem chave, botão desligado')
            n = len(srv['pedidos']); await pg.click('text=Já paguei >> nth=0'); await pg.wait_for_timeout(200); await pg.click('#folhaConfirma [data-r="0"]'); await pg.wait_for_timeout(200); ok(len(srv['pedidos']) == n, 'cancelar não dá baixa')
            await pg.click('text=Já paguei >> nth=0'); await pg.wait_for_timeout(200); await pg.click('#folhaConfirma [data-r="1"]'); await pg.wait_for_timeout(700); t = await T(); ok(srv['pedidos'][-1].get('vendas') == ['1', '2'] and 'R$ 20,00' in t and '2 amigos' not in t and 'Confirma em 3 dias' in t, 'baixa só das duas confirmadas')
            srv['cai'] = True; await pg.click('text=Já paguei >> nth=0'); await pg.wait_for_timeout(200); await pg.click('#folhaConfirma [data-r="1"]'); await pg.wait_for_timeout(700); ok('Paulo' in await T() and 'números de antes' in await T(), 'baixa sem internet: nada some e avisa'); srv['cai'] = False
            srv['d'] = {'premio': 10, 'vendas': [], 'indicacoes': []}; await pg.evaluate("irDoMais('painel')"); await pg.wait_for_timeout(700); a = await T(); await pg.evaluate("trocarAbaPainel('vendas')"); await pg.wait_for_timeout(200); ok('Ninguém indicou' in a and 'Nenhuma venda ainda' in await T(), 'vazio com texto próprio')
            srv['d'] = dados(); await pg.evaluate("irDoMais('painel')"); await pg.wait_for_timeout(700)
            for w in (320, 360):
                await pg.set_viewport_size({'width': w, 'height': 700})
                for a in ('vendas', 'indicacoes'): await pg.evaluate("a=>trocarAbaPainel(a)", a); await pg.wait_for_timeout(200); ok(await pg.evaluate("document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('#telaPainel *')].every(e=>e.getBoundingClientRect().right<=innerWidth+1&&(e.children.length||e.scrollWidth<=e.clientWidth+1||getComputedStyle(e).display==='inline'))"), f'{a} cabe em {w}')
            srv['det'] = {'id': 'x', 'estado': 'ok', 'compra': [['Nome', 'Zeca']], 'pedido': [], 'cadastro': []}; await pg.evaluate("trocarAbaPainel('vendas')"); await pg.wait_for_timeout(200); await pg.click('.vendaLin >> nth=0'); await pg.wait_for_timeout(400); await pg.evaluate("(async()=>{_currentUser={..._currentUser,email:'outra@x.com'};await conferirSeEDono()})()"); await pg.wait_for_timeout(300); ok(await pg.evaluate("_painel===null&&!_souDono&&!document.getElementById('folhaVenda')&&!Object.keys(_vendasVistas).length") and 'não está disponível' in await T(), 'trocou de conta: os números somem')
            ok(not pg.erros, f'sem erro {pg.erros[:2]}'); await c.close(); await br.close()
srv_ = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv_.terminate()
print('PAINEL OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
