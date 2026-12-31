#!/usr/bin/env python3
"""Nick: a conversa continua, lembra do assunto, e o gasto por categoria bate com o Histórico."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PORTA = 8881; falhas = []
def ok(c, t):
    print(('  ok   ' if c else '  FALHA ') + t)
    if not c: falhas.append(t)
MONTA = """()=>{const h=mesAtualReal(),a=somarMes(h,-1);state.month=h;state.settings.cards=[{nome:'Verde',fechamento:1,vencimento:8}];state.settings.fixedExpenses=[];prepararFaturas();const t=(id,v,d,p,x)=>({id,type:'expense',value:v,description:id,date:d,timestamp:1,paymentMethod:p,category:'alimentacao',...x});
 state.transactions=[t('Feira',50,h+'-02','pix'),t('Atacado',300,h+'-05','crédito',{cardName:'Verde'}),t('Cesta',600,h+'-06','crédito',{cardName:'Verde',installments:3}),t('Padaria',20,a+'-10','pix'),t('Onibus',12,h+'-03','pix',{category:'transporte'}),t('Entrou',999,h+'-03','pix',{type:'income',category:'salario'})];render()}"""
async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            print(nome); b = await B.launch(); pg = await b.new_page(viewport={'width': 390, 'height': 844}); erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
            await pg.goto(f'http://127.0.0.1:{PORTA}/app/?demo=1'); await pg.evaluate("localStorage.setItem('ff_festa',todayStr()+'|3|0|*')"); await pg.wait_for_timeout(3000); await pg.evaluate(MONTA)
            Q = lambda q: pg.evaluate("q=>respostaMascote(q).texto.replace(/\\u00a0/g,' ')", q)
            for q in ('Quanto gastei em alimentação?', 'quanto eu gastei com alimentacao este mês', 'gastos com mercado', 'quanto foi em alimentação'):
                x = await Q(q); ok('R$ 950,00' in x and '3 compras' in x, f'{q} -> {x}')
            ok('R$ 900,00 foi no Crédito' in x, 'e diz quanto foi no crédito'); x = await Q('No que mais gastei esse mês?'); ok('Alimentação, R$ 950,00 (R$ 900,00 no Crédito)' in x and 'Transporte, R$ 12,00' in x, x); x = await Q('quanto gastei este mês?'); ok('R$ 962,00' in x and 'R$ 900,00 no Crédito' in x, x)
            await pg.evaluate("verCategoriaNoHistorico('alimentacao',mesAtualReal())"); await pg.wait_for_timeout(500); h = await pg.evaluate("[_histCatF,calcExpense(getHistTx().filter(passaFiltroHist)),document.getElementById('content').innerText.includes('950,00')]"); ok(h == ['alimentacao', 950, True], f'o Histórico mostra o mesmo valor {h}')
            await pg.evaluate("limparFiltrosHist()"); x = await Q('e em transporte?'); ok('R$ 12,00' in x, 'continua: ' + x); x = await Q('e no mês passado?'); ok('não há compra' in x and 'Transporte' in x, 'lembra da categoria: ' + x)
            x = await Q('e em alimentação?'); ok('R$ 20,00' in x, 'lembra do mês: ' + x); await Q('quanto gastei em alimentação este mês'); x = await Q('quais foram?'); ok('Cesta, R$ 600,00' in x and 'Atacado' in x and 'Onibus' not in x, 'detalha: ' + x)
            x = await Q('como sair das dívidas'); ok('você gastou' not in x and 'não há compra' not in x, 'conselho não vira categoria: ' + x[:70]); x = await Q('quanto gastei hoje'); ok('Hoje' in x, 'hoje segue igual')
            for q, tem in (('E aí, Nick. Tudo bem?', 'Tud'), ('oi', 'Oi'), ('bom dia nick', '!'), ('como vai você?', 'Tud'), ('tô bem, obrigado', ''), ('valeu demais', ''), ('você é um robô?', 'Não sou uma pessoa'), ('qual seu nome?', 'Nick'), ('tchau', 'Até mais'), ('kkkk', ''), ('estou preocupado', 'Sinto muito'), ('não foi isso', 'Desculpe'), ('conta uma piada', ''), ('legal', '')):
                r = await pg.evaluate("q=>{const x=respostaMascote(q);return [!!papoDoNick(q),!!x.naoSei,x.texto]}", q); ok(r[0] and not r[1] and tem in r[2] and 'Pergunte sobre o seu mês' not in r[2], f'papo: {q} -> {r[2][:95]}')
            for q in ('oi', 'E aí, Nick?', 'Tudo bem?', 'bom dia', 'e aí nick, tudo bem?', 'como vai você?', 'valeu', 'ok', 'tchau'):
                for _ in range(3): x = await Q(q); ok('R$' not in x and 'sobram' not in x and 'faltam' not in x, f'cumprimento sem falar de saldo: {q} -> {x[:80]}')
            x = await Q('como ficar rico?'); ok('sobram' not in x, 'conselho também não fala do saldo')
            a, d = await Q('tudo bem?'), await Q('tudo bem?'); ok(a != d, 'não repete a mesma frase')
            for q in ('oi nick, quanto sobra este mês?', 'e aí, quanto gastei em alimentação?', 'fala nick, o que vence esta semana?', 'está tudo pago?', 'bom, quanto falta pagar', 'tudo que gastei em transporte'):
                ok(await pg.evaluate("q=>papoDoNick(q)", q) is None, 'pergunta de verdade não vira papo: ' + q)
            await pg.evaluate("abrirMascote()"); await pg.wait_for_timeout(300)
            for q in ('Quanto gastei em alimentação?', 'e em transporte?', 'Quanto sobra este mês?'):
                await pg.fill('#nicoPergunta', q); await pg.press('#nicoPergunta', 'Enter'); await pg.wait_for_timeout(900)
            n = await pg.evaluate("[document.querySelectorAll('.nk-eu').length,document.querySelectorAll('.nk-nick').length,document.querySelector('.nk-eu').textContent]"); ok(n == [3, 4, 'Quanto gastei em alimentação?'], f'as mensagens ficam na tela {n}')
            f = await pg.evaluate("(()=>{const f=document.getElementById('nicoFala'),i=document.getElementById('nicoPergunta').getBoundingClientRect();return [f.scrollTop+f.clientHeight>=f.scrollHeight-2,i.bottom<=innerHeight,document.documentElement.scrollWidth<=innerWidth]})()"); ok(all(f), f'a última aparece e o campo cabe {f}')
            if os.environ.get('FOTOS'): await pg.screenshot(path=f"{os.environ['FOTOS']}/nick-{nome}.png")
            await pg.evaluate("fecharMascote();abrirMascote()"); ok(await pg.locator('.nk-eu').count() == 3, 'fechar e abrir não apaga'); ok(await pg.locator('#nicoLimpar').count() == 0, 'sem botão de limpar')
            C = "[document.querySelectorAll('.nk-eu').length,!!document.getElementById('nicoPainel'),_nickAssunto]"
            FORA = "ms=>{const D=Date.now;let h=true;Object.defineProperty(document,'hidden',{configurable:true,get:()=>h});document.dispatchEvent(new Event('visibilitychange'));Date.now=()=>D()+ms;h=false;document.dispatchEvent(new Event('visibilitychange'));Date.now=D;delete document.hidden}"
            await pg.evaluate(FORA, 60000); ok((await pg.evaluate(C))[:2] == [3, True], 'saiu 1 minuto: a conversa continua'); await pg.evaluate(FORA, 4.9*60000); ok((await pg.evaluate(C))[0] == 3, 'saiu 4,9 minutos: continua')
            await pg.evaluate(FORA, 5.1*60000); await pg.evaluate("abrirMascote()"); ok(await pg.evaluate(C) == [0, True, None], 'saiu mais de 5 minutos: conversa nova'); ok(await pg.locator('.nk-nick').count() == 1, 'e só a saudação')
            await pg.fill('#nicoPergunta', 'oi'); await pg.press('#nicoPergunta', 'Enter'); await pg.wait_for_timeout(900); await pg.evaluate("fecharMascote();_nickUltima-=4*60000;abrirMascote()"); ok(await pg.locator('.nk-eu').count() == 1, '4 minutos com o painel fechado: continua')
            await pg.evaluate("fecharMascote();_nickUltima-=2*60000;abrirMascote()"); ok(await pg.locator('.nk-eu').count() == 0, 'mais de 5 minutos com o painel fechado: conversa nova')
            await pg.fill('#nicoPergunta', '<img src=x onerror=alert(1)>'); await pg.press('#nicoPergunta', 'Enter'); await pg.wait_for_timeout(900); ok(await pg.locator('#nicoFala img').count() == 0, 'texto da pessoa não vira código')
            await pg.set_viewport_size({'width': 320, 'height': 568}); ok(await pg.evaluate("document.getElementById('nicoPergunta').getBoundingClientRect().bottom<=innerHeight&&document.getElementById('nicoFala').clientHeight>120"), 'cabe em 320 x 568')
            # voz: enquanto grava, o Parar é o maior botão da tela
            await pg.evaluate("()=>{fecharMascote();window.SpeechRecognition=window.webkitSpeechRecognition=function(){window._r=this;this.start=()=>this.onstart();this.stop=()=>this.onend()};_launchTab='text';state.lastResult=null;navigate('launch')}"); await pg.set_viewport_size({'width': 390, 'height': 844}); await pg.wait_for_timeout(400)
            m = "(()=>{const b=document.getElementById('voiceBtn'),r=b.getBoundingClientRect(),c=getComputedStyle(b);return [Math.round(r.width),Math.round(r.height),c.backgroundColor,b.getAttribute('aria-label'),b.innerText.trim()]})()"
            await pg.click('#voiceBtn'); await pg.wait_for_timeout(300); v = await pg.evaluate(m); ok(v[0] > 300 and v[1] >= 50 and v[2] == 'rgb(217, 38, 72)' and v[3] == 'Parar de gravar' and 'parar' in v[4], f'gravando: Parar em destaque {v}')
            if os.environ.get('FOTOS'): await pg.screenshot(path=f"{os.environ['FOTOS']}/voz-{nome}.png")
            await pg.evaluate("render()"); v = await pg.evaluate(m); ok(v[3] == 'Parar de gravar', 'se a tela redesenha, continua em destaque'); await pg.click('#voiceBtn'); await pg.wait_for_timeout(200); v = await pg.evaluate(m); ok(v[0] < 200 and 'Falar' in v[4], f'parou: volta ao normal {v}')
            ok(not erros, f'sem erro {erros[:2]}'); await b.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv.terminate()
print('NICK OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
