#!/usr/bin/env python3
"""Contas, valores, cartões, limites e marcações de pago, com os dois do casal
mexendo ao mesmo tempo, internet lenta, que cai e volta, e o app sendo fechado
e reaberto no meio. No fim, os dois e a nuvem têm que dizer a mesma coisa."""
import asyncio, json, os, random, subprocess, sys
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RODADAS = int(sys.argv[1]) if len(sys.argv) > 1 else 40
DOC = {}; VER = {'n': 0, 'rodada': 0}; REDE = {'A': True, 'B': True}; LENTO = {'v': (0, .01)}
async def banco(quem, op, versao, dados):
    quem, rodada = quem.split(':')
    await asyncio.sleep(random.uniform(*LENTO['v']))
    if int(rodada) != VER['rodada']: raise Exception('client is offline')   # chamada atrasada da rodada anterior
    if not REDE[quem]: raise Exception('client is offline')
    if op == 'ler': r = json.dumps([VER['n'], DOC])
    else:
        if versao is not None and versao != VER['n']: return 'conflito'   # transação: alguém gravou no meio, tenta de novo
        DOC.update(json.loads(dados)); VER['n'] += 1; r = 'ok'
    await asyncio.sleep(random.uniform(*LENTO['v'])); return r
FALSO = """([quem,rodada])=>{
  _casaId='casa1'; _currentUser={uid:'u'+quem}; _abriuRapido=false; _loginConfirmado=true;
  ['ff_base_casa','ff_base_casa_id','ff_base_carimbo','ff_pagos_local'].forEach(k=>localStorage.removeItem(k)); {const l=[];for(let i=0;i<localStorage.length;i++)l.push(localStorage.key(i));l.filter(k=>k&&k.startsWith('ff_paidfixed_')).forEach(k=>localStorage.removeItem(k))}
  _paidFixedCloud=null; state.transactions=[]; state.month='2026-12';
  state.settings={person:quem==='A'?'patrão':'patroa',cards:[],fixedExpenses:[],paidValores:{},paidEm:{},budgets:{},assinaturas:[]};
  const B=(op,v,d)=>window.banco(quem+':'+rodada,op,v===undefined?null:v,JSON.stringify(d||null));
  const le=async()=>{const [n,d]=JSON.parse(await B('ler'));return [n,{exists:()=>Object.keys(d).length>0,data:()=>JSON.parse(JSON.stringify(d))}]};
  const fb={db:{},doc:()=>({}),getDoc:async()=>(await le())[1],setDoc:async(r,d)=>{ if(d.ultimoAcesso) return; await B('gravar',undefined,d); },updateDoc:async()=>{},
    runTransaction:async(db,f)=>{for(let k=0;k<30;k++){const [n,s]=await le();let g=null;const r=await f({get:async()=>s,set:(ref,o)=>{g=o}});if(!g)return r;if(await B('gravar',n,JSON.parse(JSON.stringify(g)))==='ok')return r}throw Error('tentou demais')}};
  window.guardarPagosLocal=()=>{try{localStorage.setItem('ff_pagos_local',JSON.stringify({casa:_casaId,selo:localStorage.getItem('ff_base_carimbo'),meses:_paidFixedCloud}))}catch(e){}};
  window._fbInit=async()=>fb; window.render=window.renderDaNuvem=()=>{}; window.mostrarAviso=()=>{}; window.lancarAssinaturas=()=>{}; window.salvarCartoesNaNuvem=async()=>{}; window.lembrarClientesHoje=()=>{}; window.carregarNotifLidas=()=>{}; window.guardarCopiaDaCasa=()=>{}; window.faixaSaude=()=>{};
  window.grava=()=>{saveSettings();saveFixedToFirestore()};
  window.novaConta=(id,v)=>{state.settings.fixedExpenses.push({id,name:'Conta '+id,value:v,dueDay:10,category:'outros',criadoEm:'2026-01-01'});grava()};
  window.mudaConta=(id,v)=>{const f=state.settings.fixedExpenses.find(x=>x.id===id);if(!f)return false;f.value=v;grava();return true};
  window.tiraConta=(id)=>{if(!state.settings.fixedExpenses.some(x=>x.id===id))return false;state.settings.fixedExpenses=state.settings.fixedExpenses.filter(x=>x.id!==id);grava();return true};
  window.paga=(id,sim)=>{if(!state.settings.fixedExpenses.some(x=>x.id===id))return false;const p=getPaidFixed().filter(x=>x!==id);if(sim)p.push(id);setPaidFixed(p);const pv=state.settings.paidValores[state.month]=state.settings.paidValores[state.month]||{};if(sim)pv[id]=7;else delete pv[id];grava();return true};
  window.limite=(c,v)=>{state.settings.budgets=state.settings.budgets||{};state.settings.budgets[c]=v;grava()};
  window.cartao=(n)=>{state.settings.cards.push({nome:n,vencimento:10,fechamento:3});grava()};
  window.reabre=()=>{state.settings=JSON.parse(localStorage.getItem('ff_settings'));const pg=JSON.parse(localStorage.getItem('ff_pagos_local')||'null'),bs=baseCasa()||{};_paidFixedCloud=JSON.parse(JSON.stringify((pg&&pg.casa==='casa1'&&pg.selo===localStorage.getItem('ff_base_carimbo')?pg.meses:bs.paidFixed)||{}))};
  window.sinc=async()=>{await Promise.all([loadFixedFromFirestore().catch(()=>{}),loadPaidFixedFromFirestore().catch(()=>{})])};
  window.quieto=async()=>{let n;do{n=_gravacoesCasa;await _filaCasa.catch(()=>{});await _leituraCasa.catch(()=>{})}while(n!==_gravacoesCasa)};
  window.empurra=async()=>{saveFixedToFirestore();await quieto()};
  const R=(s,p)=>JSON.stringify([(s.fixedExpenses||[]).filter(f=>/^[ab]\\d/.test(f.id)).map(f=>[f.id,f.value]).sort(),((p||{})['2026-12']||[]).filter(x=>/^[ab]\\d/.test(x)).sort(),Object.entries(((s.paidValores||{})['2026-12'])||{}).sort(),Object.entries(s.budgets||{}).filter(x=>/^[ab]/.test(x[0])&&Number(x[1])>0).sort(),(s.cards||[]).map(c=>c.nome).sort()]);
  window.ver=()=>R(state.settings,_paidFixedCloud); window.verDoc=d=>R(d,d.paidFixed);
}"""
async def main():
    ruim = 0; onde = {}
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8797', '-d', RAIZ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(); P = {}; crashes = []
            for q in 'AB':
                c = await b.new_context(timezone_id='America/Maceio'); g = await c.new_page(); g.on('pageerror', lambda e: crashes.append(str(e)))
                await g.expose_function('banco', banco)
                for _ in range(40):
                    try: await g.goto('http://127.0.0.1:8797/app/?demo=1&limpo=1'); break
                    except Exception: await asyncio.sleep(.25)
                await g.wait_for_timeout(2000); P[q] = g
            for r in range(RODADAS):
                for q in 'AB': await P[q].evaluate("window.quieto?quieto():0")
                random.seed(r); DOC.clear(); VER.update(n=0, rodada=r); REDE.update(A=True, B=True); LENTO['v'] = [(0, .015), (0, .05), (.01, .12), (0, .25)][r % 4]
                for q in 'AB': await P[q].evaluate(FALSO, [q, r])
                await P['A'].evaluate("empurra()"); await P['B'].evaluate("sinc()"); await P['B'].evaluate("quieto()")
                contas, pagos, lim, cart, soltas, n = {}, set(), {}, set(), [], 0
                for k in range(24):
                    q = random.choice('AB'); d = random.random(); E = P[q].evaluate; pre = q.lower(); minhas = [i for i in contas if i[0] == pre]
                    if d < .26 or not minhas: n += 1; i = f'{pre}{n}'; await E("([i,v])=>novaConta(i,v)", [i, 100 + k]); contas[i] = 100 + k
                    elif d < .38:
                        i = random.choice(minhas)
                        if await E("([i,v])=>mudaConta(i,v)", [i, 500 + k]): contas[i] = 500 + k
                    elif d < .43:
                        i = random.choice(minhas)
                        if i not in pagos and await E("i=>tiraConta(i)", i): contas.pop(i)
                    elif d < .62:
                        i = random.choice(minhas); sim = i not in pagos
                        if await E("([i,s])=>paga(i,s)", [i, sim]): (pagos.add if sim else pagos.discard)(i)
                    elif d < .68: c = pre + random.choice('xyz'); await E("([c,v])=>limite(c,v)", [c, 10 + k]); lim[c] = 10 + k
                    elif d < .72: n += 1; await E("n=>cartao(n)", f'{pre}C{n}'); cart.add(f'{pre}C{n}')
                    elif d < .86: soltas.append(asyncio.ensure_future(E("sinc()")))
                    elif d < .94: REDE[q] = not REDE[q]
                    else: await E("quieto()"); await E("reabre()")
                    if random.random() < .3: await asyncio.sleep(random.uniform(0, .02))
                REDE.update(A=True, B=True); LENTO['v'] = (0, .001); await asyncio.gather(*soltas)
                for _ in range(3):
                    for q in 'AB': await P[q].evaluate("quieto()"); await P[q].evaluate("empurra()"); await P[q].evaluate("sinc()"); await P[q].evaluate("new Promise(r=>setTimeout(r,20))"); await P[q].evaluate("quieto()")
                quero = [sorted([i, v] for i, v in contas.items()), sorted(pagos), sorted([i, 7] for i in pagos), sorted([c, v] for c, v in lim.items()), sorted(cart)]
                for nome, tem in (('A', await P['A'].evaluate('ver()')), ('B', await P['B'].evaluate('ver()')), ('nuvem', await P['A'].evaluate('d=>verDoc(d)', DOC))):
                    tem = json.loads(tem)
                    for rot, t, w in zip(('contas', 'pagos', 'valor pago', 'limites', 'cartões'), tem, quero):
                        if t != w:
                            ruim += 1; onde[rot] = onde.get(rot, 0) + 1
                            if ruim < 7: print('FALHA  rodada', r, nome, rot, '\n   tem   ', t, '\n   devia ', w)
            if crashes: ruim += 1; print('FALHA  erro de código', crashes[:3])
            await b.close()
    finally: srv.kill()
    print(f'{RODADAS} rodadas, {RODADAS * 24} ações.', onde or 'tudo igual nos dois e na nuvem'); print('FALHOU' if ruim else 'CASA OK'); sys.exit(bool(ruim))
asyncio.run(main())
