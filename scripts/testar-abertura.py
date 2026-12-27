"""Abertura do app com login de verdade, num banco simulado e com internet lenta.
Mede quanto demora e confere que nada se perde: nem o que a pessoa fez antes de
a nuvem responder, nem o que a outra pessoa da casa mudou nesse meio-tempo."""
import asyncio, copy, json, os, subprocess, sys, time
from playwright.async_api import async_playwright
RAIZ = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTA = 8821; falhas = []
def ok(c, n):
    print(('  ok   ' if c else '  FALHA ') + n)
    if not c: falhas.append(n)
APP = "const A=[];export const initializeApp=(o,n)=>{const a={options:o,name:n};A.push(a);return a};export const getApps=()=>A;"
AUTH = """const u=()=>window.__srv('auth',null);
const user=x=>x&&{uid:x.uid,email:x.email,displayName:x.nome||'',photoURL:'',getIdToken:async()=>'t',reload:async()=>{}};
export const initializeAuth=()=>({});export const getAuth=()=>({});export const indexedDBLocalPersistence=1,browserLocalPersistence=2,browserSessionPersistence=3;export const setPersistence=async()=>{};
export const onAuthStateChanged=(a,f)=>{u().then(x=>f(user(x)))};export const signOut=async()=>{};export const signInWithEmailAndPassword=async()=>{};export const verifyPasswordResetCode=async()=>'';export const confirmPasswordReset=async()=>{};export const sendPasswordResetEmail=async()=>{};export const createUserWithEmailAndPassword=async()=>{};export const updateProfile=async()=>{};"""
FS = """const S=(o,p,d)=>window.__srv(o,p,d===undefined?null:d);const DEL='__del__';
const enc=v=>v&&v.__u?v:Array.isArray(v)?v.map(enc):v&&typeof v==='object'?Object.fromEntries(Object.entries(v).filter(([,x])=>x!==undefined).map(([k,x])=>[k,enc(x)])):v;
export const getFirestore=()=>({});export const doc=(d,...s)=>({path:s.join('/')});export const collection=(d,...s)=>({path:s.join('/')});
const sn=(p,x)=>({id:p.split('/').pop(),exists:()=>x!==null,data:()=>x});
export const getDoc=async r=>sn(r.path,await S('get',r.path));export const getDocs=async r=>{const l=await S('list',r.path);const d=l.map(([p,x])=>sn(p,x));return{docs:d,size:d.length,empty:!d.length,forEach:f=>d.forEach(f)}};
const OP=o=>o&&o.mergeFields?'campos':o&&o.merge?'merge':'set',CP=(d,o)=>o&&o.mergeFields?{d:enc(d),f:o.mergeFields}:enc(d);export const setDoc=async(r,d,o)=>S(OP(o),r.path,CP(d,o));export const updateDoc=async(r,d)=>S('update',r.path,enc(d));export const deleteDoc=async r=>S('del',r.path);
export const deleteField=()=>({__u:DEL});export const arrayUnion=(...v)=>({__u:'union',v});export const arrayRemove=(...v)=>({__u:'rem',v});
export const runTransaction=async(db,f)=>{for(let i=0;i<5;i++){const ver=await S('ver','');const w=[];const r=await f({get:getDoc,set:(r,d,o)=>w.push([OP(o),r.path,CP(d,o)]),update:(r,d)=>w.push(['update',r.path,enc(d)])});if(await S('commit','',{ver,w}))return r;}throw new Error('disputa')};"""
class Banco:
    def __init__(s, atraso): s.d = {}; s.atraso = atraso; s.user = {'uid': 'u1', 'email': 'a@b.c', 'nome': 'Ana'}; s.ver = 0; s.fora = False; s.log = []; s.ini = 0; s.seg = None
    def _v(s, alvo, k, v):
        if isinstance(v, dict) and '__u' in v:
            if v['__u'] == '__del__': alvo.pop(k, None)
            elif v['__u'] == 'union': alvo[k] = (alvo.get(k) or []) + [x for x in v['v'] if x not in (alvo.get(k) or [])]
            else: alvo[k] = [x for x in (alvo.get(k) or []) if x not in v['v']]
        else: alvo[k] = v
    def _merge(s, a, b):
        for k, v in b.items():
            if isinstance(v, dict) and '__u' not in v and isinstance(a.get(k), dict): s._merge(a[k], v)
            elif isinstance(v, dict) and '__u' not in v: a[k] = {}; s._merge(a[k], v)
            else: s._v(a, k, v)
    def grava(s, op, p, d):
        s.ver += 1
        if op == 'del': s.d.pop(p, None)
        elif op == 'set': s.d[p] = d
        elif op == 'merge': s._merge(s.d.setdefault(p, {}), d)
        elif op == 'campos':   # mergeFields: cada campo citado é trocado inteiro, e tem de existir no que foi mandado
            for f in d['f']:
                a = s.d.setdefault(p, {}); v = d['d']; ks = f.split('.')
                for x in ks[:-1]: a = a.setdefault(x, {}); v = v[x]
                if ks[-1] not in v: raise Exception('campo ausente ' + f)
                s._v(a, ks[-1], copy.deepcopy(v[ks[-1]]))
        elif op == 'update':
            if p not in s.d: raise Exception('not-found')
            for k, v in d.items():
                a = s.d[p]; ks = k.split('.')
                for x in ks[:-1]: a = a.setdefault(x, {})
                s._v(a, ks[-1], v)
    async def __call__(s, op, p=None, d=None):
        s.log.append((op, p)); await asyncio.sleep(s.atraso)
        if op == 'auth':
            if s.seg: await s.seg.wait()
            return s.user
        if s.fora: raise Exception('unavailable')
        if op == 'get': return copy.deepcopy(s.d.get(p))
        if op == 'list': return [[k, copy.deepcopy(v)] for k, v in s.d.items() if k.startswith(p + '/') and k.count('/') == p.count('/') + 1]
        if op == 'ver': return s.ver
        if op == 'commit':
            if d['ver'] != s.ver: return False
            for w in d['w']: s.grava(*w)
            return True
        s.grava(op, p, d); return True
MES = time.strftime('%Y-%m')
def semente(b):
    b.d = {'users/u1': {'casaId': 'c1', 'apelido': 'Ana', 'pessoa': 'patroa'},
        'casas/c1': {'plano': 'casal', 'membros': ['u1', 'u2'], 'licenca': 'L1', 'fixedExpenses': [{'id': 'f1', 'name': 'Energia', 'value': 200, 'dueDay': 28, 'category': 'moradia'}, {'id': 'f2', 'name': 'Internet', 'value': 100, 'dueDay': 28, 'category': 'moradia'}, {'id': 'f3', 'name': 'Agua', 'value': 80, 'dueDay': 28, 'category': 'moradia'}],
            'cards': [{'id': 'k1', 'nome': 'Nubank', 'fechamento': 5, 'vencimento': 12, 'limite': 1000}], 'paidFixed': {}, 'budgets': {}, 'comprovantesIndex': {'f1_' + MES: [{'id': 'velho', 'bytes': 1, 'criadoEm': 1}]}},
        'licencas/L1': {}, 'casas/c1/meses/' + MES: {'itens': {'t1': {'id': 't1', 'type': 'expense', 'value': 50, 'description': 'Mercado', 'category': 'alimentacao', 'date': MES + '-01', 'paymentMethod': 'débito', 'person': 'eu', 'timestamp': 1, 'atualizadoEm': 1, 'valid': True}}}}
VISTO = """()=>{const s=document.getElementById('splash'),l=document.getElementById('login-screen'),a=document.getElementById('app');return !!l&&!!a&&document.readyState!=='loading'&&(!s||s.classList.contains('saindo'))&&l.classList.contains('hidden')&&a.style.display!=='none'&&a.innerText.length>100}"""
async def ctx(br, bco):
    c = await br.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    async def rota(r):
        u = r.request.url
        corpo = APP if 'firebase-app.js' in u else AUTH if 'firebase-auth.js' in u else FS if 'firebase-firestore.js' in u else 'export const isSupported=async()=>false;'
        await asyncio.sleep(0.05); await r.fulfill(content_type='text/javascript', body=corpo)
    await c.route('https://www.gstatic.com/**', rota)
    # O tocador de vídeo do navegador de teste (Linux) fecha sozinho às vezes, até
    # numa página só com um vídeo. Aqui se testa a abertura: vai sem ele.
    await c.route('**/festa/*.mp4*', lambda r: asyncio.ensure_future(r.abort()))
    await c.route('https://script.google.com/**', lambda r: asyncio.ensure_future(r.abort()))
    await c.expose_function('__srv', bco); return c
async def abrir(c, q=''):
    pg = await c.new_page(); pg.erros = []; pg.on('pageerror', lambda e: pg.erros.append(str(e)))
    t = time.time(); await pg.goto(f'http://localhost:{PORTA}/app/' + q, wait_until='commit'); pg.t0 = t; return pg
async def visivel(pg, lim=40):
    try: await pg.wait_for_function(VISTO, timeout=lim * 1000, polling=50); return time.time() - pg.t0
    except Exception: return None
PRONTO = "()=>document.readyState==='complete'&&(typeof _nuvemPronta==='undefined'||_nuvemPronta)"
async def assentar(pg, s=6):
    await pg.wait_for_function(PRONTO, timeout=60000); await pg.wait_for_timeout(int(s * 1000))
async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            print(nome); br = await B.launch()
            # 1. Aparelho novo e depois a segunda abertura, com 1,5 s por ida ao servidor
            b = Banco(1.5); semente(b); c = await ctx(br, b)
            pg = await abrir(c); t = await visivel(pg); print(f'       primeira vez no aparelho: {t and round(t, 1)} s'); ok(t is not None, 'primeira vez abre')
            await assentar(pg); await pg.close()
            pg = await abrir(c); t = await visivel(pg); print(f'       aparelho conhecido: {t and round(t, 1)} s')
            ok(t is not None and t < 4, 'aparelho conhecido abre em menos de 4 s com internet lenta')
            if '--so-tempo' in sys.argv: await br.close(); continue
            ok('Energia' in await pg.inner_text('#app') or await pg.evaluate("state.settings.fixedExpenses.filter(f=>!/^fat_/.test(f.id)).length") == 3, 'mostra os dados guardados'); ok(not pg.erros, f'sem erro {pg.erros[:1]}')
            await assentar(pg); await pg.close()
            # 2. Mexe antes de a nuvem responder, com a outra pessoa mudando ao mesmo tempo
            b.seg = asyncio.Event(); b.log.clear(); pg = await abrir(c); await visivel(pg)
            ok(await pg.evaluate("!_loginConfirmado"), 'abriu antes do login responder')
            cs = b.d['casas/c1']; cs['paidFixed'] = {MES: ['f2']}; cs['fixedExpenses'].append({'id': 'f9', 'name': 'Escola', 'value': 900, 'dueDay': 5, 'category': 'educacao'}); cs['cards'][0]['limite'] = 5000; cs['comprovantesIndex']['f1_' + MES].append({'id': 'parceiro', 'bytes': 2, 'criadoEm': 2}); b.ver += 1
            b.d['casas/c1/meses/' + MES]['itens']['t2'] = {'id': 't2', 'type': 'expense', 'value': 70, 'description': 'Farmacia', 'category': 'saude', 'date': MES + '-02', 'paymentMethod': 'débito', 'person': 'eu', 'timestamp': 2, 'atualizadoEm': 2, 'valid': True}
            await pg.evaluate("""()=>{setPaidFixed([...getPaidFixed(),'f1']);
              state.settings.fixedExpenses.push({id:'f8',name:'Academia',value:120,dueDay:10,category:'saude'});saveSettings();saveFixedToFirestore();
              const t=higienizar({id:'t3',type:'expense',value:33,description:'Padaria',category:'alimentacao',date:todayStr(),paymentMethod:'débito',person:'eu',timestamp:Date.now(),atualizadoEm:Date.now(),valid:true});state.transactions.unshift(t);saveTxLocally();nuvemSalvarTx(t);
              const v=state.transactions.find(x=>x.id==='t1');state.transactions=state.transactions.filter(x=>x!==v);saveTxLocally();nuvemApagarTx('t1',mesDoLancamento(v));
              window.__comp=salvarComprovante('f1',state.month,'data:image/png;base64,AAAA');render()}""")
            ok(not any(o in ('merge', 'campos', 'set', 'update', 'commit') for o, _ in b.log), 'nada vai ao servidor antes do login')
            await pg.wait_for_timeout(1500); b.seg.set(); b.seg = None; await assentar(pg, 22)
            cs = b.d['casas/c1']; it = b.d['casas/c1/meses/' + MES]['itens']
            ok(sorted(cs['paidFixed'].get(MES, [])) == ['f1', 'f2'], f"pagos dos dois {cs['paidFixed'].get(MES)}")
            ok(sorted(x['id'] for x in cs['fixedExpenses'] if x['id'][:4] != 'fat_') == ['f1', 'f2', 'f3', 'f8', 'f9'], f"contas dos dois {[x['id'] for x in cs['fixedExpenses']]}")
            ok(cs['cards'][0].get('limite') == 5000, 'limite que a outra pessoa mudou ficou')
            ok(sorted(it) == ['t2', 't3'], f'lançamentos: meu novo, o dela e o que apaguei {sorted(it)}')
            ids = [x['id'] for x in cs['comprovantesIndex']['f1_' + MES]]; ok(len(ids) == 3 and ids[:2] == ['velho', 'parceiro'], f'comprovantes dos dois {ids}')
            tela = await pg.evaluate("[state.transactions.map(t=>t.id).sort(),state.settings.fixedExpenses.map(f=>f.id).filter(i=>!/^fat_/.test(i)).sort(),getPaidFixed().slice().sort()]")
            ok(tela == [['t2', 't3'], ['f1', 'f2', 'f3', 'f8', 'f9'], ['f1', 'f2']], f'tela igual à nuvem {tela}'); ok(not pg.erros, f'sem erro {pg.erros[:1]}'); await pg.close()
            # 3. Escrevendo quando a nuvem responde
            b.seg = asyncio.Event(); pg = await abrir(c, '?abrir=voz'); await visivel(pg)
            ok(await pg.evaluate("state.view") == 'launch', 'atalho da notificação vale na hora')
            campo = pg.locator('#content textarea').first; await campo.fill('gastei 25 no mercado'); b.d['casas/c1']['cards'][0]['limite'] = 7000; b.ver += 1; b.seg.set(); b.seg = None; await assentar(pg, 4)
            ok(await campo.input_value() == 'gastei 25 no mercado', 'não apaga o que a pessoa está escrevendo'); ok(await pg.evaluate("state.settings.cards[0].limite") == 7000, 'e os dados novos chegaram'); await pg.close()
            # 4. Marca como pago sem internet, fecha e abre com internet
            b.fora = True; pg = await abrir(c); t = await visivel(pg); ok(t is not None and t < 4, 'abre sem internet'); await pg.wait_for_timeout(3000); await pg.evaluate("setPaidFixed([...getPaidFixed(),'f3'])"); await pg.wait_for_timeout(4000); await pg.close()
            b.fora = False; pg = await abrir(c); await visivel(pg); ok('f3' in await pg.evaluate("getPaidFixed()"), 'pago feito sem internet continua na tela'); await assentar(pg, 14); ok(sorted(b.d['casas/c1']['paidFixed'][MES]) == ['f1', 'f2', 'f3'], f"e sobe quando ela volta {b.d['casas/c1']['paidFixed'][MES]}"); await pg.close()
            # 5. A outra pessoa desmarca um pago: some daqui, não volta
            b.d['casas/c1']['paidFixed'][MES].remove('f2'); b.ver += 1; pg = await abrir(c); await visivel(pg); await assentar(pg, 14); ok(sorted(b.d['casas/c1']['paidFixed'][MES]) == ['f1', 'f3'] and sorted(await pg.evaluate("getPaidFixed()")) == ['f1', 'f3'], 'pago desmarcado pela outra pessoa não ressuscita'); await pg.close()
            # 6. Trava por biometria aparece antes dos dados; sessão encerrada volta ao login; outra conta não vê nada
            pg = await abrir(c); await visivel(pg); await assentar(pg, 1); await pg.evaluate("localStorage.setItem('ff_faceid','x')"); await pg.close()
            pg = await abrir(c); await pg.wait_for_selector('#telaTrava', timeout=8000); ok(await pg.evaluate("document.elementFromPoint(195,300).closest('#telaTrava')!==null||!!document.getElementById('splash')"), 'trava na frente dos dados')
            await pg.evaluate("document.getElementById('telaTrava').remove();localStorage.removeItem('ff_faceid')"); await assentar(pg, 1); ok(await pg.locator('#telaTrava').count() == 0, 'trava não volta depois de liberada'); await pg.close()
            guarda = b.user; b.user = None; pg = await abrir(c); await pg.wait_for_timeout(6000); ok(await pg.evaluate("!document.getElementById('login-screen').classList.contains('hidden')&&document.getElementById('app').style.display==='none'"), 'sessão encerrada mostra o login'); await pg.close()
            b.user = {'uid': 'u7', 'email': 'x@y.z', 'nome': 'Outro'}; pg = await abrir(c); await pg.wait_for_timeout(9000); ok(await pg.evaluate("state.transactions.length===0&&(state.settings.fixedExpenses||[]).length===0"), 'outra conta não herda nada'); ok(sorted(x['id'] for x in b.d['casas/c1']['fixedExpenses'] if x['id'][:4] != 'fat_') == ['f1', 'f2', 'f3', 'f8', 'f9'], 'e a casa continua inteira'); await pg.close(); b.user = guarda
            await br.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv.terminate()
print('ABERTURA OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
