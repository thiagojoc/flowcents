#!/usr/bin/env python3
"""A explicação das despesas (Início x Histórico) e a ponte entre Parcelas e
Cartões têm que fechar no centavo, com dados sorteados. E, em celular estreito,
nada pode sair cortado. Também cobre a conta apagada que voltava (mesclar3)."""
import asyncio, os, subprocess, sys
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTAS = """()=>{
  let sem=7; const rnd=()=>(sem=(sem*16807)%2147483647)/2147483647, um=a=>a[Math.floor(rnd()*a.length)], v=()=>Math.round((1+rnd()*900)*100)/100;
  const ruim=[]; let comDif=0, pontes=0, motivos={}; const c2=x=>Math.round(x*100)/100;
  for(let n=0;n<400;n++){
    state.month='2026-12'; const nomes=['Azul','Verde'];
    state.settings.cards=nomes.map((nome,i)=>({nome,vencimento:10+i*8,fechamento:3+i*8,comprometido:rnd()<.5?{'2027-01':v(),'2026-12':v()}:{}}));
    state.settings.fixedExpenses=nomes.filter(()=>rnd()<.7).map(nome=>({id:'f'+nome,name:'Fatura '+nome,value:0,dueDay:10,fatura:true,cartao:nome,auto:true,category:'outros',criadoEm:'2026-01-01'}))
      .concat([1,2,3].map(i=>({id:'c'+i,name:'Conta '+i,value:v(),dueDay:i*5,category:'outros',criadoEm:'2026-01-01'})));
    state.settings.assinaturas=rnd()<.6?[{id:'a',nome:'Filme',valor:v(),cartao:um(nomes),dia:12,desde:'2026-01',inicio:'2026-01-01'}]:[];
    state.settings.faturaAjuste={}; state.settings.faturaAjusteBase={}; state.settings.paidValores={};
    ['2026-12','2027-01'].forEach(m=>state.settings.fixedExpenses.forEach(f=>{ if(f.fatura&&rnd()<.35)(state.settings.faturaAjuste[m]=state.settings.faturaAjuste[m]||{})[f.id]=v(); }));
    const pagos=state.settings.fixedExpenses.filter(()=>rnd()<.5).map(f=>f.id); _paidFixedCloud={'2026-12':pagos,'2027-01':[]};
    state.settings.paidValores['2026-12']=Object.fromEntries(pagos.filter(()=>rnd()<.4).map(i=>[i,v()]));
    state.transactions=Array.from({length:14},(_,i)=>{ const cr=rnd()<.5; return {id:'t'+i,type:rnd()<.9?'expense':'income',value:v(),date:um(['2026-10','2026-11','2026-12'])+'-'+um(['02','05','11','14','25']),category:'outros',description:'x'+i,person:'eu',paymentMethod:cr?'crédito':um(['pix','débito','dinheiro']),...(cr?{cardName:um([...nomes,'']),installments:um([1,1,2,3,7])}:{})}; });
    const c=comporDespesas('2026-12');
    if(Math.abs(c.avista+c.contas+c.faturas+c.semCartao-c.saiu)>.011) ruim.push(['inicio',n,c]);
    if(Math.abs(c.avista+c.credito-c.lancado)>.011) ruim.push(['historico',n,c]);
    if(Math.abs(c.saiu-c2(saidaDoMes(getMonthTx(),'2026-12')))>.001) ruim.push(['tela',n]);
    if(Math.abs(c.saiu-c.lancado)>.01) comDif++;
    parcelasFuturas('2026-12').forEach(f=>{ const g={}; f.itens.forEach(i=>g[i.cartao]=(g[i.cartao]||0)+i.valor);
      Object.entries(g).forEach(([k,soma])=>{ const p=ponteDaFatura(k,f.mes,soma), card=cartaoPorNome(k); if(!card) return;
        const real=c2(valorFaturaMes(card,f.mes));
        if(!p){ if(Math.abs(real-c2(soma))>.011) ruim.push(['ponte calada',n,k,f.mes,real,soma]); return; }
        pontes++; if(p.resto) motivos[p.motivo]=(motivos[p.motivo]||0)+1;
        if(Math.abs(soma+p.assin+p.resto-real)>.011) ruim.push(['ponte',n,k]); if(p.resto&&p.motivo.startsWith('Outros')) ruim.push(['sem motivo',n,k,f.mes,p]); }); });
  }
  const it=x=>Object.assign({id:'c1',name:'Luz',value:90,dueDay:10},x||{}), ids=a=>(a||[]).map(x=>x.value).join();
  [[ids(mesclar3([it()],[],[it({fatura:false})])),'','apaguei e o outro celular só arrumou'],[ids(mesclar3([it()],[it({fatura:false})],[])),'','o outro apagou e o meu só arrumou'],
   [ids(mesclar3([it()],[],[it({value:95})])),'95','apaguei e o outro mudou o valor'],[ids(mesclar3([it()],[it({value:95})],[])),'95','o outro apagou e eu mudei o valor']].forEach(([t,q,n])=>{ if(t!==q) ruim.push(['conta apagada: '+n,t]); });
  return {ruim:ruim.slice(0,6),total:ruim.length,comDif,pontes,motivos}; }"""
CORTE = """()=>{const W=innerWidth,r=[];if(document.documentElement.scrollWidth>W)r.push('página rola de lado');document.querySelectorAll('body *').forEach(e=>{if(e.children.length||!e.innerText)return;const c=getComputedStyle(e),b=e.getBoundingClientRect();
  if(c.visibility==='hidden'||!b.width)return;const q=document.createRange();q.selectNodeContents(e);if(q.getBoundingClientRect().width>b.width+.3&&c.textOverflow==='ellipsis'&&c.display!=='inline')r.push('cortado: '+e.innerText.slice(0,40))});return r}"""
async def main():
    ruim = 0
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8803', '-d', RAIZ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch()
            for w in (320, 360, 390):
                c = await b.new_context(viewport={'width': w, 'height': 640}, timezone_id='America/Maceio'); g = await c.new_page(); erros = []; g.on('pageerror', lambda e: erros.append(str(e)))
                for _ in range(40):
                    try: await g.goto('http://127.0.0.1:8803/app/?demo=1&limpo=1'); break
                    except Exception: await asyncio.sleep(.25)
                await g.wait_for_timeout(2000)
                for nome, js in (('início', '0'), ('contas', "abrirFinancas('contas')"), ('cartões', "abrirFinancas('cartoes')"), ('parcelas', "abrirFinancas('parcelas')"), ('metas', "irDoMais('metas')"), ('histórico', "navigate('history')")):
                    await g.evaluate(js); await g.wait_for_timeout(500); m = await g.evaluate(CORTE)
                    if nome == 'histórico': m = [x for x in m if 'Histórico' in x or 'Finanças' in x or not x.startswith('cortado')]   # descrição livre pode encurtar na lista
                    if m: ruim += 1; print('FALHA ', w, nome, m[:4])
                await g.evaluate("navigate('dashboard')"); await g.wait_for_timeout(500); await g.click('[aria-label^="Despesas do mês"]'); await g.wait_for_timeout(300)
                t = await g.inner_text('#composicao'); vis = await g.evaluate("(()=>{const b=[...document.querySelectorAll('#folhaEscolha button')].pop().getBoundingClientRect();return b.bottom<=innerHeight&&document.querySelector('#folhaEscolha>div').getBoundingClientRect().top>=0})()")
                if 'Total no Início' not in t or not vis: ruim += 1; print('FALHA  folha das despesas', w, vis)
                if '--foto' in sys.argv: await g.screenshot(path=f'/tmp/t_{w}_comp.png')
                await g.click('#folhaEscolha button >> nth=0'); await g.wait_for_timeout(500)
                if await g.evaluate("state.view+_histTipo") != 'historyexpense': ruim += 1; print('FALHA  ver lançamentos', w)
                if w == 390:
                    r = await g.evaluate(CONTAS); print('400 casas sorteadas:', r['comDif'], 'com diferença explicada,', r['pontes'], 'faturas ligadas', r['motivos'])
                    if r['total'] or r['comDif'] < 100 or r['pontes'] < 100: ruim += 1; print('FALHA ', r['total'], r['ruim'])
                if erros: ruim += 1; print('FALHA  erro de código', erros[:2])
                await c.close()
            await b.close()
    finally: srv.kill()
    print('FALHOU' if ruim else 'TOTAIS OK'); sys.exit(bool(ruim))
asyncio.run(main())
