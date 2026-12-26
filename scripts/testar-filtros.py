"""Histórico: busca, período, etiqueta com as datas, totais, data inteira no celular e olhinho em toda senha."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
PORTA = 8861; RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); falhas = []
def ok(c, t):
    print('  ok  ' if c else 'FALHA ', t)
    if not c: falhas.append(t)
DADOS = """()=>{localStorage.setItem('ff_festa',todayStr()+'|3|0|*');const t=(id,d,v,c,n,ty='expense')=>({id,type:ty,value:v,description:n,category:c,date:d,paymentMethod:'pix',person:'eu',timestamp:Date.parse(d),valid:true});
 state.month='2026-12';state.transactions=[t('a','2026-12-25',100,'transporte','Gasolina'),t('b','2026-12-01',200,'transporte','Gasolina'),t('c','2026-08-05',150,'transporte','Gasolina'),t('d','2026-07-02',13,'transporte','Estacionamento'),t('e','2026-12-10',70,'alimentacao','Mercado'),t('f','2026-12-05',1000,'salario','Salario','income')];state.view='history';render()}"""
async def rodar():
    async with async_playwright() as p:
        for B in (p.webkit, p.chromium):
            b = await B.launch(); print(B.name)
            c = await b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='pt-BR', timezone_id='America/Maceio'); pg = await c.new_page(); erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
            await pg.clock.set_fixed_time('2026-12-25T21:30:00-03:00'); await pg.goto(f'http://127.0.0.1:{PORTA}/app/?demo=1&limpo=1'); await pg.wait_for_timeout(2500); await pg.evaluate(DADOS)
            ids = lambda: pg.evaluate("_histListaAtual.map(t=>t.id).sort().join('')")
            txt = lambda: pg.inner_text('#content')
            await pg.evaluate("_histBusca='Transporte';render()"); ok(await ids() == 'ab', 'busca com Este mês mostra só este mês'); t = await txt(); ok('Buscando em todos os meses' not in t and 'Ver mais 2 em outras datas' in t, 'e oferece o que ficou de fora')
            ok('300,00' in t, 'total de despesas é o do que está na tela')
            await pg.get_by_text('Ver mais 2 em outras datas').tap(); ok(await ids() == 'abcd', 'um toque mostra todas as datas')
            await pg.evaluate("setHistFilter('month')")
            # Pela tela, do jeito que a pessoa faz
            await pg.evaluate("abrirFiltrosHist()"); await pg.select_option('#folhaFiltros select[data-g=per]', 'period'); await pg.fill('#ffDe', '2026-07-01'); await pg.fill('#ffAte', '2026-08-31'); await pg.wait_for_timeout(200)
            for i, q in (('ffDe', '01/07/2026'), ('ffAte', '31/08/2026')):
                r = await pg.evaluate("i=>{const v=document.querySelector('#'+i).parentNode.querySelector('.vd');return [v.textContent,v.scrollWidth<=v.clientWidth,getComputedStyle(v).display]}", i); ok(r == [q, True, 'block'], f'data inteira no campo {r}')
            await pg.screenshot(path=f'/tmp/f_{B.name}_1.png'); await pg.tap('#ffAplicar'); ok(await ids() == 'cd', 'entre duas datas com busca respeita as datas'); t = await txt(); ok('01/07/2026 a 31/08/2026' in t and 'Entre duas datas' not in t, 'etiqueta mostra as datas')
            await pg.screenshot(path=f'/tmp/f_{B.name}_2.png')
            await pg.evaluate("_histBusca='';_histFilter='month';_histCatF='alimentacao';render()"); t = await txt(); ok(await ids() == 'e' and '70,00' in t and '370,00' not in t, 'totais seguem o filtro de categoria')
            await pg.evaluate("_histCatF='';_histFrom=_histTo='';render();openEdit('a')"); await pg.wait_for_timeout(300); r = await pg.evaluate("[document.querySelector('#editDate').value,document.querySelector('#editDate').parentNode.querySelector('.vd').textContent]"); ok(r == ['2026-12-25', '25/12/2026'], f'editar lançamento mostra a data inteira {r}'); await pg.screenshot(path=f'/tmp/f_{B.name}_3.png'); await pg.evaluate("closeEdit()")
            await pg.evaluate("openEditModal('password')"); await pg.wait_for_timeout(300)
            for i in ('emField1', 'emField2', 'emField3', 'novaSenha1', 'novaSenha2'):
                r = await pg.evaluate("i=>{const e=document.getElementById(i),b=e.parentNode.querySelector('button');const a=e.type;b.click();const m=e.type,l=b.getAttribute('aria-label');b.click();return [a,m,l,e.type]}", i); ok(r == ['password', 'text', 'Esconder senha', 'password'], f'olhinho em {i}')
            await pg.fill('#emField2', 'abc123'); ok(await pg.input_value('#emField2') == 'abc123', 'senha continua sendo lida'); await pg.screenshot(path=f'/tmp/f_{B.name}_4.png')
            # Todas as combinações: busca x período x pagamento x categoria x quem x tipo, contra uma conta feita à parte
            r = await pg.evaluate("""()=>{ document.querySelectorAll('.edit-modal-bg').forEach(e=>e.classList.add('hidden'));
              let seed=7; const rnd=n=>(seed=seed*16807%2147483647)%n, cats=['transporte','alimentacao','saude'], nomes=['Gasolina','Mercado','Farmacia'], L=[];
              for(let i=0;i<90;i++){const k=rnd(3),d='2026-'+String(6+rnd(7)).padStart(2,'0')+'-'+String(1+rnd(28)).padStart(2,'0');L.push({id:'x'+i,type:rnd(5)?'expense':'income',value:(100+rnd(90000))/100,description:nomes[k],category:cats[k],date:d,paymentMethod:['pix','crédito','dinheiro'][rnd(3)],person:rnd(2)?'eu':'esposa',timestamp:Date.parse(d)+i,valid:true});}
              state.transactions=L; let n=0; const ruins=[];
              const PER={month:t=>t.date.startsWith('2026-12'),all:()=>true,period:t=>t.date>='2026-08-10'&&t.date<='2026-10-20'};
              for(const per in PER)for(const b of['','Mercado','gasol'])for(const pag of['','pix','crédito'])for(const cat of['','transporte','alimentacao'])for(const q of['','eu','esposa'])for(const tp of['','income','expense']){
                _histFilter=per;_histFrom='2026-08-10';_histTo='2026-10-20';_histBusca=b;_histPag=pag;_histCatF=cat;_histQuem=q;_histTipo=tp;
                const h=renderHistory(), semTipo=L.filter(t=>PER[per](t)&&(!b||t.description.toLowerCase().includes(b.toLowerCase()))&&(!pag||t.paymentMethod===pag)&&(!cat||t.category===cat)&&(!q||t.person===q)), esp=semTipo.filter(t=>!tp||t.type===tp);
                const so=x=>x.map(t=>t.id).sort().join(), tot=ty=>BRL(semTipo.filter(t=>t.type===ty).reduce((a,t)=>a+Math.round(t.value*100),0)/100);
                n++; if(so(_histListaAtual)!==so(esp)||!h.includes('>'+tot('income')+'<')||!h.includes('>'+tot('expense')+'<')) ruins.push([per,b,pag,cat,q,tp].join('/')); }
              _histBusca=_histPag=_histCatF=_histQuem=_histTipo='';_histFilter='month';_histFrom=_histTo=''; return [n,ruins.length,ruins.slice(0,3)]; }""")
            ok(r[0] == 729 and r[1] == 0, f'{r[0]} combinações de filtro, lista e totais batem {r[2]}')
            ok(not erros, f'sem erro na tela {erros[:2]}'); await b.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv.terminate()
print('FILTROS OK' if not falhas else f'{len(falhas)} FALHAS'); sys.exit(1 if falhas else 0)
