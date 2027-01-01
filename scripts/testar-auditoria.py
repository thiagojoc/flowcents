#!/usr/bin/env python3
"""Casos da auditoria externa de 25/12/2026: gráficos, importação de extrato,
modo profissional, agenda, investimentos, busca, "Posso comprar?", volta depois
de sumir, rascunho, teclado e valores escondidos."""
import asyncio, os, sys, subprocess
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ruim = 0
def ok(c, t, extra=''):
    global ruim
    print('  ok  ' if c else 'FALHA ', t, '' if c else extra, flush=True); ruim += not c
async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8794', '-d', RAIZ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        async with async_playwright() as p:
            for B in (p.chromium, p.webkit):
                b = await B.launch(); N = B.name; g = await b.new_page(viewport={'width': 390, 'height': 844}, timezone_id='America/Maceio')
                g.set_default_timeout(20000)
                await g.add_init_script("{const D=Date,z=D.now(),a=new D('2026-12-26T12:00:00-03:00').getTime();window.Date=class extends D{constructor(...x){x.length?super(...x):super(a+D.now()-z)}static now(){return a+D.now()-z}}}")
                erros = []; g.on('pageerror', lambda e: erros.append(str(e))); g.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
                for _ in range(40):
                    try: await g.goto('http://127.0.0.1:8794/app/?demo=1&limpo=1'); break
                    except Exception: await asyncio.sleep(.25)
                await g.wait_for_timeout(2500)
                await g.evaluate("localStorage.setItem('ff_festa',todayStr()+'|3|0|*');document.getElementById('ffFesta')?.remove();window.__bak=JSON.stringify([state.settings,state.transactions]);window.volta=()=>{const [a,b]=JSON.parse(__bak);state.settings=a;state.transactions=b;state.month=mesAtualReal();state.lastResult=null;_agForm=_cliForm=null}")
                E = g.evaluate
                # 1. Gráficos fecham igual ao Início
                r = await E("""(()=>{volta();state.view='dashboard';render();const el=document.querySelector('[data-sobra=contas]')||document.querySelector('[data-sobra=saldo]');const sobra=+el.dataset.v,rt=ritmoDoMes(sobra),pj=projecaoDoMes(state.month);const a=aberturaDoMes(state.month),ent=calcIncome(getMonthTx())+a.eu+a.esposa+a.casa;return [rt.fim,pj.saldo,ent-pj.projetado,pj.projetado>=pj.gasto,document.querySelector('.card-hero').getBoundingClientRect().top]})()""")
                ok(abs(r[0]-r[1]) < .01 and abs(r[0]-r[2]) < .01 and r[3], f'{N}: Gráficos e Início fecham igual', r); ok(r[4] < 420, f'{N}: saldo visível sem rolar', r[4])
                r = await E("(()=>{const a=ritmoDoMes(0).porDia;state.transactions.unshift({id:'x1',type:'expense',value:1000,category:'investimento',description:'CDB',date:todayStr(),paymentMethod:'pix',timestamp:Date.now()});const b=ritmoDoMes(0).porDia;volta();return [a,b]})()")
                ok(r[0] == r[1], f'{N}: aporte não vira gasto diário', r)
                r = await E("(()=>{const o=[];state.view='charts';for(const m of ['2026-11','2027-01','2026-12']){state.month=m;render();const t=document.getElementById('content').innerText;o.push([/esta semana/i.test(t),/não começou/i.test(t),/caíram|subiram/.test(t)])}volta();return o})()")
                ok(r[0][0] is False and r[1][:3] == [False, True, False] and r[2][0] is True and not r[2][1], f'{N}: semana só no mês de agora, mês futuro só previsto', r)
                r = await E("[pctSobra(5000,12.34),pctSobra(5000,0),pctSobra(1000,500),pctSobra(1000,1200),pctSobra(1000000,1)]"); ok(r == ['99,7%','100%','50%','-20%','99,9%'], f'{N}: não arredonda para 100%', r)
                # 2. Importação
                r = await E("['12,30 D','12,30 C','D 12,30','50abc','1,2,3','1.234','1.234,56','1,234.56','-45,90','(45,90)','45,90-','R$ 1.000,00','+10,5','1234.56','','0,10','12.345.678,90','1.23.4'].map(x=>{const v=parseValorExtrato(x);return isNaN(v)?null:v})")
                ok(r == [-12.3,12.3,-12.3,None,None,1234,1234.56,1234.56,-45.9,-45.9,-45.9,1000,10.5,1234.56,None,.1,12345678.9,None], f'{N}: valores do extrato', r)
                r = await E("[parseValorExtrato('-35.00000',true),parseValorExtrato('-1234.5',true),parseValorExtrato('100.000',true)]"); ok(r == [-35,-1234.5,100], f'{N}: valores do OFX', r)
                r = await E("['2026-12-250','2026-12-25','2026-12-25T10:00','25/12/20261','25/12/26','20261225','20261225120000[-3:BRT]','202612250','31/02/2026'].map(parseDataExtrato)")
                ok(r == [None,'2026-12-25','2026-12-25',None,'2026-12-25','2026-12-25','2026-12-25',None,None], f'{N}: datas do extrato', r)
                imp = """async(txt,cartao,nome)=>{state.view='launch';_launchTab='import';state.lastResult=null;_importItens=null;render();document.getElementById('impCartao').value=cartao;await arquivoExtrato({files:[new File([txt],nome||'a.csv')],value:''});return (_importItens||[]).map(i=>[i.desc,i.valor,i.tipo,i.repetido,i.sel])}"""
                async def importa(txt, cartao='', nome='a.csv'): return await g.evaluate("([t,c,n])=>("+imp+")(t,c,n)", [txt, cartao, nome])
                r = await importa('Data;Histórico;Valor;D/C\n10/12/2026;Padaria;12,30;D\n10/12/2026;Pix recebido;80,00;C\n10/12/2026;Quebrada;50abc;D')
                ok(sorted(x[:3] for x in r) == [['Padaria',12.3,'expense'],['Pix recebido',80,'income']] and await E("_importFora.length") == 1 and 'ficou de fora' in await g.inner_text('#content'), f'{N}: coluna D/C e linha rejeitada avisada', r)
                ok(len(await importa('10/12/2026;Padaria;-12,30')) == 1, f'{N}: uma linha sem cabeçalho')
                await E("volta();state.settings.cards=[{nome:'Nubank',fechamento:20,vencimento:27}];null")
                r = await importa('date,title,amount\n2026-12-10,Mercado,50.00\n2026-12-11,Posto,80.00\n2026-12-12,Pagamento,-300.00', 'Nubank'); ok([x[2] for x in r] == ['ignorar','expense','expense'], f'{N}: fatura com compra positiva', r)
                OFX = '<OFX>'+''.join(f'<STMTTRN><DTPOSTED>202612{d}<TRNAMT>{v}<FITID>{i}<MEMO>{m}</STMTTRN>' for d,v,i,m in (('10','-50.00','a1','Mercado'),('11','-5.00','a2','Metro'),('11','-5.00','a3','Metro'),('12','300.00','a4','Pagamento')))+'</OFX>'
                r = await importa(OFX, 'Nubank', 'f.ofx'); ok([x[2] for x in r] == ['ignorar','expense','expense','expense'] and all(x[4] for x in r[1:]), f'{N}: fatura com compra negativa e duas passagens iguais', r)
                ok('Está trocado' in await g.inner_text('#content'), f'{N}: botão de inverter'); a = await E("_importItens.map(i=>i.tipo).join()"); await E("inverterImport()"); c = await E("_importItens.map(i=>i.tipo).join()"); await E("inverterImport()"); ok(a != c and a == await E("_importItens.map(i=>i.tipo).join()"), f'{N}: inverter vai e volta')
                n0 = await E("state.transactions.length"); await E("confirmarImport()"); ok(await E("state.transactions.length") == n0+3 and await E("new Set(state.transactions.map(t=>String(t.id))).size===state.transactions.length"), f'{N}: importou três, sem número repetido')
                r = await importa(OFX, 'Nubank', 'f.ofx'); ok(all(x[3] and not x[4] for x in r if x[2]=='expense'), f'{N}: reimportar o OFX não duplica', r)
                r = await importa('date,title,amount\n2026-12-11,Metro,5.00\n2026-12-11,Metro,5.00\n2026-12-11,Metro,5.00', 'Nubank'); ok(sorted(x[3] for x in r) == [False,True,True], f'{N}: CSV depois do OFX: só a terceira é nova', r)
                r = await importa('10/12/2026;Mercado;-50,00\n10/12/2026;Pix;50,00'); ok(not any(x[3] for x in r), f'{N}: compra no cartão não esconde saída da conta', r)
                # 3. Clientes
                await E("volta();state.settings.modoPro=true;state.settings.agenda=[];state.settings.clientesPagos={};state.settings.clientes=[{id:'c1',nome:'Ana',valor:380,dia:10,ativo:true,criadoEm:'2026-08-01',aulaDias:[]},{id:'c2',nome:'Bia',valor:450,dia:5,ativo:true,criadoEm:'2026-12-01',aulaDias:[]}];null")
                await E("clientePagou('c1')"); await E("clientePagou('c2')"); ok(await E("resumoClientes('2026-12').recebido") == 830, f'{N}: recebido 830')
                await E("confirmar=async()=>true;alternarAtivo('c1')"); r = await E("(()=>{const r=resumoClientes('2026-12');return [r.recebido,r.ativos,clienteNoMes(clientes()[0],'2027-01')]})()"); ok(r == [830,1,False], f'{N}: inativar não apaga o recebido', r)
                await E("excluirCliente('c1')"); ok(await E("resumoClientes('2026-12').recebido") == 830, f'{N}: excluir cliente não apaga o recebido')
                tid = await E("state.settings.clientesPagos['2026-12'].c2.txId"); await E(f"handleDelete('{tid}')"); ok(await E("!pagoCliente(clientes()[0],'2026-12')&&resumoClientes('2026-12').recebido===380"), f'{N}: excluir no Histórico reabre a cobrança')
                r = await E("(()=>{const c={id:'z',criadoEm:'2026-01-01',ativo:true,valor:100,dia:31,pausas:[{de:'2026-03-10',ate:'2026-05-02'},{de:'2026-07-01',ate:'2026-08-20'}],precos:[{ate:'2026-09',valor:70,dia:5}]};return [['02','03','04','05','06','07','08'].map(m=>clienteNoMes(c,'2026-'+m)),valorCliente(c,'2026-09'),valorCliente(c,'2026-10'),diaVencimento(c,'2026-09'),diaVencimento(c,'2026-11')]})()")
                ok(r == [[True,False,False,True,True,False,True],70,100,5,30], f'{N}: pausas e reajuste não mexem no passado', r)
                # reajuste pela tela
                await E("volta();state.settings.modoPro=true;state.settings.agenda=[];state.settings.clientesPagos={};state.settings.clientes=[{id:'c9',nome:'Caio',valor:200,dia:10,ativo:true,criadoEm:'2026-10-01',aulaDias:[]}];state.view='clients';_proAba='cobrancas';abrirCliente('c9');null"); await g.wait_for_timeout(250); await g.fill('#cliValor', '250,00'); await E("void salvarCliente()"); await g.click('#folhaEscolha button >> nth=0'); await g.wait_for_timeout(200)
                r = await E("['2026-10','2026-11','2026-12','2027-01'].map(m=>valorCliente(clientes()[0],m))"); ok(r == [200,200,250,250], f'{N}: reajuste daqui em diante', r)
                # 4. Agenda
                r = await E("""(()=>{volta();state.settings.agenda=[{id:'a1',titulo:'Consulta',data:'2027-01-08',hora:'09:00',dur:60},{id:'a2',titulo:'Tarde',data:'2026-12-30',hora:'23:30',dur:60}];
                  const n=(o)=>conflitosHorario({dur:60,...o},'x').map(c=>c.iso);return [n({data:'2027-01-01',hora:'09:00',semanal:true}),n({data:'2026-12-31',hora:'00:15'}),n({data:'2026-12-31',hora:'00:30'}),n({data:'2027-01-08',hora:'10:00'}),n({data:'2027-01-08',hora:'08:30'}),n({data:'2026-12-30',hora:'22:30'})]})()""")
                ok(r == [['2027-01-08'],['2026-12-31'],[],[],['2027-01-08'],[]], f'{N}: choque futuro e na meia-noite', r)
                await E("state.settings.modoPro=true;state.view='clients';_proAba='agenda';_agDia='2027-01-01';abrirHorario();null"); await g.fill('#agTitulo','Série'); await g.fill('#agData','2027-01-01'); await g.fill('#agHora','09:00'); await g.check('#agSemanal'); await E("void salvarHorario()"); await g.click('text=Salvar e pular só esse dia'); await g.wait_for_timeout(200)
                r = await E("[horariosDoDia('2027-01-08').length,horariosDoDia('2027-01-15').length,horariosDoDia('2027-01-01').length]"); ok(r == [1,1,1], f'{N}: pula só o dia em choque', r)
                # 5. Investimento
                r = await E("""(async()=>{volta();state.settings.investimentos=[];const a=await saveTx({type:'expense',value:200,description:'Investi no CDB',category:'investimento',person:'eu',date:todayStr(),paymentMethod:'pix'});const b=await saveTx({type:'expense',value:50,description:'Investi no CDB',category:'investimento',person:'eu',date:todayStr(),paymentMethod:'pix'});const o=[state.settings.investimentos[0].valor];confirmar=async()=>true;await handleDelete(a.id);o.push(state.settings.investimentos[0].valor);await handleDelete(b.id);o.push(state.settings.investimentos.length);
                  let k=0;const c=await saveTx({type:'expense',value:90,description:'Investi no CDB',category:'investimento',person:'eu',date:todayStr(),paymentMethod:'pix'});confirmar=async()=>++k===1;await handleDelete(c.id);o.push(state.settings.investimentos[0].valor);return o})()""")
                ok(r == [250,50,0,90], f'{N}: excluir aporte ajusta a posição só se a pessoa quiser', r)
                # 6. Busca e contador
                r = await E("""(()=>{volta();state.transactions=[{id:'1',type:'income',value:5000,description:'Bico',category:'outros',date:'2026-11-10',person:'eu'},{id:'2',type:'expense',value:10.51,description:'Pão',category:'outros',date:'2026-12-10',person:'eu'}];const n=q=>buscarNoHistorico(q).length;const o=[n('5000'),n('5000.00'),n('5.000,00'),n('R$ 5.000,00'),n('10.51'),n('10,51'),n('5.000')];state.view='history';_histTipo='expense';_histBusca='Bico';render();o.push(/Ver mais/.test(document.getElementById('content').innerText));_histTipo='';render();o.push(/Ver mais 1/.test(document.getElementById('content').innerText));_histBusca='';return o})()""")
                ok(r == [1,1,1,1,1,1,1,False,True], f'{N}: busca com ponto e contador', r)
                # 7. Posso comprar?
                await g.reload(); await g.wait_for_timeout(2500); await E("document.getElementById('ffFesta')?.remove();state.view='dashboard';render();null"); await g.click('#btnPosso'); await g.wait_for_timeout(250)
                n0 = await E("state.transactions.length"); sobra = await E("contaDaCompra(1,'',1).sobra")
                await g.fill('#pcValor','100,00'); r = float(await g.get_attribute('#pcDepois','data-v')); ok(abs(r-(sobra-100)) < .01, f'{N}: à vista tira da sobra', [r,sobra]); await g.screenshot(path=f'/tmp/posso_{N}_1.png')
                await g.fill('#pcValor','99999,00'); ok('Não cabe' in await g.inner_text('#pcRes'), f'{N}: não cabe')
                card = await E("cartoesAtivos()[0].nome"); await g.fill('#pcValor','600,00'); await g.select_option('#pcComo', card); await g.select_option('#pcParc','6'); t = await g.inner_text('#pcRes'); ok('100,00' in t and 'Última parcela' in t and '6 parcelas' in t, f'{N}: parcelado', t); await g.screenshot(path=f'/tmp/posso_{N}_2.png')
                ok(await E("state.transactions.length") == n0, f'{N}: só consultar não lança nada')
                await g.click('text=Comprei, quero lançar'); await g.wait_for_timeout(300); r = await E("['mValue','mPayment','mCard','mInstallments'].map(i=>document.getElementById(i).value)"); ok(r == ['600,00','crédito',card,'6'], f'{N}: leva para o lançamento', r)
                # 8. Rascunho
                await g.fill('#mDesc','Presente'); await E("switchLaunchTab('import');switchLaunchTab('quick');switchLaunchTab('manual');null"); ok(await g.input_value('#mDesc') == 'Presente' and await g.input_value('#mValue') == '600,00', f'{N}: rascunho volta')
                await E("handleManualSubmit()"); await g.wait_for_timeout(500); await E("resetLaunch();switchLaunchTab('manual');null"); ok(await g.input_value('#mDesc') == '', f'{N}: salvou, limpa o rascunho')
                # 9. Teclado
                await E("state.view='history';state.lastResult=null;render();null"); await g.focus('#btnFiltrarHist'); await g.keyboard.press('Enter'); await g.wait_for_timeout(300); dentro = True
                for _ in range(14): await g.keyboard.press('Tab'); dentro = dentro and await E("document.getElementById('folhaFiltros').contains(document.activeElement)")
                await g.keyboard.press('Escape'); await g.wait_for_timeout(200); ok(dentro and await E("!document.getElementById('folhaFiltros')&&document.activeElement.id==='btnFiltrarHist'"), f'{N}: Tab preso, Esc fecha e devolve o foco')
                # 10. Valores escondidos em todas as telas
                r = await E("(()=>{localStorage.setItem('ff_ocultar','1');const o=[];for(const v of ['dashboard','history','planning','charts']){state.view=v;render();if(/R\\$\\s?\\d/.test(document.getElementById('content').innerText))o.push(v)}localStorage.setItem('ff_ocultar','0');state.view='history';render();o.push(/R\\$\\s?\\d/.test(document.getElementById('content').innerText));return o})()")
                ok(r == [True], f'{N}: esconder vale em todas as telas', r)
                # 11. Voltou depois de sumir
                r = await E("""(async()=>{window.__simulador=1;localStorage.removeItem('ff_volta_visto');const V=864e5;state.transactions=[1,2,3,4,5,6].map(k=>({id:Date.now()-(8+k)*V,atualizadoEm:Date.now()-(8+k)*V,type:'expense',value:10,description:'x',category:'outros',date:isoDia(new Date(Date.now()-(8+k)*V)),timestamp:Date.now()-(8+k)*V}));state.view='dashboard';render();const o=[diasSemAnotar(),!!document.getElementById('cartaoVolta')];pedirValor=async()=>'350';await voltaTotal();render();o.push(state.transactions[0].value,!!document.getElementById('cartaoVolta'),diasSemAnotar());return o})()""")
                ok(r == [9,True,350,False,0], f'{N}: cartão de volta', r)
                ok(not erros, f'{N}: sem erro de código', erros[:3]); await b.close()
    finally: srv.kill()
    print('FALHOU' if ruim else 'AUDITORIA OK'); sys.exit(bool(ruim))
asyncio.run(main())
