#!/usr/bin/env python3
"""Dois celulares na mesma casa, com internet lenta, que cai e volta, lançando,
editando, mudando de mês e apagando ao mesmo tempo. No fim os dois têm que ter
exatamente o mesmo que foi feito: nada some, nada volta, nada dobra."""
import asyncio, json, os, random, subprocess, sys
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RODADAS = int(sys.argv[1]) if len(sys.argv) > 1 else 40
NUVEM = {}; REDE = {'A': True, 'B': True}; LENTO = {'v': (0, .02)}
# Imita o Firestore: as gravações de um aparelho saem em ordem e, sem internet,
# esperam a volta; a leitura já enxerga o que o próprio aparelho tem na fila.
FILA = {'A': [], 'B': []}; TRAVA = {}
def aplica(n, op, idd, d):
    if op == 'gravar': n.setdefault(idd, {}).update(d)
    elif idd in n:
        for k in d: n[idd].pop(k, None)
async def banco(quem, op, col, idd, dados):
    if op == 'ler':
        await asyncio.sleep(random.uniform(*LENTO['v']))
        if not REDE[quem]: raise Exception('client is offline')
        copia = json.loads(json.dumps(NUVEM))
        for x in FILA[quem]: aplica(copia, *x)
        await asyncio.sleep(random.uniform(*LENTO['v'])); return json.dumps(copia)
    item = (op, idd, json.loads(dados)); FILA[quem].append(item)
    async with TRAVA.setdefault(quem, asyncio.Lock()):
        await asyncio.sleep(random.uniform(*LENTO['v']))
        while not REDE[quem]: await asyncio.sleep(.005)
        FILA[quem].remove(item)
        if op == 'apagar' and idd not in NUVEM: raise Exception('not-found')
        aplica(NUVEM, *item)
    await asyncio.sleep(random.uniform(*LENTO['v'])); return 'ok'
FALSO = """(quem)=>{
  _casaId='casa1'; localStorage.setItem('ff_nuvem_casa','casa1'); state.transactions=[]; saveTxLocally(); localStorage.removeItem(NUVEM_IDS_KEY); localStorage.removeItem(NUVEM_APAGAR_KEY);
  const AP='__apagar__'; const B=(op,id,d)=>window.banco(quem,op,'',id,JSON.stringify(d||null));
  const fb={db:{},doc:(...p)=>({id:p[p.length-1]}),collection:()=>({}),deleteField:()=>AP,
    getDocs:async()=>{const n=JSON.parse(await B('ler'));return {forEach:f=>Object.entries(n).forEach(([id,itens])=>f({id,data:()=>({itens})}))}},
    setDoc:async(r,d)=>B('gravar',r.id,d.itens),updateDoc:async(r,d)=>B('apagar',r.id,Object.keys(d).map(k=>k.replace('itens.','')))};
  window._fbInit=async()=>fb; window.syncTx=async()=>{}; window.deleteTxFromSheets=async()=>{}; window.confirmar=async()=>true; window.avisarMovimentacao=()=>{}; window.checkBudgetAlertsPush=()=>{}; window.renderDaNuvem=()=>{}; window.render=()=>{}; window.salvarCasa=async()=>true;
  window.lanca=async(v,data)=>{const t=await saveTx({type:'expense',value:v,description:'g'+v,category:'outros',person:'eu',date:data,paymentMethod:'pix'});return String(t.id)};
  window.edita=(id,v,data)=>{const i=state.transactions.findIndex(t=>String(t.id)===id);if(i<0)return false;const a=state.transactions[i],m=mesDoLancamento(a);state.transactions[i]={...a,value:v,date:data,atualizadoEm:typeof carimboNovo==='function'?carimboNovo(a):Date.now()};saveTxLocally();nuvemSalvarTx(state.transactions[i],m).catch(()=>{});return true};
  window.apaga=async(id)=>{if(!state.transactions.some(t=>String(t.id)===id))return false;await handleDelete(id);return true};
  window.ver=()=>JSON.stringify(state.transactions.map(t=>[String(t.id),t.value,t.date]).sort());
}"""
async def main():
    ruim = 0; erros = {}
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8796', '-d', RAIZ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(); P = {}
            for q in 'AB':
                c = await b.new_context(timezone_id='America/Maceio'); g = await c.new_page()
                await g.expose_function('banco', banco)
                for _ in range(40):
                    try: await g.goto('http://127.0.0.1:8796/app/?demo=1&limpo=1'); break
                    except Exception: await asyncio.sleep(.25)
                await g.wait_for_timeout(2000); P[q] = g
            async def sinc(q): return await P[q].evaluate("sincronizarLancamentos(true).catch(()=>false)")
            async def assenta():
                REDE['A'] = REDE['B'] = True; LENTO['v'] = (0, .002)
                for _ in range(3):
                    for q in 'AB':
                        for _ in range(200):
                            if not await P[q].evaluate("_sincronizando"): break
                            await asyncio.sleep(.01)
                        await sinc(q)
                await asyncio.sleep(.03)
                for q in 'AB': await sinc(q)
            for r in range(RODADAS):
                random.seed(r); NUVEM.clear(); REDE.update(A=True, B=True); LENTO['v'] = random.choice([(0, .003), (0, .03), (.01, .06)])
                for q in 'AB': await P[q].evaluate(FALSO, q)
                certo = {}; donos = {}; soltas = []
                for k in range(26):
                    q = random.choice('AB'); d = random.random(); mes = random.choice(['2026-11-20', '2026-12-05', '2026-12-26', '2027-01-03'])
                    if d < .38: v = r * 1000 + k + 1; i = await P[q].evaluate("([v,d])=>lanca(v,d)", [v, mes]); certo[i] = [v, mes]; donos[i] = q
                    elif d < .52 and donos:   # cada um mexe nos próprios: assim o resultado certo é único
                        i = random.choice(list(donos)); v = r * 1000 + 500 + k
                        if i in certo and await P[donos[i]].evaluate("([i,v,d])=>edita(i,v,d)", [i, v, mes]): certo[i] = [v, mes]
                    elif d < .62 and donos:
                        i = random.choice(list(donos))
                        if i in certo and await P[donos[i]].evaluate("i=>apaga(i)", i): certo.pop(i)
                    elif d < .85: soltas.append(asyncio.ensure_future(sinc(q)))
                    elif d < .93: REDE[q] = not REDE[q]
                    else: await asyncio.sleep(random.uniform(0, .05))
                    if random.random() < .3: await asyncio.sleep(random.uniform(0, .03))
                REDE.update(A=True, B=True); await asyncio.gather(*soltas); await assenta()
                quero = sorted([i, *x] for i, x in certo.items())
                nuvem = sorted([i, t['value'], t['date']] for m in NUVEM.values() for i, t in m.items())
                for nome, tem in (('A', json.loads(await P['A'].evaluate('ver()'))), ('B', json.loads(await P['B'].evaluate('ver()'))), ('nuvem', nuvem)):
                    if tem != quero:
                        T = {x[0]: x for x in tem}; Q = {x[0]: x for x in quero}
                        for tipo, n in (('sumiu', len(Q.keys() - T.keys())), ('voltou depois de apagado', len(T.keys() - Q.keys())), ('ficou com valor velho', sum(T[i] != Q[i] for i in T.keys() & Q.keys())), ('dobrou', len(tem) - len(T))):
                            if n: erros[tipo] = erros.get(tipo, 0) + n
                        ruim += 1
                        if ruim < 6: print('FALHA  rodada', r, nome, 'tem', len(tem), 'devia ter', len(quero))
            await b.close()
    finally: srv.kill()
    print(f'{RODADAS} rodadas, {RODADAS * 26} ações.', erros or 'nada sumiu, nada voltou, nada dobrou'); print('FALHOU' if ruim else 'SINCRONIA OK'); sys.exit(bool(ruim))
asyncio.run(main())
