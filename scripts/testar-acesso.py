#!/usr/bin/env python3
"""Leitor de tela e teclado: nada que se toca fica sem nome, gráfico diz os valores,
Enter funciona no que não é botão, e o saldo aparece sem rolar em celular pequeno."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PORTA = 8878; falhas = []
def ok(c, t):
    print(('  ok   ' if c else '  FALHA ') + t)
    if not c: falhas.append(t)
SEM_NOME = r"""()=>{const nome=e=>{const l=e.getAttribute('aria-label')||e.title||(e.labels&&[...e.labels].map(x=>x.innerText).join(' '))||e.placeholder||'';if(l.trim())return l;
 if(/\p{L}|\p{N}/u.test(e.textContent||''))return e.textContent;const i=e.querySelector('img[alt]:not([alt=""])');return i?i.alt:''};
 return [...new Set([...document.querySelectorAll('button,a[href],input:not([type=hidden]),select,textarea,[role=button],[onclick]')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.height&&!e.closest('[aria-hidden=true]')&&!nome(e).trim()}).map(e=>(e.getAttribute('onclick')||e.id||e.className||e.tagName).toString().slice(0,60)))]}"""
async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            print(nome); b = await B.launch(); pg = await b.new_page(viewport={'width': 390, 'height': 844}); erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
            await pg.goto(f'http://127.0.0.1:{PORTA}/app/?demo=1'); await pg.evaluate("localStorage.setItem('ff_festa',todayStr()+'|3|0|*')"); await pg.wait_for_timeout(3500)
            telas = [('planning', k) for k in await pg.evaluate("SECOES_FIN.map(x=>x.k)")] + [(v, None) for v in ('dashboard', 'launch', 'history', 'charts', 'settings', 'compras', 'clientes', 'agenda', 'metas', 'aprender', 'indique')]
            for v, k in telas:
                await pg.evaluate("([v,k])=>{state.view=v;if(k)state.financa=k;state.orcCat=null;state.cartaoAberto=null;render();scrollTo(0,0)}", [v, k]); await pg.wait_for_timeout(700)
                r = await pg.evaluate(SEM_NOME); ok(not r, f'{k or v}: tudo que se toca tem nome {r[:4]}')
                q = await pg.evaluate("[...document.querySelectorAll('#content [onclick]:not(button):not(a):not(input):not(select):not(textarea):not(label)')].filter(e=>e.offsetParent&&!e.hasAttribute('tabindex')).map(e=>e.getAttribute('onclick').slice(0,40))"); ok(not q, f'{k or v}: tudo se alcança pelo teclado {q[:3]}')
            await pg.evaluate("state.view='charts';render()")
            try: await pg.wait_for_function("/R\\$/.test(document.getElementById('catChart')?.getAttribute('aria-label')||'')", timeout=9000)
            except Exception: pass
            g = await pg.evaluate("['catChart','dailyChart','placesChart','trendChart'].map(i=>document.getElementById(i)?.getAttribute('aria-label')||'')"); ok(all('R$' in x for x in g), 'os quatro gráficos dizem os valores')
            soma = await pg.evaluate("getCatTotals(getMonthTx()).every(c=>document.getElementById('catChart').getAttribute('aria-label').includes(BRL(c.value)))"); ok(soma, 'todas as categorias estão na descrição, com o valor certo')
            await pg.evaluate("localStorage.setItem('ff_ocultar','1');render()"); await pg.wait_for_timeout(900); g = await pg.evaluate("['catChart','dailyChart','placesChart','trendChart'].map(i=>document.getElementById(i)?.getAttribute('aria-label')||'')"); ok(all('escondidos' in x and 'R$' not in x for x in g), 'olhinho fechado: o gráfico não conta os valores')
            await pg.evaluate("localStorage.removeItem('ff_ocultar');state.view='dashboard';render();scrollTo(0,0)"); await pg.wait_for_timeout(700)
            await pg.evaluate("(()=>{const f=state.settings.fixedExpenses.find(x=>!x.fatura);setPaidFixed([f.id]);state.view='planning';state.financa='contas';render()})()"); await pg.wait_for_timeout(500); cx = await pg.evaluate("[true,false].map(m=>{const e=[...document.querySelectorAll('#content .fixed-card input[type=checkbox]')].find(x=>x.checked===m);if(!e)return null;const c=getComputedStyle(e);return [c.backgroundColor,c.backgroundImage!=='none',c.borderTopLeftRadius,e.offsetWidth]})"); ok(cx[0] and cx[1] and cx[0][0] == 'rgb(43, 197, 152)' and cx[0][1] and not cx[1][1] and cx[1][2] == '7px', f'caixinha marcada é diferente da vazia {cx}')
            o = await pg.evaluate("(()=>{const c=Object.keys(state.settings.budgets).find(k=>state.settings.budgets[k]>0),h=todayStr(),t=x=>orcamentoDepois({type:'expense',value:47,category:c,date:h,paymentMethod:'pix',...x}),antes=(getCatTotals(getMonthTx(mesAtualReal())).find(x=>x.name===c)||{}).value||0;const r=t({});localStorage.setItem('ff_ocultar','1');const esc=t({});localStorage.removeItem('ff_ocultar');return [Math.round((r.total-antes)*100),r.budget===state.settings.budgets[c],esc===null,t({category:'semlimite'})===null]})()"); ok(o == [4700, True, True, True], f'gasto novo mostra o total da categoria e o limite; escondido ou sem limite, não {o}')
            await pg.evaluate("state.view='dashboard';render();scrollTo(0,0)"); await pg.wait_for_timeout(700)
            await pg.locator('.month-nav h2').focus(); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(600); ok(await pg.locator('#seletorMes').count() == 1, 'Enter no nome do mês abre a escolha'); ok(not erros, f'sem erro {erros[:2]}'); await pg.close()
            for w, h in ((320, 568), (360, 740), (390, 844)):
                pg = await b.new_page(viewport={'width': w, 'height': h}); await pg.goto(f'http://127.0.0.1:{PORTA}/app/?demo=1'); await pg.evaluate("localStorage.setItem('ff_festa',todayStr()+'|3|0|*')"); await pg.wait_for_timeout(3000)
                await pg.evaluate("state.settings.fixedExpenses=[];render();scrollTo(0,0)"); await pg.wait_for_timeout(400)
                r = await pg.evaluate("[[...document.querySelectorAll('#content .big-num')].find(e=>e.offsetParent).getBoundingClientRect().bottom,document.querySelector('.nav').getBoundingClientRect().top]"); ok(r[0] <= r[1], f'{w} x {h}: saldo na primeira tela {[round(x) for x in r]}'); await pg.close()
            await b.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv.terminate()
print('ACESSO OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
