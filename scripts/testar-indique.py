#!/usr/bin/env python3
"""Indique e ganhe no app e no site: o link do amigo segue até a compra, o código
aparece no cadastro, a tela diz a verdade e a falta de internet não estraga nada."""
import asyncio, json, os, sys, subprocess, time
_p = os.path.dirname(os.path.abspath(__file__))
if subprocess.run('cp "%s/testar-indique.js" /tmp/ti.cjs && node /tmp/ti.cjs "%s/greenn/webhook.gs"' % (_p, os.path.dirname(_p)), shell=True).returncode: print('FALHA servidor'); sys.exit(1)
_src = open(os.path.join(_p, 'testar-convite.py'), encoding='utf-8').read().split('\nasync def rodar()')[0].replace("'PORTA = 8841'", "'PORTA = 8849'")
exec(compile(_src.replace('__file__', repr(os.path.join(_p, 'testar-convite.py'))), 'convite', 'exec'))
async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            print(nome); br = await B.launch()
            # site
            c = await br.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); g = await c.new_page(); L = lambda: g.evaluate("[...document.querySelectorAll('[data-compra]')].map(a=>a.href)")
            U = f'http://localhost:{PORTA}/'
            await g.goto(U); h = await L(); ok(h and all('utm' not in x for x in h), 'site sem indicação: link de compra normal')
            await g.goto(U + '?i=ana7k2'); h = await L(); ok(all(x.endswith('?utm_source=indicacao&utm_content=ind-ANA7K2') and 'payfast.greenn.com.br/2125' in x for x in h), f'link do amigo segue para a compra {h[:1]}')
            await g.goto(U); h = await L(); ok(all('ind-ANA7K2' in x for x in h), 'voltou outro dia sem o link: continua valendo')
            await g.goto(U + '?i=%22%3E%3Cimg'); h = await L(); ok(all('ind-ANA7K2' in x for x in h), 'código torto é ignorado'); await c.close()
            # app
            srv = {'r': {'codigo': 'THIAGX', 'pix': '', 'itens': [], 'valor': 10, 'dias': 7}, 'cai': False, 'pedidos': []}
            async def script(r):
                if 'acao=indique' not in r.request.url: return await r.fulfill(body='ok', headers={'Access-Control-Allow-Origin': '*'})
                d = json.loads(r.request.post_data); srv['pedidos'].append(d); await asyncio.sleep(.2)
                if srv['cai']: return await r.abort()
                if d.get('so'): return await r.fulfill(body=json.dumps({'quem': 'ok'}), headers={'Access-Control-Allow-Origin': '*'})
                if 'pix' in d: srv['r']['pix'] = d['pix']
                await r.fulfill(body=json.dumps(srv['r']), headers={'Access-Control-Allow-Origin': '*'})
            c, pg = await nova(br, '2027-01-10T10:00', perm='granted'); await c.route('https://script.google.com/**', script); T = lambda: pg.inner_text('#content')
            await pg.evaluate("abrirMais()"); await pg.wait_for_timeout(300); m = await pg.inner_text('#painelMais'); ok('Indique e ganhe' in m and 'R$ 10 no Pix' in m.replace('\xa0', ' ') and 'Indicar o FlowCents para' not in m, 'está no Mais'); await foto(pg, nome + '_mais')
            srv['cai'] = True; await pg.click('#maisBlocos button >> nth=0'); await pg.wait_for_timeout(900); ok('Tentar de novo' in await T(), 'sem internet: avisa e deixa tentar'); srv['cai'] = False; await pg.click('text=Tentar de novo'); await pg.wait_for_timeout(900); t = await T(); ok('THIAGX' in t and 'A RECEBER' not in t.upper(), 'mostra o código; sem indicação, sem quadro vazio'); await foto(pg, nome + '_vazio')
            await pg.evaluate("Object.defineProperty(navigator,'share',{configurable:true,value:async x=>{window.__sh=x}})"); await pg.click('text=Mandar para um amigo'); await pg.wait_for_timeout(300); ok((await pg.evaluate('window.__sh')).get('text', '').endswith('decidir: https://flowcents.com.br/?i=THIAGX'), 'a mensagem leva o link da pessoa')
            srv['r']['itens'] = [{'nome': 'Rafael <b>', 'situacao': 'aguardando', 'faltam': 1}, {'nome': 'Carla', 'situacao': 'confirmada', 'faltam': 0}, {'nome': 'Léo', 'situacao': 'confirmada', 'faltam': 0}, {'nome': 'Bia', 'situacao': 'paga', 'faltam': 0}, {'nome': 'Caio', 'situacao': 'cancelada', 'faltam': 0}]
            await pg.evaluate("irDoMais('indique')"); await pg.wait_for_timeout(900); t = (await T()).replace('\xa0', ' '); ok('R$ 20,00' in t and t.count('R$ 10,00') == 2 and 'Confirma em 1 dia\n' in t and 'Rafael <b>' in t and 'Cancelada' in t, 'somas e situações certas'); await foto(pg, nome + '_cheio')
            await pg.click('text=Informar'); await pg.wait_for_selector('#caixaValor'); await pg.fill('#caixaValor input', 'thi@x.com'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(1200); ok('thi@x.com' in await T() and srv['pedidos'][-1].get('pix') == 'thi@x.com', 'guarda a chave Pix')
            await pg.evaluate("abrirMais()"); await pg.wait_for_timeout(200); ok('R$ 20,00 para receber' in (await pg.inner_text('#painelMais')).replace('\xa0', ' '), 'o Mais avisa quanto tem para receber'); await pg.evaluate('fecharMais()')
            srv['cai'] = True; await pg.evaluate("(async()=>{guardarQuemIndicou('ana7k2');await contarQuemIndicou()})()"); fica = await pg.evaluate("localStorage.getItem('fc_indica')"); srv['cai'] = False; await pg.evaluate('contarQuemIndicou()'); await pg.wait_for_timeout(500); ok(fica and await pg.evaluate("localStorage.getItem('fc_indica')") is None and srv['pedidos'][-1].get('quem') == 'ANA7K2', 'quem indicou: tenta de novo até o servidor responder')
            for w in (320, 360): await pg.set_viewport_size({'width': w, 'height': 700}); await pg.evaluate("irDoMais('indique')"); await pg.wait_for_timeout(500); ok(await pg.evaluate("document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('#telaIndique *')].every(e=>e.getBoundingClientRect().right<=innerWidth+1)"), f'cabe em {w}')
            await foto(pg, nome + '_360'); ok(not pg.erros, f'sem erro {pg.erros[:2]}'); await c.close()
            # cadastro
            c, pg = await nova(br, '2027-01-10T10:00'); r = await pg.evaluate("(()=>{localStorage.setItem('fc_indica',JSON.stringify({c:'ANA7K2',em:Date.now()}));document.getElementById('login-screen').classList.remove('hidden');document.getElementById('loginCard').style.display='';if(_modoLogin!=='criar')alternarModoLogin();const a=getComputedStyle(document.getElementById('loginIndica').closest('.login-input-wrap')).display;_passoCad=5;mostrarPassoCadastro();const e=document.getElementById('loginIndica');return [a,getComputedStyle(e.closest('.login-input-wrap')).display!=='none',e.value]})()"); ok(r == ['none', True, 'ANA7K2'], f'cadastro: só no último passo e já preenchido {r}'); await c.close()
            c, pg = await nova(br, '2027-01-10T10:00', demo=True); await pg.evaluate("irDoMais('indique')"); await pg.wait_for_timeout(400); t = await pg.inner_text('#content'); ok('ANA7K2' in t and 'Rafael' in t and not pg.erros, 'funciona na demonstração'); await c.close(); await br.close()
srv_ = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv_.terminate()
print('INDIQUE OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
