#!/usr/bin/env python3
"""Tenta quebrar o lançamento: datas com ano, negação, dois valores, frase sem
valor, autoria no casal, centavo de parcela e número de lançamento repetido.
Nasceu em 26/12/2026: os outros testes só usavam frases que deveriam dar certo."""
import asyncio, os, sys, json, subprocess
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = '2026-12-26'
# frase, valor (None = tem que pedir revisão), data, tipo, parcelas
C = [
 ("Paguei R$ 35,00 em 20/12/2026", 35, '2026-12-20'), ("Paguei 35 em 20/12/26 no mercado", 35, '2026-12-20'), ("Paguei 35 em 20-12-2026", 35, '2026-12-20'),
 ("Gastei 20 em 01/12", 20, '2026-12-01'), ("dia 20/12 gastei 48,90 no mercado", 48.9, '2026-12-20'), ("Gastei 15 em 20 de dezembro", 15, '2026-12-20'),
 ("Gastei 15 no dia 28 de dezembro", 15, '2025-12-28'), ("gastei 60 em 5 de novembro de 2026 na farmácia", 60, '2026-11-05'), ("Gastei 40 em 30/12", 40, '2025-12-30'),
 ("Recebi R$ 70 em 29/02/2024", 70, '2024-02-29', 'income'), ("20/12/2026 mercado 40", 40, '2026-12-20'),
 ("Paguei 35 em 31/02/2026", None), ("Mercado 40 em 01/01/2027", None), ("Paguei em 20/12/2026", None), ("gastei 30 em 20/12 e 21/12", None),
 ("parcela 3/12 do sofá 200 reais", 200, H), ("comprei 1/2 quilo de queijo por 30", 30, H), ("paguei ipva 2026 900 reais", 900, H), ("gastei 2026 reais no notebook", 2026, H), ("comprei um celular de 2026", None if False else 'livre', H),
 ("Recebi um pix", None), ("Recebi um pagamento", None), ("comprei uma pizza", None), ("comprei duas pizzas", None), ("Paguei 0 reais", None), ("gastei no mercado", None),
 ("recebi um pix de 80", 80, H, 'income'), ("comprei uma pizza por 45", 45, H), ("comprei duas camisas cinquenta reais", 50, H), ("comprei três pães seis reais", 6, H),
 ("Não gastei 90, cancelei a compra", None), ("não paguei os 50 da luz", None), ("cancelei a compra de 90", None), ("desisti do tênis de 300", None),
 ("paguei 40 de multa porque cancelei a internet", 40, H), ("gastei 30 no mercado e não achei café", 30, H),
 ("Amanhã vou pagar 120 de internet", None), ("vou pagar 200 de luz", None), ("recebo semana que vem 500", None), ("comprei 30 de carne para o churrasco de amanhã", 30, H), ("tive que pagar 80 de táxi", 80, H), ("precisei comprar 25 de remédio", 25, H),
 ("Gastei 8,50 no ônibus e 15,00 no almoço", None), ("Gastei 50 no bar e 80 no mercado", None), ("gastei vinte no bar e trinta no mercado", None), ("Gastei 50,00 e 80,00", None), ("Duas compras de 50 e 80", None), ("paguei 30 na farmácia e gastei 20 no pão", None), ("gastei 10 no pão, 20 no leite", None),
 ("gastei três e duzentos", 3200, H), ("Gastei três e duzentos no mercado", 3200, H), ("gastei um e quinhentos na geladeira", 1500, H), ("paguei 3 e 200 no conserto", 3200, H), ("paguei 3 e duzentos no conserto", 3200, H), ("gastei doze e quinhentos na reforma", 12500, H), ("gastei dois e trezentos e cinquenta reais no notebook", 2350, H), ("recebi quatro e oitocentos de salário", 4800, H, 'income'), ("gastei dois e quinhentos no cartão em 5x", 2500, H, 'expense', 5), ("gastei três e duzentos ontem no mercado", 3200, '2026-12-25'), ("gastei três mil e duzentos no conserto", 3200, H), ("gastei 3 mil e 200 no conserto", 3200, H),
 ("gastei vinte e cinco e quinhentos no carro", None), ("gastei cinquenta e duzentos", None), ("gastei três e duzentos no mercado e 50 no bar", None), ("duas compras de 5 e 200", None), ("gastei três e cinquenta no pão", 3.5, H), ("gastei duzentos e três no mercado", 203, H), ("gastei duzentos e cinquenta no mercado", 250, H), ("gastei cento e três no mercado", 103, H), ("gastei 3,200 no pão", None if False else 'livre', H),
 ("Gastei 50 e 80", 50.8, H), ("Gastei 50 e 80 no bar", 50.8, H), ("Gastei 50 e 80 ontem", 50.8, '2026-12-25'), ("Gastei 50 reais e 80 centavos", 50.8, H),
 ("gastei vinte e cinco no mercado", 25, H), ("gastei vinte e dois reais no pão", 22, H), ("gastei cento e vinte e cinco no mercado", 125, H), ("mil e duzentos no conserto", 1200, H), ("gastei dois mil no notebook", 2000, H), ("gastei cinco no pão", 5, H), ("gastei dez conto no lanche", 10, H), ("gastei cinco reais", 5, H), ("gastei um real no chiclete", 1, H), ("gastei doze e cinquenta no café", 12.5, H),
 ("Comprei 2 cafés por 18 reais no pix", 18, H), ("abasteci 40,5 litros por 250,00", 250, H), ("comprei 1,5 kg de carne por 62,90", 62.9, H), ("gastei 100 no mercado no cartão em 3x", 100, H, 'expense', 3), ("Comprei uma geladeira em 10x de 200 reais", 2000, H, 'expense', 10), ("televisão em 12x de 199,90", 2398.8, H, 'expense', 12),
 ("Paguei R$ 1.234,56 de aluguel", 1234.56, H), ("Gastei 1.50 no ônibus", 1.5, H), ("Padaria 0,01", .01, H), ("Recebi 1.500,00 de freela", 1500, H, 'income'), ("Gastei 40 com Uber anteontem", 40, '2026-12-24'), ("gastei 99 no mercado e paguei no pix", 99, H), ("gastei 50 no mercado e na farmácia", 50, H),
]
async def main():
    ruim = 0
    def ok(c, t):
        nonlocal ruim
        if not c: ruim += 1; print('FALHA ', t)
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8791', '-d', RAIZ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        async with async_playwright() as p:
            for B in (p.chromium, p.webkit):
                b = await B.launch(); g = await b.new_page(viewport={'width': 390, 'height': 844}, timezone_id='America/Maceio')
                await g.add_init_script("{const D=Date,z=D.now(),a=new D('2026-12-26T12:00:00-03:00').getTime();window.Date=class extends D{constructor(...x){x.length?super(...x):super(a+D.now()-z)}static now(){return a+D.now()-z}}}")
                erros = []; g.on('pageerror', lambda e: erros.append(str(e)))
                for _ in range(40):
                    try: await g.goto('http://127.0.0.1:8791/app/?demo=1&limpo=1'); break
                    except Exception: await asyncio.sleep(.25)
                await g.wait_for_timeout(2500)
                await g.evaluate("localStorage.setItem('ff_festa',todayStr()+'|3|0|*');document.getElementById('ffFesta')?.remove()")
                R = await g.evaluate("async f=>{const o=[];for(const x of f)o.push(await callAI(x));return o}", [c[0] for c in C])
                for c, r in zip(C, R):
                    if c[1] == 'livre': continue
                    if c[1] is None: ok(not r['valid'], f'{B.name}: "{c[0]}" lançou {r.get("value")}'); continue
                    ok(r['valid'] and abs(r['value'] - c[1]) < .001 and r['date'] == c[2] and (len(c) < 4 or r['type'] == c[3]) and (len(c) < 5 or r['installments'] == c[4]), f'{B.name}: "{c[0]}" deu {r.get("value")} em {r.get("date")} {r.get("review") or ""}')
                    ok(not any(x in str(r['description']) for x in ('/', '2026', 'dezembro')), f'{B.name}: título com data "{r["description"]}"')
                # Pela tela: frase recusada não grava, avisa e continua na caixa
                r = await g.evaluate("async()=>{state.view='launch';_launchTab='text';state.lastResult=null;render();const n=state.transactions.length;document.getElementById('cmdInput').value='Recebi um pix';await handleTextSubmit();return [state.transactions.length-n,state.lastResult.ok,document.body.innerText.includes(state.lastResult.msg)]}")
                await g.screenshot(path=f'/tmp/recusa_{B.name}.png'); await g.click('text=Corrigir a frase'); r.append(await g.evaluate("document.getElementById('cmdInput').value"))
                ok(r == [0, False, True, 'Recebi um pix'], f'{B.name}: frase recusada na tela {r}')
                # Autoria: quem foi escolhido fica; sem escolha, quem está usando
                r = await g.evaluate("""async()=>{const o=[],bak=state.settings.person;for(const eu of['patrão','patroa']){state.settings.person=eu;for(const q of['eu','esposa',null]){const t=await saveTx({type:'expense',value:1,description:'t',category:'outros',person:q,date:todayStr(),paymentMethod:'pix'});o.push(t.person)}
                  state.view='launch';_launchTab='manual';state.lastResult=null;render();o.push(document.getElementById('mPerson')?.value)}state.settings.person=bak;return o}""")
                ok(r == ['eu', 'esposa', 'eu', 'eu', 'eu', 'esposa', 'esposa', 'esposa'], f'{B.name}: autoria {r}')
                # Lançamentos no mesmo milésimo não repetem número
                r = await g.evaluate("(()=>{const d=Date.now;Date.now=()=>1798297200000;const s=new Set();for(let i=0;i<300;i++)s.add(novoIdTx());Date.now=d;return [s.size>=299,parseInt([...s][0])]})()")
                ok(r == [True, 1798297200000], f'{B.name}: número do lançamento {r}')
                # Parcelas: 22 mil compras. A soma fecha e divisão exata dá parcela exata
                r = await g.evaluate("""(()=>{let e=0,s=0;for(let n=2;n<=12;n++)for(let c=1;c<=2000;c++){const v=c*n/100,p=impactosDaTransacao({type:'expense',paymentMethod:'crédito',date:'2026-12-01',value:v,installments:n});if(p.some(x=>Math.abs(x.valor-c/100)>.0001))e++;if(Math.abs(p.reduce((a,x)=>a+x.valor,0)-v)>.001)s++}
                  const q=impactosDaTransacao({type:'expense',paymentMethod:'crédito',date:'2026-12-01',value:100,installments:3}).map(x=>x.valor);return [e,s,q]})()""")
                ok(r == [0, 0, [33.33, 33.33, 33.34]], f'{B.name}: parcelas {r}')
                ok(not erros, f'{B.name}: {erros[:2]}'); await b.close()
    finally: srv.kill()
    print(f'{len(C)} frases em 2 navegadores'); print('FALHOU' if ruim else 'DINHEIRO OK'); sys.exit(bool(ruim))
asyncio.run(main())
