"""O saldo que passa de um mês para o outro, e o saldo de cada um do casal.
A conta é refeita aqui em Python, mês a mês, e comparada com a do app."""
import asyncio, os, random, subprocess, sys, time
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PORTA = 8897; falhas = []; FOTOS = os.environ.get('FOTOS')
def ok(c, t):
    print(('  ok   ' if c else '  FALHA ') + t)
    if not c: falhas.append(t)
RELOGIO = "{const D=Date,z=D.now(),a=new D('2027-04-10T10:00:00-03:00').getTime();window.Date=class extends D{constructor(...x){x.length?super(...x):super(a+D.now()-z)}static now(){return a+D.now()-z}}}"
MONTA = """({dois,eu,tx,fixas,pagas,por})=>{state.month=mesAtualReal();const s=state.settings;s.cards=[];s.assinaturas=[];s.fixedExpenses=fixas;s.paidFor={};s.paidPor=por;s.paidEm={};s.paidValores={};s.paidAntes={};s.person=eu;_casaDoc=dois?{plano:'casal',membros:['a','b']}:{plano:'casal',membros:['a']};
 ['2026-11','2026-12','2027-01','2027-02','2027-03','2027-04'].forEach(m=>{localStorage.setItem('ff_paidfixed_'+m,JSON.stringify(pagas[m]||[]));if(_paidFixedCloud)_paidFixedCloud[m]=pagas[m]||[]});
 state.transactions=tx.map((t,i)=>({id:'t'+i,category:'lazer',paymentMethod:'pix',installments:1,timestamp:i*9999,description:'x',...t}));localStorage.removeItem('ff_saldo_dito');localStorage.removeItem('ff_saldo_falta');window.__simulador=true;navigate('dashboard')}"""
MESES = ['2026-11', '2026-12', '2027-01', '2027-02', '2027-03', '2027-04']
def espera(c, ate):
    """Saldo por pessoa no fim de `ate`, pela regra: conta a partir de dez/2026; quem informou recomeça naquele mês."""
    r = {'eu': 0, 'esposa': 0, 'casa': 0}
    for m in [x for x in MESES if x <= ate]:
        if m < '2026-12': continue
        inf = {t['person'] for t in c['tx'] if t['date'].startswith(m) and t.get('description', '').endswith('aldo inicial')}
        for p in r:
            if (p in inf) if (c['dois'] and p != 'casa') else (len(inf) == 2 if c['dois'] else bool(inf)): r[p] = 0
        for t in c['tx']:
            if t['date'].startswith(m): r[t['person']] += t['value'] * (1 if t['type'] == 'income' else -1)
        for f in c['fixas']:
            if f['id'] in c['pagas'].get(m, []): r[c['por'].get(m, {}).get(f['id'], 'casa')] -= f['amount']
    return {k: round(v, 2) for k, v in r.items()}
def caso(rn, dois):
    tx = []
    for m in MESES:
        for _ in range(rn.randint(1, 6)):
            tx.append({'type': rn.choice(['income', 'expense']), 'value': round(rn.uniform(5, 3000), 2), 'person': rn.choice(['eu', 'esposa']) if dois else 'eu', 'date': f'{m}-{rn.randint(1, 9):02d}'})
    if rn.random() < .6: tx.append({'type': 'income', 'value': 777.7, 'person': 'eu', 'date': rn.choice(MESES[1:]) + '-03', 'description': 'Saldo inicial'})
    if dois and rn.random() < .6: tx.append({'type': 'expense', 'value': 55.5, 'person': 'esposa', 'date': rn.choice(MESES[1:]) + '-04', 'description': 'Ajuste do saldo inicial'})
    fx = [{'id': 'a', 'name': 'Aluguel', 'category': 'moradia', 'amount': 900, 'dueDay': 5, 'paymentMethod': 'pix', 'active': True}, {'id': 'b', 'name': 'Luz', 'category': 'moradia', 'amount': 123.45, 'dueDay': 20, 'paymentMethod': 'pix', 'active': True}]
    pagas = {m: [f['id'] for f in fx if rn.random() < .7] for m in MESES}
    por = {m: {i: rn.choice(['eu', 'esposa']) if dois else 'eu' for i in pagas[m] if rn.random() < .8} for m in MESES}
    return {'dois': dois, 'eu': 'patrão', 'tx': tx, 'fixas': fx, 'pagas': pagas, 'por': por}
async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            print(nome); b = await B.launch(); cx = await b.new_context(viewport={'width': 390, 'height': 844}, timezone_id='America/Maceio'); pg = await cx.new_page(); erros = []; pg.on('pageerror', lambda e: erros.append(str(e))); await pg.add_init_script(RELOGIO)
            await pg.goto(f'http://127.0.0.1:{PORTA}/app/?demo=1&limpo=1'); await pg.evaluate("localStorage.setItem('ff_festa',todayStr()+'|3|0|*')"); await pg.wait_for_timeout(2800)
            d = await pg.evaluate("[document.querySelector('[data-abertura]')?.innerText||'',document.querySelectorAll('[data-cada]').length,aberturaDoMes(mesAtualReal())]"); ok('Veio de março' in d[0] and '1.050,00' in d[0] and d[1] == 2 and d[2]['eu'] == 640 and d[2]['esposa'] == 410 and d[2]['casa'] == 0 and 'sem marcar' not in await pg.inner_text('.card-hero'), f'demonstração mostra o que veio do mês passado e o saldo de cada um {d}')
            if FOTOS: await pg.screenshot(path=f'{FOTOS}/demo-{nome}.png')
            rn = random.Random(27); ruins = []
            for i in range(60):
                c = caso(rn, i % 2 == 0); await pg.evaluate(MONTA, c)
                for m in MESES[1:]:
                    e = espera(c, m); r = await pg.evaluate("m=>[saldoPorPessoa(m),saldoDoMes(m)]", m)
                    if any(abs(r[0][k] - e[k]) > .011 for k in e) or abs(r[1] - sum(e.values())) > .011: ruins.append((i, m, r, e))
                t = await pg.evaluate("[+document.querySelector('[data-sobra=saldo]').dataset.v,saldoDoMes(mesAtualReal())]")
                if abs(t[0] - t[1]) > .001: ruins.append((i, 'tela', t))
            ok(not ruins, f'60 casas sorteadas, 5 meses cada: saldo igual ao refeito por fora {ruins[:2]}')
            base = {'dois': False, 'eu': 'patrão', 'fixas': [], 'pagas': {}, 'por': {}, 'tx': [{'type': 'income', 'value': 5000, 'person': 'eu', 'date': '2026-11-05'}, {'type': 'income', 'value': 1000, 'person': 'eu', 'date': '2027-03-02'}, {'type': 'expense', 'value': 200, 'person': 'eu', 'date': '2027-03-05'}]}
            await pg.evaluate(MONTA, base); ok(await pg.evaluate("saldoDoMes('2027-04')") == 800 and await pg.evaluate("aberturaDoMes('2027-01').eu") == 0, 'sobrou 800 em março, abril abre com 800; novembro não entra'); ok(await pg.evaluate("aberturaDoMes('2027-05').eu") == 0, 'mês que não começou não recebe sobra')
            await pg.evaluate(MONTA, {**base, 'tx': [{'type': 'income', 'value': 5000, 'person': 'eu', 'date': '2026-12-05'}, {'type': 'expense', 'value': 3200, 'person': 'eu', 'date': '2026-12-20'}]}); r = await pg.evaluate("[saldoDoMes('2026-12'),aberturaDoMes('2027-01').eu,saldoDoMes('2027-01'),(()=>{state.month='2027-01';render();return document.querySelector('.card-hero').innerText})()]")
            ok(r[:3] == [1800, 1800, 1800] and 'Veio de dezembro' in r[3] and '1.800,00' in r[3], f'sobrou 1.800 em dezembro: janeiro abre com 1.800 {r[:3]}'); await pg.evaluate(MONTA, base)
            h = await pg.inner_text('#content'); ok('Veio de março' in h and '800,00' in h and 'Saldo de cada um' not in h, 'a tela diz de onde veio; quem mora só não vê saldo de cada um'); r = await pg.evaluate("[contaDaCompra(100,'',1).sobra,respostaMascote('quanto sobra este mês?').texto,calcIncome(getMonthTx())]"); ok(r[0] == 800 and '800,00' in r[1] and r[2] == 0, f'Posso comprar e Nick contam com a sobra, e ela não vira receita {r}')
            ok('Quanto você tem na conta hoje?' in h, 'casa com movimento e sem saldo informado: é perguntada uma vez'); await pg.evaluate("state.month='2027-03';render()"); ok('Veio de' not in await pg.inner_text('.card-hero'), 'mês sem nada antes não mostra a linha'); await pg.evaluate("state.month=mesAtualReal();render()")
            await pg.evaluate("guardarSaldoInicial(500)"); await pg.wait_for_timeout(400); ok(await pg.evaluate("saldoDoMes(mesAtualReal())") == 500, 'informou 500: vale 500, e não 800 mais 500'); await pg.evaluate("guardarSaldoInicial(0)"); await pg.wait_for_timeout(300); ok(await pg.evaluate("saldoDoMes(mesAtualReal())") == 0 and not await pg.evaluate("faltaMeuSaldo()"), 'informar zero também vale')
            # casal: repasse e conta esquecida
            c = {**base, 'dois': True, 'fixas': [{'id': 'a', 'name': 'Aluguel', 'category': 'moradia', 'amount': 900, 'dueDay': 5, 'paymentMethod': 'pix', 'active': True}], 'tx': base['tx'] + [{'type': 'income', 'value': 300, 'person': 'esposa', 'date': '2027-04-02'}]}
            await pg.evaluate(MONTA, c); h = await pg.inner_text('.card-hero'); ok('1 conta de março sem marcar como paga' in h and '900,00' in h, 'avisa da conta do mês passado que ficou aberta'); ok('saldo não informado' in h, 'diz quem ainda não informou')
            await pg.click('[data-cada=eu]'); await pg.wait_for_timeout(300); await pg.get_by_text('Passei Dinheiro para a Patroa').click(); await pg.wait_for_selector('#caixaValor input'); await pg.fill('#caixaValor input', '200,00'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(900)
            r = await pg.evaluate("[saldoPorPessoa(mesAtualReal()),saldoDoMes(mesAtualReal()),calcIncome(getMonthTx()),saidaDoMes(getMonthTx(),mesAtualReal())]"); ok(r[0]['eu'] == 600 and r[0]['esposa'] == 500 and r[1] == 1100 and r[2] == 300 and r[3] == 0, f'repasse de 200: muda cada um, não a casa, nem receita, nem despesa {r}')
            if FOTOS: await pg.evaluate("window.scrollTo(0,0)"); await pg.screenshot(path=f'{FOTOS}/casal-{nome}.png')
            x = await pg.evaluate("respostaMascote('quanto cada um tem de saldo').texto"); ok('600,00' in x and '500,00' in x and '1.100,00' in x, 'Nick: ' + x)
            await pg.evaluate("navigate('history')"); await pg.wait_for_timeout(300); h = (await pg.inner_text('#content')).lower(); ok('repasse para a patroa' in h and 'repasse do patrão' in h, 'os dois lados no Histórico')
            await pg.evaluate("window.confirmar=async()=>true;handleDelete(state.transactions.find(ehRepasse).id)"); await pg.wait_for_timeout(500)
            if await pg.locator('text=Sim').count(): await pg.locator('text=Sim').first.click(); await pg.wait_for_timeout(400)
            r = await pg.evaluate("[state.transactions.filter(ehRepasse).length,saldoPorPessoa(mesAtualReal()).eu]"); ok(r == [0, 800], f'apagar um lado apaga o outro {r}')
            await pg.evaluate("guardarSaldoInicial(50)"); await pg.wait_for_timeout(300); r = await pg.evaluate("saldoPorPessoa(mesAtualReal())"); ok(r['eu'] == 50 and r['esposa'] == 300, f'acertar o meu não mexe no dela {r}')
            for w in (320, 360):
                await pg.set_viewport_size({'width': w, 'height': 700}); await pg.evaluate("navigate('dashboard')"); await pg.wait_for_timeout(200); ok(await pg.evaluate("document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('[data-abertura],[data-cada],[data-cada] *')].every(e=>e.scrollWidth<=e.clientWidth+1||getComputedStyle(e).display==='inline')"), f'cabe em {w}px')
            ok(not erros, f'sem erro {erros[:2]}'); await b.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv.terminate()
print('SALDO OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
