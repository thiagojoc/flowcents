#!/usr/bin/env python3
"""Chaves de Ajustes: Face ID, som e lembretes. A chave mostra o estado real, e
desligar lembretes tira o aparelho da lista de envio, com ou sem internet."""
import asyncio, os, sys, subprocess, time
_p = os.path.dirname(os.path.abspath(__file__)); _args = sys.argv[1:]
_src = open(os.path.join(_p, 'testar-convite.py'), encoding='utf-8').read().split('\nasync def rodar()')[0].replace("'PORTA = 8841'", "'PORTA = 8847'")
exec(compile(_src.replace('__file__', repr(os.path.join(_p, 'testar-convite.py'))), 'convite', 'exec'))
CH = lambda t: f'#content [role=switch]:has-text("{t}")'
async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            print(nome); br = await B.launch()
            c, pg = await nova(br, '2027-01-10T10:00')
            async def ajustes(): await pg.evaluate("irDoMais('settings')"); await pg.wait_for_timeout(400)
            async def est(t): return await pg.locator(CH(t)).first.get_attribute('aria-checked')
            async def toca(t, ms=1500): await pg.locator(CH(t)).first.click(); await pg.wait_for_timeout(ms)
            tk = lambda: pg.b.d['users/u1'].get('fcmTokens') or []
            await ajustes(); ok(await est('Som do app') == 'true' and await est('Lembretes neste') == 'false' and await est('Pedir Face ID') == 'false', 'estado inicial certo')
            await foto(pg, nome + '_ajustes')
            await toca('Som do app', 400); ok(await est('Som do app') == 'false' and not await pg.evaluate('somLigado()') and await pg.locator('#volSom').count() == 0, 'som desliga e some o volume')
            await pg.locator(CH('Som do app')).focus(); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(400); ok(await est('Som do app') == 'true', 'liga pelo teclado')
            await toca('Lembretes neste', 2000); await pg.evaluate("fecharFolhaAviso()"); ok(tk() == ['tok-novo'] and await est('Lembretes neste') == 'true', f'ligar registra o aparelho {tk()}')
            await toca('Lembretes neste'); ok(tk() == [] and await est('Lembretes neste') == 'false', f'desligar tira o aparelho da lista {tk()}')
            await pg.evaluate("initNotifications()"); await pg.wait_for_timeout(700); ok(tk() == [], 'abrir de novo não religa sozinho'); await cadastra(pg, 'Luz', 20); ok(await folha(pg) == '', 'quem desligou não é convidado'); await ajustes()
            await toca('Lembretes neste', 2000); await pg.evaluate("fecharFolhaAviso()"); ok(tk() == ['tok-novo'] and await est('Lembretes neste') == 'true', 'religa')
            pg.b.fora = True; await toca('Lembretes neste', 1500); ficou = tk(); pg.b.fora = False; await pg.evaluate("initNotifications()"); await pg.wait_for_timeout(1200); ok(await est('Lembretes neste') == 'false' and tk() == [], f'sem internet, termina quando volta {ficou} {tk()}')
            await pg.evaluate("()=>{window.faceIdDisponivel=async()=>true;Object.defineProperty(navigator,'credentials',{configurable:true,value:{create:async()=>{if(window.__nega)throw Object.assign(Error('x'),{name:'NotAllowedError'});return{rawId:new Uint8Array([1,2,3]).buffer}}}})}")
            await pg.evaluate("window.__nega=1"); await toca('Pedir Face ID', 500); ok(await est('Pedir Face ID') == 'false', 'Face ID cancelado: a chave continua desligada')
            await pg.evaluate("window.__nega=0"); await toca('Pedir Face ID', 500); ok(await est('Pedir Face ID') == 'true' and await pg.evaluate('faceIdLigado()'), 'Face ID liga'); await foto(pg, nome + '_face')
            await toca('Pedir Face ID', 500); ok(await est('Pedir Face ID') == 'false' and not await pg.evaluate('faceIdLigado()'), 'Face ID desliga')
            pg.b.d['users/u1']['codigosTeste'] = [{'codigo': 'TESTE1', 'plano': 'casal'}, {'codigo': 'TESTE2', 'plano': 'individual'}]; pg.b.d['licencas/TESTE1'] = {'plano': 'casal'}; pg.b.d['licencas/TESTE2'] = {'plano': 'individual', 'usadaPor': 'x'}
            await pg.evaluate("()=>{window.__e=[];const o=registrarErro;window.registrarErro=(a,e)=>{__e.push(a+': '+(e&&e.message));o(a,e)}}")
            await pg.evaluate("async()=>{navigate('settings');for(let i=0;i<8;i++){await new Promise(r=>setTimeout(r,25));render()}}"); await pg.wait_for_timeout(900)
            er = await pg.evaluate('window.__e'); tx = await pg.inner_text('#content'); ok(not er and tx.count('TESTE1') == 1 and tx.count('TESTE2') == 1, f'códigos de teste com a tela se redesenhando no meio {er[:2]}')
            t = await pg.evaluate('''async()=>{const ruins=[];addEventListener('unhandledrejection',e=>ruins.push(textoDoErro(e.reason)));const no=()=>Promise.reject(new DOMException('Failed to start the audio device','InvalidStateError'));
              const velho=_audioCtx; _audioCtx=new Proxy({},{get:(o,k)=>k==='state'?'interrupted':k==='resume'?no:k==='currentTime'?0:()=>new Proxy(function(){}, {get:()=>()=>({connect(){}})})});
              document.dispatchEvent(new Event('visibilitychange')); await new Promise(r=>setTimeout(r,300)); _audioCtx=velho;
              return [ruins, textoDoErro(new DOMException('x','InvalidStateError')), textoDoErro({code:'permission-denied',message:'y'}), textoDoErro(new TypeError('z')), textoDoErro(null)]}''')
            ok(t == [[], 'InvalidStateError: x', 'permission-denied', 'z', 'erro'], f'iPhone recusa religar o som: sem erro solto {t}')
            await pg.evaluate("()=>{Object.defineProperty(navigator,'share',{configurable:true,value:async x=>{window.__sh=x}});_indique={codigo:'THIAGX',pix:'',itens:[]};indicarAmigo()}"); await pg.wait_for_timeout(200); sh = await pg.evaluate('window.__sh')
            await pg.evaluate("()=>{Object.defineProperty(navigator,'share',{configurable:true,value:undefined});window.open=u=>{window.__u=u};indicarAmigo()}"); await pg.wait_for_timeout(300); await pg.click('#folhaEscolha button >> nth=0'); await pg.wait_for_timeout(200)
            ok(list(sh) == ['text'] and sh['text'].startswith('Tô usando o app *FlowCents* pra') and sh['text'].count('\n\n') == 2 and sh['text'].endswith('decidir: https://flowcents.com.br/?i=THIAGX') and await pg.evaluate("decodeURIComponent(window.__u.split('text=')[1])") == sh['text'], 'mensagem de indicar: três parágrafos e o link, igual no compartilhar e no WhatsApp')
            ok(not pg.erros, f'sem erro {pg.erros[:2]}'); await c.close()
            c, pg = await nova(br, '2027-01-10T10:00', perm='denied'); await pg.evaluate("irDoMais('settings')"); await pg.wait_for_timeout(400); await pg.locator(CH('Lembretes neste')).click(); await pg.wait_for_timeout(500); ok('bloqueando' in await folha(pg), 'celular bloqueou: explica como liberar'); await c.close(); await br.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv.terminate()
print('CHAVES OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
