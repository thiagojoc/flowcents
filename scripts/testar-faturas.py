#!/usr/bin/env python3
"""Próximas faturas: o total copiado do banco é o total, em toda tela. Compra já
lançada não conta duas vezes e valor antigo digitado não ganha do novo."""
import asyncio, os, subprocess, sys, time
_p = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(_p, 'testar-convite.py'), encoding='utf-8').read().split('\nasync def rodar()')[0].replace("'PORTA = 8841'", "'PORTA = 8853'")
exec(compile(_src.replace('__file__', repr(os.path.join(_p, 'testar-convite.py'))), 'convite', 'exec'))
MONTA = """async()=>{
  state.settings.cards=[{nome:'Roxo',fechamento:2,vencimento:7},{nome:'Ouro',fechamento:25,vencimento:8,comprometido:{'2027-01':978.37,'2027-02':451.46}},{nome:'Azul',fechamento:2,vencimento:7}];
  state.settings.fixedExpenses=[]; state.settings.faturaAjuste={}; state.settings.faturaAjusteBase={}; prepararFaturas();
  state.transactions=[{id:'a1',type:'expense',value:183.64,description:'Farmácia',date:'2026-12-20',paymentMethod:'crédito',cardName:'Roxo',category:'saude'}];
  const o=faturaContaDoCartao(cartaoPorNome('Ouro')); state.settings.faturaAjuste={'2027-01':{[o.id]:434.68}};
  render(); }"""
async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            print(nome); br = await B.launch(); c, pg = await nova(br, '2026-12-27T10:00', perm='granted'); await pg.evaluate(MONTA)
            V = lambda n, m: pg.evaluate("([n,m])=>{const c=cartaoPorNome(n);return [valorFaturaMes(c,m),valorConta(faturaContaDoCartao(c),m)].map(x=>Math.round(x*100)/100)}", [n, m])
            campo = lambda m: pg.locator(f'#folhaComp input[data-mes="{m}"]')
            async def por(m, v): await campo(m).fill(''); await campo(m).type(v)
            async def salva(): await pg.click('#compOk'); await pg.wait_for_timeout(250)
            # compra lançada + total do banco
            await pg.evaluate('informarComprometido(0)'); await pg.wait_for_timeout(200)
            ok(await campo('2027-01').input_value() == '183,64', 'o campo já vem com o que foi lançado')
            await por('2027-01', '24470'); await por('2027-02', '6101'); await salva()
            ok(await V('Roxo', '2027-01') == [244.7, 244.7], 'total do banco com compra lançada: não conta duas vezes'); ok(await V('Roxo', '2027-02') == [61.01, 61.01], 'mês só com parcela antiga')
            await pg.evaluate('informarComprometido(0)'); ok(await campo('2027-01').input_value() == '244,70', 'reabrir mostra o mesmo total'); await salva(); ok((await V('Roxo', '2027-01'))[0] == 244.7, 'salvar sem mexer não muda nada')
            await pg.evaluate("state.transactions.push({id:'a2',type:'expense',value:10,description:'Café',date:'2026-12-27',paymentMethod:'crédito',cardName:'Roxo',category:'alimentacao'})"); ok((await V('Roxo', '2027-01'))[0] == 254.7, 'compra nova soma em cima')
            await pg.evaluate('informarComprometido(0)'); await por('2027-01', '10000'); await salva(); ok((await V('Roxo', '2027-01'))[0] == 100, 'banco menor que o lançado: vale o banco')
            await pg.evaluate('informarComprometido(0)'); await por('2027-01', '30000'); await salva(); ok((await V('Roxo', '2027-01'))[0] == 300, 'corrigir de novo: vale o último')
            await pg.evaluate('informarComprometido(0)'); await campo('2027-01').fill(''); await campo('2027-02').fill(''); await salva(); ok((await V('Roxo', '2027-01'))[0] == 193.64 and (await V('Roxo', '2027-02'))[0] == 0, 'em branco volta para o que foi lançado')
            # valor antigo contra o novo
            await pg.evaluate('informarComprometido(1)'); await pg.wait_for_timeout(200); t = (await pg.inner_text('#folhaComp')).replace('\u00a0', ' ')
            ok('fechada · vence 08/01' in t and 'aberta · vence 08/02' in t, 'diz qual já fechou e qual está aberta'); ok('R$ 978,37' in t and 'R$ 434,68' in t and await pg.locator('.compBriga').count() == 1, 'mostra os dois valores que não batem')
            await pg.click('#compNao'); ok((await V('Ouro', '2027-01'))[0] == 434.68, 'cancelar não muda')
            await pg.evaluate('informarComprometido(1)'); await por('2027-01', '97837'); await salva(); ok(await V('Ouro', '2027-01') == [978.37, 978.37] and (await V('Ouro', '2027-02'))[0] == 451.46, 'o valor novo vale em Cartões e em Contas a pagar')
            await pg.evaluate('informarComprometido(1)'); ok(await pg.locator('.compBriga').count() == 0, 'e o aviso some'); await pg.set_viewport_size({'width': 320, 'height': 640}); await pg.wait_for_timeout(150); ok(await pg.evaluate("document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('#compLista>div>div')].every(e=>e.getBoundingClientRect().right<=innerWidth-10)&&document.querySelector('#compOk').getBoundingClientRect().bottom<=innerHeight"), 'cabe em 320'); await pg.click('#compNao'); await pg.set_viewport_size({'width': 390, 'height': 844})
            await pg.evaluate("state.settings.assinaturas=[{id:'s1',nome:'Filmes',valor:40,cartao:'Ouro',dia:3,ativa:true,desde:'2026-01'}]"); await pg.evaluate('informarComprometido(1)'); await por('2027-03', '20000'); await salva(); ok(await V('Ouro', '2027-03') == [200, 200], 'com assinatura no cartão, o total digitado continua sendo o total')
            # a lista de Cartões mostra a fechada que falta pagar, igual a Contas a pagar
            await pg.evaluate("abrirCartao(1)"); await pg.wait_for_timeout(300); t = (await pg.inner_text('#content')).replace('\u00a0', ' '); ok('1 assinatura' in t and 'não ocupam o limite' in t and '0 compras' not in t, 'fatura só com assinatura diz assinatura, e o a pagar explica a diferença do limite')
            ok('Janeiro' in await pg.evaluate("document.querySelector('#content details[open]').innerText"), 'abre já na fatura da vez')
            await pg.evaluate("fecharCartao()"); await pg.wait_for_timeout(300)
            L = lambda n: pg.evaluate("n=>{const b=[...document.querySelectorAll('#content [onclick^=\"abrirCartao(\"]')].find(e=>e.innerText.trim().startsWith(n));return b.innerText.replace(/\\u00a0/g,' ')}", n)
            t = await L('Ouro'); ok('978,37' in t and 'fatura fechada · vence 08/01' in t and 'próxima até agora' in t, 'Ouro fechou dia 23/12: mostra janeiro, não fevereiro ' + repr(t))
            t = await L('Roxo'); ok('193,64' in t and 'fatura aberta · vence 07/01' in t and 'próxima' not in t, 'cartão que ainda não fechou segue na aberta')
            await pg.set_viewport_size({'width': 320, 'height': 640}); await pg.wait_for_timeout(200); ok(await pg.evaluate("document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('#content [onclick^=\"abrirCartao(\"] *')].every(e=>e.getBoundingClientRect().right<=innerWidth)"), 'lista cabe em 320'); await pg.set_viewport_size({'width': 390, 'height': 844})
            await pg.screenshot(path=f'/tmp/cartoes-{nome}.png')
            # paga, mês zerado
            await pg.evaluate("()=>{const f=faturaContaDoCartao(cartaoPorNome('Ouro'));state.settings.fixedPaid=state.settings.fixedPaid||{};const m='2027-01',a=state.month;state.month=m;toggleFixedPaid(f.id);state.month=a}"); await pg.wait_for_timeout(500)
            pg_paga = await pg.evaluate("pagosDoMes('2027-01').length"); await pg.evaluate("document.querySelectorAll('#folhaConfirma').forEach(e=>e.remove());informarComprometido(1)"); ok(not pg_paga or await campo('2027-01').is_disabled(), 'fatura paga não se mexe aqui (%s paga)' % pg_paga); await pg.click('#compNao')
            v = await pg.evaluate("(()=>{const f=faturaDaVez(cartaoPorNome('Ouro'));return [f.mes,f.fechada]})()"); ok(v == (['2027-02', False] if pg_paga else ['2027-01', True]), 'pagou janeiro: passa para a aberta %s' % v)
            await pg.evaluate("abrirCartao(2)"); await pg.wait_for_timeout(500); t = await pg.inner_text('#content'); ok('Sem compras' in t and 'Paga' not in t, 'fatura zerada não aparece como Paga')
            ok(not pg.erros, f'antes do cartão pago adiantado: sem erro {pg.erros[:2]}'); await c.close()
            # Pagou a fatura antes de fechar: mostra só a seguinte. Comprou depois: soma na seguinte, sem aviso nenhum sobre a paga (pedido de 29/12).
            c, pg = await nova(br, '2026-12-28T18:00', perm='granted'); await pg.evaluate("""()=>{state.settings.cards=[{nome:'Verde',fechamento:13,vencimento:18,limite:1000}];state.settings.fixedExpenses=[];state.settings.faturaAjuste={};state.settings.faturaAjusteBase={};prepararFaturas();
              state.transactions=[{id:'v1',type:'expense',value:400,description:'Tênis',date:'2026-12-20',timestamp:1,paymentMethod:'crédito',cardName:'Verde',category:'outros'},{id:'v2',type:'expense',value:19.85,description:'Café',date:'2026-12-28',timestamp:2,paymentMethod:'crédito',cardName:'Verde',category:'outros'}];state.view='planning';state.financa='cartoes';render()}""")
            G = lambda: pg.evaluate("(()=>{const c=cartaoPorNome('Verde'),v=faturaDaVez(c),r=n=>Math.round(n*100)/100,p=pagosDoMes('2027-01');return [v.mes,r(valorFaturaMes(c,v.mes)),limiteDoCartao(c).disponivel,r(state.settings.fixedExpenses.reduce((s,f)=>contaNoMes(f,'2027-01')&&!p.includes(f.id)?s+valorConta(f,'2027-01'):s,0))]})()")
            T = lambda: pg.evaluate("document.getElementById('content').innerText.replace(/\\u00a0/g,' ')")
            compra = lambda i, v, d: pg.evaluate("([i,v,d])=>{state.transactions=[...state.transactions,{id:i,type:'expense',value:v,description:'X',date:d,timestamp:Date.now(),paymentMethod:'crédito',cardName:'Verde',category:'outros'}];render()}", [i, v, d])
            ok(await G() == ['2027-01', 419.85, 580.15, 419.85], f'aberta e sem pagar: janeiro {await G()}')
            await pg.evaluate("()=>{const s=state.settings,f=faturaContaDoCartao(s.cards[0]);s.paidFixed={...(s.paidFixed||{})};const m=state.month;state.month='2027-01';setPaidFixed([f.id]);state.month=m;s.paidValores={'2027-01':{[f.id]:419.85}};s.paidEm={'2027-01':{[f.id]:'2026-12-28'}};render()}")
            g = await G(); t = await T(); l = t.split('Verde')[1][:140]; ok(g == ['2027-02', 0, 1000, 0], f'pagou adiantado: passa para fevereiro e o limite volta {g}'); ok('fatura aberta · vence 18/02' in l and 'fecha 13/02' in l and 'paga' not in l and 'depois' not in l, 'a lista mostra só a de fevereiro ' + repr(l))
            q = await pg.evaluate("[...document.querySelectorAll('details')].map(d=>d.textContent.replace(/\\s+/g,' ')).find(x=>x.includes('Janeiro 2027'))||''"); ok('R$ 0,00' in q and 'já paga' in q, 'próximos meses: janeiro paga não soma ' + q[:110])
            await foto(pg, f'{nome}_pagoadiantado')
            S = lambda: pg.evaluate("['2026-12','2027-01'].map(m=>[Math.round(saidaDoMes(getMonthTx(m),m)*100)/100,m].shift())")
            x = await S(); ok(x == [419.85, 0], f'o dinheiro sai em dezembro, quando foi pago, e não em janeiro {x}'); ok((await pg.evaluate('mesQueVem().comprometido')) == 0, 'o mês que vem não começa com o que já foi pago')
            await compra('v3', 30, '2026-12-28'); g = await G(); ok(g == ['2027-02', 30, 970, 0], f'compra no mesmo dia, depois de pagar: soma em fevereiro {g}')
            await compra('v4', 50, '2027-01-05'); g = await G(); ok(g == ['2027-02', 80, 920, 0], f'compra antes do fechamento também {g}'); await compra('v5', 7, '2027-01-14'); g = await G(); ok(g == ['2027-02', 87, 913, 0], f'e a de depois do fechamento {g}'); t = await T(); ok('depois do pagamento' not in t and 'depois que você' not in t and 'R$ 87,00' in t, 'sem aviso na lista de cartões')
            await pg.evaluate("abrirCartao(0)"); await pg.wait_for_timeout(300); t = await T(); ok('Compras até 13/01' in t and 'R$ 80,00' in t and 'R$ 87,00' in t and 'depois que você' not in t, 'dentro de fevereiro, a soma fecha: 80 até 13/01 mais 7'); await foto(pg, f'{nome}_resto')
            await pg.evaluate("state.month='2027-01';state.cartaoAberto=null;state.financa='contas';render()"); await pg.wait_for_timeout(200); t = await T(); ok('em compras' not in t and 'Já paguei' not in t, 'Contas a pagar sem aviso do cartão pago'); await foto(pg, f'{nome}_contas')
            v = await pg.evaluate("(()=>{const c=state.settings.cards[0],f=faturaContaDoCartao(c);guardarAjusteFatura(f,'2027-02',100);const a=valorFaturaMes(c,'2027-02');state.transactions=[...state.transactions,{id:'v6',type:'expense',value:9,description:'X',date:'2027-01-06',timestamp:3,paymentMethod:'crédito',cardName:'Verde',category:'outros'}];render();const b=valorFaturaMes(c,'2027-02');guardarAjusteFatura(f,'2027-02',null);state.transactions=state.transactions.filter(t=>t.id!=='v6');render();return [a,b,valorFaturaMes(c,'2027-02')]})()"); ok(v == [100, 109, 87], f'total digitado em fevereiro não conta a sobra duas vezes {v}')
            v = await pg.evaluate("(()=>{const s=state.settings,c=s.cards[0],f=faturaContaDoCartao(c),r=n=>Math.round(n*100)/100,q=JSON.stringify([s.paidFixed,s.paidValores,s.paidEm]),n=state.transactions,m=state.month;state.month='2027-02';setPaidFixed([f.id]);state.month=m;s.paidValores['2027-02']={[f.id]:87};s.paidEm['2027-02']={[f.id]:'2027-01-14'};const a=[faturaDaVez(c).mes,r(valorFaturaMes(c,'2027-03')),limiteDoCartao(c).disponivel];state.transactions=[...n,{id:'v7',type:'expense',value:11,description:'X',date:'2027-01-20',timestamp:4,paymentMethod:'crédito',cardName:'Verde',category:'outros'}];const b=[r(valorFaturaMes(c,'2027-03')),limiteDoCartao(c).disponivel];state.transactions=n;[s.paidFixed,s.paidValores,s.paidEm]=JSON.parse(q);state.month='2027-02';setPaidFixed([]);state.month=m;render();return [a,b]})()"); ok(v == [['2027-03', 0, 1000], [11, 989]], f'pagou fevereiro adiantado também: segue para março {v}')
            await pg.evaluate("()=>{const s=state.settings,f=faturaContaDoCartao(s.cards[0]);s.paidAntes={'2027-01':{[f.id]:[{v:419.85,em:'2026-12-28'}]}};s.paidValores['2027-01'][f.id]=499.85;s.paidEm['2027-01'][f.id]='2027-01-06'}"); x = await S(); ok(x == [419.85, 80], f'quem já tinha pago em duas vezes: cada parte no mês dela {x}')
            await pg.evaluate("()=>{const s=state.settings;s.fixedExpenses.push({id:'luz',name:'Luz',value:120,dueDay:10,category:'moradia'});const m=state.month;state.month='2027-01';setPaidFixed([...getPaidFixed(),'luz']);s.paidValores['2027-01'].luz=120;s.paidEm['2027-01'].luz='2026-12-29'}"); x = await S(); d = await pg.evaluate("contasComoDespesa('2026-12').map(t=>[t.description,t.date,t.value])"); ok(x == [539.85, 80] and d == [['Luz (de janeiro)', '2026-12-29', 120]], f'conta comum paga adiantada também {x} {d}')
            await pg.evaluate("()=>{state.settings.paidEm['2027-01'].luz='2027-02-03'}"); x = await S(); ok(x == [419.85, 200], f'paga atrasada continua no mês dela {x}')
            await pg.evaluate("()=>{delete state.settings.paidAntes;const f=faturaContaDoCartao(state.settings.cards[0]);state.settings.paidValores['2027-01'][f.id]=450;state.settings.paidEm['2027-01'][f.id]='2027-01-10';render()}"); ok((await G())[1] == 7, f'pagou com valor diferente do lançado: não inventa sobra {await G()}')
            ok(not pg.erros, f'sem erro {pg.erros[:2]}'); await c.close()
            # o que se apaga some da nuvem, e não volta ao abrir de novo
            c, pg = await nova(br, '2026-12-27T10:00', perm='granted'); casa = pg.b.d['casas/c1']
            await pg.evaluate(MONTA); await pg.evaluate('saveSettings();saveFixedToFirestore()'); await pg.wait_for_timeout(500)
            await pg.evaluate("()=>{const s=state.settings;s.paidEm={'2026-12':{z:'2026-12-10'}};s.clientesPagos={'2026-12':{k1:{valor:50}}};return saveFixedToFirestore()}"); await pg.wait_for_timeout(300)
            ok('z' in casa['paidEm']['2026-12'] and 'k1' in casa['clientesPagos']['2026-12'] and 'fat_ouro' in casa['faturaAjuste']['2027-01'], 'subiu')
            await pg.evaluate("()=>{const s=state.settings;delete s.paidEm['2026-12'].z;delete s.clientesPagos['2026-12'].k1;guardarAjusteFatura(faturaContaDoCartao(cartaoPorNome('Ouro')),'2027-01',null);return saveFixedToFirestore()}"); await pg.wait_for_timeout(300); casa = pg.b.d['casas/c1']
            ok('z' not in casa['paidEm']['2026-12'] and 'k1' not in casa['clientesPagos']['2026-12'] and 'fat_ouro' not in casa['faturaAjuste']['2027-01'], 'apagado sai da nuvem: data de pagamento, cobrança e total de fatura')
            casa['paidEm']['2026-12']['outro'] = '2026-12-11'; pg.b.ver += 1; await pg.evaluate("()=>{state.settings.paidEm['2026-12'].meu='2026-12-12';return saveFixedToFirestore()}"); await pg.wait_for_timeout(300); ok(sorted(pg.b.d['casas/c1']['paidEm']['2026-12']) == ['meu', 'outro'], 'e o que a outra pessoa fez continua')
            mes = pg.b.d['casas/c1/meses/2026-12'] = {'itens': {'de-la': {'id': 'de-la', 'type': 'expense', 'value': 5, 'description': 'Dela', 'date': '2026-12-26', 'category': 'outros'}}}
            await pg.evaluate("()=>nuvemSalvarTx({id:'t1',type:'expense',value:30,description:'Bota',date:'2026-12-20',paymentMethod:'crédito',cardName:'Roxo',installments:3,category:'outros'})"); await pg.evaluate("()=>nuvemSalvarTx({id:'t1',type:'expense',value:30,description:'Bota',date:'2026-12-20',paymentMethod:'pix',category:'outros'})")
            it = pg.b.d['casas/c1/meses/2026-12']['itens']; ok('cardName' not in it['t1'] and 'installments' not in it['t1'] and 'de-la' in it, 'editar de crédito para pix tira o cartão e as parcelas da nuvem, sem tocar no resto')
            await pg.evaluate("()=>nuvemSalvarTx({id:'171.5',type:'expense',value:7,description:'Antigo',date:'2026-12-20',category:'outros'})"); ok('171.5' in pg.b.d['casas/c1/meses/2026-12']['itens'], 'lançamento com número antigo também sobe')
            await pg.evaluate("async()=>{_comprovantesIndex={a_1:[{id:'x'}],b_1:[{id:'y'}]};await salvarIndiceComprovantes();delete _comprovantesIndex.a_1;await salvarIndiceComprovantes('a_1')}"); ok(list(pg.b.d['casas/c1']['comprovantesIndex']) == ['b_1'], 'último comprovante apagado não volta')
            await pg.reload(); await pg.wait_for_function(VISTO, timeout=30000, polling=50); await pg.wait_for_timeout(1500); ok(await pg.evaluate("!((state.settings.faturaAjuste||{})['2027-01']||{}).fat_ouro&&valorFaturaMes(cartaoPorNome('Ouro'),'2027-01')===978.37"), 'abriu de novo: o valor antigo não voltou'); ok(not pg.erros, f'sem erro {pg.erros[:2]}'); await c.close(); await br.close()
srv_ = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv_.terminate()
print('FATURAS OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
