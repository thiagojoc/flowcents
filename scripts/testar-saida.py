#!/usr/bin/env python3
"""Sair da conta não pode perder lançamento que ainda não subiu, e nenhuma trava
(PIN, "esqueci a senha", Face ID) pode sair da frente antes de a conta sair."""
import asyncio, os, subprocess, sys
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUTH = "export const signOut=async()=>{await window._antesDeSair();await window.marca('_saiu','1')};export const onAuthStateChanged=()=>{};export const getAuth=()=>({});"
PREPARA = """([rede])=>{
  _casaId='casa1'; _currentUser={uid:'u1',email:'x@x.x'}; _casaEstado='ok'; _abriuRapido=false; _loginConfirmado=true; localStorage.setItem('ff_nuvem_casa','casa1'); localStorage.setItem('ff_dono','u1'); localStorage.setItem('ff_abriu_ok','u1');
  state.transactions=[]; saveTxLocally(); localStorage.removeItem(NUVEM_IDS_KEY); localStorage.removeItem(NUVEM_APAGAR_KEY);
  window._rede=rede; window._nuvem={}; window._doc={}; const cai=async()=>{ if(_rede==='sem') await new Promise(()=>{}); if(_rede==='nega') throw Object.assign(Error('sem permissão'),{code:'permission-denied'}); await new Promise(r=>setTimeout(r,60)); };
  const fb={db:{},doc:(...p)=>({id:p[p.length-1]}),collection:()=>({}),deleteField:()=>0,getDoc:async()=>{if(_rede!=='ok')throw Error('offline');return {exists:()=>true,data:()=>_doc}},
    getDocs:async()=>{if(_rede!=='ok')throw Error('offline');return {forEach:f=>Object.entries(_nuvem).forEach(([id,itens])=>f({id,data:()=>({itens})}))}},
    setDoc:async(r,d)=>{await cai();if(d.itens)Object.assign(_nuvem[r.id]=_nuvem[r.id]||{},d.itens)},updateDoc:cai,runTransaction:async(db,f)=>{if(_rede!=='ok')throw Error('offline');let g;const r=await f({get:async()=>({exists:()=>true,data:()=>_doc}),set:(a,o)=>{g=o}});await cai();if(g)Object.assign(_doc,g);return r}};
  window._fbInit=async()=>fb; window._getAuth=async()=>({}); window.syncTx=async()=>{}; window.avisarMovimentacao=()=>{}; window.checkBudgetAlertsPush=()=>{};
  window._antesDeSair=async()=>{await marca('_travaNaHora',JSON.stringify([!!document.getElementById('pinTela'),!!document.getElementById('telaTrava'),!!localStorage.getItem('ff_pin')]));await marca('_subiu',JSON.stringify(Object.values(_nuvem).flatMap(m=>Object.values(m).map(t=>t.value))));let g='0';for(let i=0;i<localStorage.length;i++)if((localStorage.getItem(localStorage.key(i))||'').includes('47.5'))g='1';await marca('_guardado',g)};
  window.limparDadosDaConta=()=>{marca('_limpou','1')}; const tira=localStorage.removeItem.bind(localStorage); localStorage.removeItem=k=>{marca('tirou:'+k,'1');tira(k)};
}"""
LANCA = "()=>{saveTx({type:'expense',value:47.5,description:'teste',category:'outros',person:'eu',date:todayStr(),paymentMethod:'pix'}); }"
async def main():
    ruim = 0
    def confere(nome, ok, extra=''):
        nonlocal ruim
        print('ok    ' if ok else 'FALHA ', nome, '' if ok else extra); ruim += not ok
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8804', '-d', RAIZ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch()
            async def abre(rede):
                c = await b.new_context(viewport={'width': 390, 'height': 760}, timezone_id='America/Maceio'); g = await c.new_page(); g.m = {}
                await g.expose_function('marca', lambda k, v: g.m.__setitem__(k, v))
                await g.route('**/firebase-auth.js', lambda r: r.fulfill(content_type='text/javascript', headers={'Access-Control-Allow-Origin': '*'}, body=AUTH))
                for _ in range(40):
                    try: await g.goto('http://127.0.0.1:8804/app/?demo=1&limpo=1'); break
                    except Exception: await asyncio.sleep(.25)
                await g.wait_for_timeout(2000); await g.evaluate(PREPARA, [rede]); return g
            async def toca(g, texto):
                await g.locator('button:visible', has_text=texto).last.click(timeout=15000)
            async def saiu(g):
                for _ in range(150):
                    if '_saiu' in g.m: await asyncio.sleep(.5); return True
                    await asyncio.sleep(.1)
                return False
            # com internet: espera subir e só então limpa
            g = await abre('ok'); await g.evaluate(LANCA); await g.evaluate("()=>{doLogout()}"); await toca(g, 'Sim, sair')
            foi = await saiu(g); confere('com internet, sai com o lançamento na nuvem', foi and '47.5' in g.m.get('_subiu', '') and '_limpou' in g.m)
            for rede in ('sem', 'nega'):
                rot = 'sem internet' if rede == 'sem' else 'nuvem recusando'
                g = await abre(rede); await g.evaluate(LANCA); await g.evaluate("()=>{doLogout()}"); await toca(g, 'Sim, sair'); await toca(g, 'Ficar e esperar')
                await g.wait_for_timeout(300); confere(rot + ', escolher ficar não sai', '_saiu' not in g.m and await g.evaluate("state.transactions.some(t=>t.value===47.5)"))
                await g.evaluate("()=>{doLogout()}"); await toca(g, 'Sim, sair'); await toca(g, 'Sair e deixar')
                foi = await saiu(g); confere(rot + ', sair guarda o lançamento no aparelho', foi and '_limpou' not in g.m and g.m.get('_guardado') == '1' and 'tirou:ff_abriu_ok' in g.m)
            # PIN esquecido
            g = await abre('ok'); await g.evaluate("async()=>{localStorage.setItem('ff_pin',await hashPin('1234'));pedirPin()}"); await toca(g, 'Esqueci a senha'); await g.wait_for_timeout(300)
            if '--foto' in sys.argv: await g.screenshot(path='/tmp/s_pin.png')
            await toca(g, 'Cancelar'); await g.wait_for_timeout(300); confere('esqueci o PIN e cancelei: continua travado', await g.evaluate("!!document.getElementById('pinTela')&&temPin()"))
            await toca(g, 'Esqueci a senha'); await toca(g, 'Confirmar'); foi = await saiu(g); confere('esqueci o PIN: sai com a trava ainda na frente', foi and g.m.get('_travaNaHora') == '[true,false,true]', g.m.get('_travaNaHora'))
            # errou e já digitou de novo: conta uma tentativa por senha, não por número
            g = await abre('ok'); await g.evaluate("async()=>{localStorage.setItem('ff_pin',await hashPin('1234'));localStorage.removeItem('ff_pin_erros');pedirPin();for(const n of '99999')await teclaPin(n)}")
            confere('número tocado logo depois do erro não gasta tentativa', await g.evaluate("localStorage.getItem('ff_pin_erros')") == '1'); await g.evaluate("(async()=>{for(const n of 'x1234')await teclaPin(n)})()"); await g.wait_for_timeout(1200); confere('e a senha certa em seguida abre', await g.evaluate("!document.getElementById('pinTela')"))
            # cinco erros
            g = await abre('ok'); await g.evaluate("async()=>{localStorage.setItem('ff_pin',await hashPin('1234'));pedirPin()}")
            for _ in range(5):
                for n in '9999': await g.evaluate("n=>teclaPin(n)", n)
                await g.wait_for_timeout(500)
            foi = await saiu(g); confere('cinco PINs errados: sai sem dar para cancelar', foi and g.m.get('_travaNaHora') == '[true,false,true]', g.m.get('_travaNaHora'))
            # cadeado: abre com a senha certa, treme com a errada e fecha ao criar
            g = await abre('ok'); cad = "[...document.querySelector('#pinTela .cadeado').classList].join()"
            async def digita(x):
                for n in x: await g.evaluate("n=>teclaPin(n)", n)
            await g.evaluate("criarPin()"); aberto = await g.evaluate(cad); await digita('1234'); await g.wait_for_timeout(300); await digita('1234'); await g.wait_for_timeout(250); fechou = await g.evaluate(cad); await g.wait_for_timeout(900)
            confere('criar senha: cadeado aberto que se fecha', 'aberto' in aberto and 'aberto' not in fechou and await g.evaluate("!document.getElementById('pinTela')&&temPin()"), [aberto, fechou])
            await g.evaluate("pedirPin()"); await digita('9999'); await g.wait_for_timeout(200); e1 = await g.evaluate(cad); await g.wait_for_timeout(1000); await digita('1234'); await g.wait_for_timeout(250); e2 = await g.evaluate(cad); await digita('5'); await g.wait_for_timeout(900)
            confere('senha errada treme, certa abre e sai', 'errou' in e1 and 'aberto' not in e1 and 'aberto' in e2 and await g.evaluate("!document.getElementById('pinTela')&&_pinDigitado===''"), [e1, e2])
            await g.evaluate("(async()=>{pedirPin();for(const n of '1234')await teclaPin(n);pedirPin()})()"); await g.wait_for_timeout(1200); confere('pedir de novo no meio da abertura não deixa o app aberto', await g.evaluate("!!document.getElementById('pinTela')&&!document.getElementById('pinTela').dataset.saindo"))
            # Face ID
            g = await abre('sem'); await g.evaluate("()=>{localStorage.setItem('ff_faceid','x');mostrarTrava()}"); await g.wait_for_timeout(400); await toca(g, 'Entrar com e-mail e senha'); await toca(g, 'Sim, desligar')
            foi = await saiu(g); confere('Face ID sem internet: sai com a trava ainda na frente', foi and '[false,true' in (g.m.get('_travaNaHora', '')))
            await b.close()
    finally: srv.kill()
    print('FALHOU' if ruim else 'SAÍDA OK'); sys.exit(bool(ruim))
asyncio.run(main())
