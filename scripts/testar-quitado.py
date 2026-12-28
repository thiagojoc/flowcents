#!/usr/bin/env python3
"""Todas as contas do mês pagas: o Nick dá os parabéns depois de 30 minutos, uma
vez só, e o app pede o aviso no celular. Marcar sem querer não dispara nada."""
import asyncio, os, subprocess, sys, time
_p = os.path.dirname(os.path.abspath(__file__)); _r = os.path.dirname(_p)
if subprocess.run(['sh', '-c', 'cp "%s/testar-quitado.js" /tmp/tq.cjs && node /tmp/tq.cjs "%s/scripts/check-and-notify.mjs" "%s/app/index.html"' % (_p, _r, _r)]).returncode: print('FALHA servidor'); sys.exit(1)
_src = open(os.path.join(_p, 'testar-convite.py'), encoding='utf-8').read().split('\nasync def rodar()')[0].replace("'PORTA = 8841'", "'PORTA = 8853'")
exec(compile(_src.replace('__file__', repr(os.path.join(_p, 'testar-convite.py'))), 'convite', 'exec'))
BAL = "(document.getElementById('ffNicoBalao')||{}).innerText||''"
async def passa(pg, minutos): await pg.evaluate("m=>{const q=JSON.parse(localStorage.getItem('ff_quitado')||'{}');for(const k in q)q[k].em-=m*60000;localStorage.setItem('ff_quitado',JSON.stringify(q))}", minutos)
async def paga(pg, i): await pg.evaluate("i=>{toggleFixedPaid(i)}", i); await pg.wait_for_timeout(700)
async def limpa(pg): await pg.evaluate("['mesQuitado','convConvite','ffNicoBalao'].forEach(i=>document.getElementById(i)?.remove());document.querySelectorAll('[id^=folha]').forEach(e=>e.remove());state.view='dashboard';render()"); await pg.wait_for_timeout(300)
async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            print(nome); br = await B.launch(); duas = [conta('a', 'Luz', 10), conta('b', 'Agua', 10)]
            c, pg = await nova(br, '2027-01-10T10:00', perm='granted', contas=duas); casa = lambda: pg.b.d['casas/c1']
            await pg.evaluate("talvezPedirAvaliacao=()=>{};1"); await paga(pg, 'a'); ok('quitadoAviso' not in casa(), 'uma paga de duas: nada')
            await limpa(pg); await paga(pg, 'b'); await pg.wait_for_timeout(800); q = casa().get('quitadoAviso') or {}; ok(q.get('mes') == '2027-01' and q.get('esperando') is True, f'última conta: pede o aviso ao servidor {q}')
            ok(await pg.locator('#mesQuitado').count() == 1 and 'honrar' not in await pg.inner_text('body'), 'na hora só o troféu, como já era')
            await limpa(pg); await passa(pg, 29); await limpa(pg); ok('Parabéns' not in await pg.evaluate(BAL), '29 minutos: o Nick ainda espera')
            await paga(pg, 'b'); await pg.wait_for_timeout(600); ok(casa()['quitadoAviso']['esperando'] is False, 'desmarcou: cancela o aviso'); await limpa(pg); await passa(pg, 60); await limpa(pg); ok('Parabéns' not in await pg.evaluate(BAL), 'e o Nick não fala nada')
            await paga(pg, 'b'); await pg.wait_for_timeout(600); await limpa(pg); ok(casa()['quitadoAviso']['esperando'] is True, 'marcou de novo: pede outra vez')
            await pg.evaluate("state.view='history';render()"); await passa(pg, 31); await pg.evaluate("nicoDaParabens()"); ok('Parabéns' not in await pg.evaluate(BAL), 'fora do Início não interrompe'); await pg.evaluate("state.view='dashboard';const f=document.createElement('div');f.id='folhaX';document.body.appendChild(f);nicoDaParabens()"); ok('Parabéns' not in await pg.evaluate(BAL), 'com janela aberta, espera'); await limpa(pg); t = await pg.evaluate(BAL)
            ok(t.startswith('Parabéns, Ana! ') and await pg.evaluate("fraseQuitado('2027-01')") in t, f'30 minutos: o Nick dá os parabéns pelo nome {t[:60]!r}'); await foto(pg, f'{nome}_quitado')
            await pg.wait_for_timeout(9500); ok('Parabéns' in await pg.evaluate(BAL), 'fica até a pessoa fechar'); r = await pg.evaluate("(()=>{const b=document.getElementById('ffNicoBalao').getBoundingClientRect();return [b.left>=0,b.top>=0,b.right<=innerWidth,b.bottom<=innerHeight]})()"); ok(all(r), f'cabe na tela {r}')
            await pg.click('#ffNicoBalao button'); ok(await pg.locator('#ffNicoBalao').count() == 0, 'fecha no x'); await pg.evaluate('render()'); await pg.wait_for_timeout(2300); ok(await pg.evaluate(BAL) == '', 'não repete nem puxa outro assunto no mesmo dia')
            ok(not pg.erros, f'sem erro {pg.erros[:2]}'); await c.close()
            c, pg = await nova(br, '2027-01-10T10:00', perm='granted', contas=duas, w=320, h=568); await paga(pg, 'a'); await limpa(pg); await paga(pg, 'b'); await limpa(pg); await passa(pg, 31); await limpa(pg)
            r = await pg.evaluate("(()=>{const b=document.getElementById('ffNicoBalao').getBoundingClientRect();return [b.left>=0,b.top>=0,b.right<=innerWidth,b.bottom<=innerHeight]})()"); ok(all(r), f'cabe no celular pequeno {r}'); await foto(pg, f'{nome}_quitado320'); await c.close()
            c, pg = await nova(br, '2027-01-10T10:00', contas=duas); await pg.evaluate("window.__up=_fbDb.updateDoc;_fbDb.updateDoc=async()=>{throw Error('sem rede')};1"); await paga(pg, 'a'); await limpa(pg); await paga(pg, 'b'); await limpa(pg); ok('quitadoAviso' not in pg.b.d['casas/c1'] and not pg.erros, 'sem internet: não quebra')
            await pg.evaluate("_fbDb.updateDoc=window.__up;conferirQuitado();1"); await pg.wait_for_timeout(600); ok((pg.b.d['casas/c1'].get('quitadoAviso') or {}).get('esperando') is True, 'a internet voltou: pede o aviso'); await c.close()
            c, pg = await nova(br, '2027-01-10T10:00', contas=duas); await pg.evaluate("state.month='2026-12';state.view='contas';render()"); await paga(pg, 'a'); await paga(pg, 'b'); await pg.wait_for_timeout(500); ok((pg.b.d['casas/c1'].get('quitadoAviso') or {}).get('mes') == '2026-12', 'terminou o mês passado atrasado: também vale'); await c.close()
            c, pg = await nova(br, '2027-01-10T10:00', contas=duas, demo=True); ok(not pg.erros and pg.b.d['casas/c1'].get('quitadoAviso') is None, 'demonstração não grava nada'); await c.close()
            await br.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv.terminate()
print('QUITADO OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
