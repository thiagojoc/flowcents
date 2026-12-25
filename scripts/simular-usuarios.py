#!/usr/bin/env python3
"""Simulador de usuários do FlowCents.

Nove pessoas com jeitos diferentes de usar o app, cada uma num navegador
limpo, no modo demonstração (memória própria, sem banco e sem planilha).
Cada passo confere:
  1. erro de JavaScript na página;
  2. texto quebrado na tela (NaN, undefined, [object, Infinity);
  3. a conta: o saldo, a fatura e as parcelas mudam exatamente o valor lançado.

Uso: python3 scripts/simular-usuarios.py   (sobe um servidor local sozinho)
Sai com erro se alguma pessoa encontrou problema.
"""
import asyncio, os, socket, subprocess, sys, time, json
from playwright.async_api import async_playwright

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTA = 8797
URL = f'http://127.0.0.1:{PORTA}/app/?demo=1&limpo=1'

# Ajudantes injetados na página. As caixas do app (pedirValor, escolher na
# folha, confirm) respondem sozinhas com o que a pessoa da vez "digitaria".
AJUDA = r"""
window.__resp = []; window.__simulador = true; window.open = () => { window.__abriu = (window.__abriu || 0) + 1; return null; };
window.__pv = window.pedirValor;
window.pedirValor = async (msg, ini, tipo) => { window.__ultimaPergunta = msg; const r = window.__resp.length ? window.__resp.shift() : null; return r; };
window.escolherNaFolha = async (t, s, ops) => { if(/já foi lançado/.test(t)) return window.__duplicado || null; const r = window.__resp.length ? window.__resp.shift() : (ops[0] && ops[0].v); return r; };
window.confirm = () => true; window.confirmar = async () => true; window.alert = m => { (window.__alertas = window.__alertas || []).push(String(m)); };
window.__soma = (mes) => { const l = getMonthTx(mes || state.month); const e = l.filter(t => t.type === 'expense').reduce((a, t) => a + (+t.value || 0), 0); const r = l.filter(t => t.type === 'income').reduce((a, t) => a + (+t.value || 0), 0); return { e: Math.round(e * 100) / 100, r: Math.round(r * 100) / 100 }; };
window.__zerar = () => { state.transactions = []; state.settings.fixedExpenses = []; state.settings.cards = []; state.settings.paidValores = {}; state.settings.paidFixed = {}; state.settings.objetivos = []; state.settings.budgets = {...DEFAULT_BUDGETS}; try{ localStorage.removeItem('ff_paid_fixed'); }catch(e){} saveTxLocally(); saveSettings(); render(); };
window.__textoRuim = () => { const t = (document.getElementById('content') || document.body).innerText; const m = t.match(/.{0,30}(NaN|undefined|\[object|Infinity)(?![a-z]).{0,30}/); return m ? m[0].replace(/\n/g, ' ') : ''; };
window.__setaSemTitulo = () => [...document.querySelectorAll('#content .card')].filter(c => c.querySelector(':scope > .btn-min, .btn-min') && !c.querySelector('.section-title')).map(c => c.textContent.trim().replace(/\s+/g, ' ').slice(0, 40));
window.__escondido = () => { const out = []; document.querySelectorAll('#content .card').forEach(c => { const t = c.querySelector('.section-title'); if(!t) return; const vis = [...c.children].filter(x => x !== t && !x.classList.contains('btn-min') && x.getBoundingClientRect().height > 0); if(!vis.length && !c.classList.contains('minimizado')) out.push(t.textContent.trim()); }); return out; };
window.__fecharTudo = () => { ['caixaValor','convConvite','painelNotif','nicoPainel','folhaEscolha','ffNicoBalao','folhaFrase'].forEach(i => document.getElementById(i)?.remove()); try{ fecharStories(); }catch(e){} try{ closeEditFixed(); }catch(e){} try{ fecharConta(); }catch(e){} try{ closeEdit(); }catch(e){} };
"""

def porta_livre(p):
    with socket.socket() as s:
        return s.connect_ex(('127.0.0.1', p)) != 0


class Pessoa:
    def __init__(self, nome, perfil):
        self.nome, self.perfil = nome, perfil
        self.achados, self.passos = [], 0

    async def abrir(self, b):
        self.ctx = await b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True)
        self.pg = await self.ctx.new_page()
        self.erros = []
        self.pg.on('pageerror', lambda e: self.erros.append('JS: ' + str(e).split('\n')[0]))
        def cons(m):
            if m.type == 'error' and 'AudioContext' not in m.text and 'favicon' not in m.text and 'net::' not in m.text and 'Failed to load resource' not in m.text:
                self.erros.append('console: ' + m.text[:160])
        self.pg.on('console', cons)
        self.pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
        self.pg.on('filechooser', lambda f: asyncio.ensure_future(self.pg.evaluate('window.__arquivo = (window.__arquivo || 0) + 1')))
        await self.pg.goto(URL)
        await self.pg.evaluate("localStorage.setItem('ff_festa', todayStr() + '|3|0|*')")  # o efeito de data especial tem teste próprio (testar-festa.py)
        await self.pg.wait_for_timeout(2600)
        await self.pg.evaluate(AJUDA)

    def falha(self, onde, oque):
        self.achados.append(f'{onde}: {oque}')

    async def js(self, code, arg=None):
        return await self.pg.evaluate(code, arg) if arg is not None else await self.pg.evaluate(code)

    async def conferir(self, onde):
        self.passos += 1
        await self.pg.wait_for_timeout(120)
        while self.erros:
            self.falha(onde, self.erros.pop(0))
        ruim = await self.js('__textoRuim()')
        if ruim:
            self.falha(onde, 'texto quebrado na tela: "' + ruim + '"')
        for t in await self.js('__setaSemTitulo()'):
            self.falha(onde, f'bloco sem título com seta de minimizar ("{t}"): depois de minimizado, os botões dele param de responder')
        for t in await self.js('__escondido()'):
            self.falha(onde, f'bloco "{t}" aparece só com o título, o conteúdo está escondido')

    async def responder(self, *r):
        await self.js('a => { window.__resp = a; }', list(r))

    # ── ações ──
    async def ir(self, tela):
        await self.js(f"navigate('{tela}')"); await self.conferir('abrir ' + tela)

    async def gasto(self, valor, local='supermercado', pag='pix', cartao=None, parc=1):
        await self.js("navigate('launch'); switchLaunchTab('quick')")
        await self.js("selectQTipo('expense')")
        await self.pg.fill('#qAmount', f'{int(round(valor * 100))}')
        await self.js(f"selectQPlace('{local}')")
        await self.js(f"escolherAtalho('qSelPay','{pag}')")
        if pag == 'crédito':
            if cartao: await self.pg.select_option('#qCard', cartao)
            await self.pg.select_option('#qInst', str(parc))
        await self.js('handleQuickSubmit()')
        await self.pg.wait_for_timeout(500)
        tx = await self.js('state.lastResult && state.lastResult.tx ? {id: state.lastResult.tx.id, value: state.lastResult.tx.value} : null')
        await self.conferir(f'gasto {valor} {pag}')
        await self.js('resetLaunch()')
        return tx

    async def receita(self, valor, fonte='salario'):
        await self.js("navigate('launch'); switchLaunchTab('quick')"); await self.js("selectQTipo('income')")
        await self.pg.fill('#qAmount', f'{int(round(valor * 100))}')
        await self.js(f"_qFonte='{fonte}'")
        await self.js('handleQuickSubmit()'); await self.pg.wait_for_timeout(500)
        tx = await self.js('state.lastResult && state.lastResult.tx ? {id: state.lastResult.tx.id, value: state.lastResult.tx.value} : null')
        await self.conferir(f'receita {valor}'); await self.js('resetLaunch()')
        return tx

    async def voz(self, frase):
        await self.js("navigate('launch')"); await self.js("switchLaunchTab('text')")
        await self.pg.fill('#cmdInput', frase)
        await self.js('handleTextSubmit()'); await self.pg.wait_for_timeout(700)
        r = await self.js('state.lastResult ? {ok: state.lastResult.ok, tx: state.lastResult.tx ? {id: state.lastResult.tx.id, value: state.lastResult.tx.value, category: state.lastResult.tx.category, paymentMethod: state.lastResult.tx.paymentMethod, cardName: state.lastResult.tx.cardName, installments: state.lastResult.tx.installments, description: state.lastResult.tx.description} : null, msg: state.lastResult.msg} : null')
        await self.conferir('voz "' + frase + '"'); await self.js('resetLaunch()')
        return r

    async def cartao(self, nome, fecha, vence):
        await self.js('a => { state.settings.cards = state.settings.cards || []; state.settings.cards.push({nome: a[0], fechamento: a[1], vencimento: a[2], fechamentoConferido: mesAtualReal()}); prepararFaturas(); saveSettings(); render(); }', [nome, fecha, vence])
        await self.conferir('cadastrar cartão ' + nome)

    async def conta(self, nome, valor, dia):
        await self.js("abrirFinancas('contas')")
        await self.js('a => { state.settings.fixedExpenses.push({id: novoFixedId(), name: a[0], category: "moradia", amount: a[1], dueDay: a[2], paymentMethod: "pix", active: true, desde: mesDeEntradaConta()}); saveSettings(); render(); }', [nome, valor, dia])
        await self.conferir('cadastrar conta ' + nome)
        return await self.js('n => state.settings.fixedExpenses.find(f => f.name === n).id', nome)

    async def pagar(self, fid):
        await self.js(f"toggleFixedPaid('{fid}')"); await self.pg.wait_for_timeout(500)
        await self.js('__fecharTudo()'); await self.conferir('pagar conta')

    async def varrer(self, rotulo=''):
        """Abre todas as telas, as seções de Finanças e o Mais."""
        for t in ['dashboard', 'launch', 'history', 'planning']:
            await self.ir(t)
        for s in await self.js('SECOES_FIN.map(x => x.k)'):
            await self.js(f"abrirFinancas('{s}')"); await self.conferir(f'{rotulo}Finanças > {s}')
        for i in range(await self.js('(state.settings.cards || []).length')):
            await self.js(f'abrirCartao({i})'); await self.conferir(f'{rotulo}tela do cartão {i}')
        for t in ['metas', 'aprender', 'compras', 'charts', 'retro', 'clients', 'agenda', 'settings']:
            try:
                await self.js(f"navigate('{t}')"); await self.conferir(f'{rotulo}{t}')
            except Exception as e:
                self.falha(t, str(e)[:120])
        await self.ir('dashboard')

    async def meses(self, n=14):
        for v in ['dashboard', 'history', 'planning']:
            await self.js(f"navigate('{v}')")
            inicio = await self.js('state.month')
            for d in [1] * n + [-1] * (2 * n) + [1] * n:
                await self.js(f'navMonth({d})')
            await self.conferir(f'{v}: andar {n} meses para frente e para trás')
            if await self.js('state.month') != inicio:
                self.falha(v, 'voltou para um mês diferente do de partida depois de andar ida e volta')
                await self.js('state.month = mesAtualReal()')

    async def cutucar(self, tela):
        """Toca em cada botão seguro da tela e confere se nada quebra."""
        await self.js(f"navigate('{tela}')")
        n = await self.js("document.querySelectorAll('#content button').length")
        perigo = ['excluir', 'apagar', 'remover', 'sair', '🗑', 'zerar', 'desfazer', 'limpar', 'exportar', 'baixar', 'compartilhar', 'whatsapp', 'instalar']
        for i in range(min(n, 60)):
            info = await self.js('i => { const b = document.querySelectorAll("#content button")[i]; if(!b) return null; const r = b.getBoundingClientRect(); return { t: (b.textContent || "").trim().slice(0, 30), a: (b.getAttribute("onclick") || "").slice(0, 60), vis: r.width > 0 && r.height > 0 }; }', i)
            if not info or not info['vis']:
                continue
            alvo = (info['t'] + ' ' + info['a']).lower()
            if any(p in alvo for p in perigo):
                continue
            foto = "() => { const h = document.body.innerHTML; let x = 0; for(let k = 0; k < h.length; k += 7) x = (x * 31 + h.charCodeAt(k)) | 0; return [h.length, x, state.view, JSON.stringify(state.settings).length, (state.transactions||[]).length, location.href, Object.keys(localStorage).map(k => k + (localStorage.getItem(k)||'').length).join(), (window.__alertas||[]).length, window.__ultimaPergunta || '', window.__arquivo || 0, window.__abriu || 0]; }"
            # Aba ou opção já escolhida: tocar de novo não muda nada, e está certo.
            selecionado = await self.js('i => { const b = document.querySelectorAll("#content button")[i]; const irm = [...b.parentElement.children].filter(x => x.tagName === "BUTTON"); if(irm.length < 2) return false; const bg = e => getComputedStyle(e).backgroundColor + getComputedStyle(e).borderColor + getComputedStyle(e).color; return irm.filter(x => bg(x) === bg(b)).length === 1; }', i)
            antes = await self.js(foto)
            await self.js('i => { const b = document.querySelectorAll("#content button")[i]; try{ b && b.click(); }catch(e){} }', i)
            await self.pg.wait_for_timeout(250)
            if not selecionado and await self.js(foto) == antes:
                self.falha(tela, f'botão "{info["t"] or info["a"]}" não faz nada ao tocar')
            await self.conferir(f'{tela}: tocar em "{info["t"] or info["a"]}"')
            await self.js('__fecharTudo()')
            await self.js(f"if(state.view !== '{tela}') navigate('{tela}')")


def perto(a, b):
    return abs((a or 0) - (b or 0)) < 0.005


async def maria(p):
    """Casal que já usa o app: olha tudo, anda pelos meses, cutuca botões."""
    await p.js("navigate('dashboard')")
    n = await p.js("document.querySelectorAll('.st-bola').length")
    if n < 3:
        p.falha('stories', f'só {n} bolinhas no topo do Início')
    for i in range(n):
        await p.js(f'abrirStories({i})')
        await p.pg.wait_for_timeout(200)
        txt = await p.js("(document.getElementById('ffStoryTela')||{}).innerText || ''")
        if len(txt.strip()) < 25:
            p.falha('stories', f'story {i} abriu vazio')
        await p.conferir(f'story {i}')
        await p.js('fecharStories()')
    vistos = await p.js("document.querySelectorAll('.st-bola').length && storiesVistos().length")
    if vistos != n:
        p.falha('stories', f'vistos {vistos} de {n}')
    # Escolher crédito no Lançar: os campos do cartão aparecem acima do botão fixo.
    await p.js("navigate('launch'); switchLaunchTab('quick')")
    await p.js("selectQPaySel('crédito')")
    await p.pg.wait_for_timeout(900)
    r = await p.js("() => { const c = document.getElementById('qCreditFields').getBoundingClientRect(); const b = document.querySelector('.btn-registrar').getBoundingClientRect(); return [Math.round(c.bottom), Math.round(b.top), Math.round(c.top)]; }")
    if r[0] > r[1] or r[2] < 0: p.falha('lançar no crédito', f'campos do cartão escondidos (fim {r[0]}, botão em {r[1]}, topo {r[2]})')
    await p.js("navigate('dashboard')")
    # desafio do casal: começa, marca, desmarca, troca
    await p.js("comecarDesafio('delivery')")
    await p.js('marcarDesafio()')
    tem = await p.js("document.getElementById('content').innerText.includes('Marcado hoje')")
    if not tem:
        p.falha('desafio', 'marcar o dia não aparece no cartão')
    await p.js('marcarDesafio()')
    await p.conferir('desafio do casal')
    await p.js('encerrarDesafio()')
    await p.varrer()
    await p.meses(14)
    for t in ['dashboard', 'planning', 'history', 'launch']:
        await p.cutucar(t)


async def joao(p):
    """Acabou de comprar: casa vazia, primeiro lançamento."""
    await p.js('__zerar()')
    await p.varrer('vazio · ')
    s0 = await p.js('__soma()')
    await p.receita(2500)
    await p.gasto(87.4, 'padaria', 'pix')
    s1 = await p.js('__soma()')
    if not perto(s1['r'] - s0['r'], 2500): p.falha('primeira receita', f'receita do mês mudou {s1["r"] - s0["r"]}, esperado 2500')
    if not perto(s1['e'] - s0['e'], 87.4): p.falha('primeiro gasto', f'despesa do mês mudou {s1["e"] - s0["e"]}, esperado 87,40')
    await p.varrer('com 2 lançamentos · ')


async def ana(p):
    """Vive no cartão: três cartões, à vista e parcelado, fechamentos diferentes."""
    await p.js('__zerar()')
    hoje = int(await p.js('todayStr().slice(8,10)'))
    await p.js("window.__duplicado = 'sim'")  # mesmo valor em cartões diferentes é outra compra
    await p.cartao('Nubank', 28, 5)                       # vence no mês seguinte ao fechamento
    await p.cartao('Itaú', max(1, hoje - 1), min(28, hoje + 7))   # já fechou este mês
    await p.cartao('Inter', min(28, hoje + 3), min(28, hoje + 10)) # ainda não fechou
    for nome in ['Nubank', 'Itaú', 'Inter']:
        for val, parc in [(150.0, 1), (1000.0, 3), (999.99, 12)]:
            tx = await p.gasto(val, 'shopping', 'crédito', nome, parc)
            if not tx: p.falha(f'{nome} {parc}x', 'lançamento não voltou'); continue
            r = await p.js('id => { const t = state.transactions.find(x => String(x.id) === String(id)); const c = cartaoDaCompra(t); const ms = []; let m = mesDaFatura(t); let soma = 0, n = 0; for(let k = 0; k < 30; k++){ const f = faturaDoCartao(c.nome, m).itens.filter(x => String(x.id) === String(id)); f.forEach(x => { soma += x.value; n++; }); m = somarMes(m, 1); } const ab = mesFaturaAberta(c); return { soma: Math.round(soma * 100) / 100, n, cartao: c.nome, primeiro: mesDaFatura(t), aberta: ab }; }', tx['id'])
            if r['cartao'] != nome: p.falha(f'{nome} {parc}x', f'compra foi para o cartão {r["cartao"]}')
            if not perto(r['soma'], val): p.falha(f'{nome} {parc}x', f'parcelas somam {r["soma"]}, esperado {val}')
            if r['n'] != parc: p.falha(f'{nome} {parc}x', f'{r["n"]} parcelas nas faturas, esperado {parc}')
            if r['primeiro'] != r['aberta']: p.falha(f'{nome} {parc}x', f'1ª parcela na fatura {r["primeiro"]}, mas a lista mostra a aberta {r["aberta"]}')
    # A conta "fatura" de cada cartão tem que bater com a soma das compras.
    r = await p.js('() => { const out = []; (state.settings.cards || []).forEach(c => { const f = (state.settings.fixedExpenses || []).find(x => x.fatura && x.cartao === c.nome); for(let k = 0; k < 4; k++){ const m = somarMes(mesAtualReal(), k); const a = f ? valorConta(f, m) : null, b = faturaDoCartao(c.nome, m).total; if(f && Math.abs(a - b) > 0.005) out.push(c.nome + " " + m + ": conta " + a + " x compras " + b); if(!f) out.push(c.nome + ": sem conta de fatura em Contas a pagar"); } }); return out; }')
    for x in r: p.falha('fatura x compras', x)
    # Limite: tudo o que ainda não foi pago sai do limite (à vista + todas as parcelas).
    r = await p.js("() => { const c = cartaoPorNome('Nubank'); c.limite = 10000; render(); return limiteDoCartao(c); }")
    if not r or not perto(r['usado'], 2149.99) or not perto(r['disponivel'], 7850.01):
        p.falha('limite do cartão', f'esperado usado 2149.99 e disponível 7850.01, veio {r}')
    await p.js("abrirCartao(state.settings.cards.findIndex(c => c.nome === 'Nubank'))")
    tela = await p.js("document.getElementById('content').innerText")
    if 'LIMITE DISPONÍVEL' not in tela: p.falha('limite do cartão', 'a tela do cartão não mostra o limite')
    await p.conferir('limite do cartão')
    await p.js('fecharCartao()')
    # Saldo do mês não pode contar a compra no crédito duas vezes.
    r = await p.js('() => { const m = state.month; const l = getMonthTx(m); const ids = l.filter(t => t._naFatura).map(t => t.id); const contasFatura = l.filter(t => t._conta && /fatura/i.test(t.description || "")); return { compras: ids.length, contasFatura: contasFatura.length }; }')
    await p.varrer('cartões · ')
    await p.meses(13)


async def carlos(p):
    """Organiza as contas fixas: paga, desfaz, paga com desconto, vira o mês."""
    await p.js('__zerar()')
    dia_hoje = int(await p.js('todayStr().slice(8,10)'))
    luz = await p.conta('Luz', 180.0, 10)
    alug = await p.conta('Aluguel', 1200.0, min(28, dia_hoje + 5))
    s0 = await p.js('__soma()')
    await p.pagar(luz)
    s1 = await p.js('__soma()')
    if not perto(s1['e'] - s0['e'], 180): p.falha('pagar Luz', f'despesa mudou {s1["e"] - s0["e"]}, esperado 180')
    await p.pagar(luz)  # desfaz
    s2 = await p.js('__soma()')
    if not perto(s2['e'], s0['e']): p.falha('desfazer Luz', f'despesa ficou {s2["e"]}, esperado {s0["e"]}')
    # Aluguel pago antes do vencimento, com desconto: pagou 1150.
    await p.js(f"toggleFixedPaid('{alug}')"); await p.pg.wait_for_timeout(500)
    tem_pergunta = await p.js("!!document.getElementById('convConvite')")
    if not tem_pergunta: p.falha('desconto', 'pagou 5 dias antes e o app não perguntou do desconto')
    else:
        await p.responder('1.150,00')
        await p.js('descontoResposta(true)'); await p.pg.wait_for_timeout(900)
    await p.js('__fecharTudo()'); await p.conferir('pagar aluguel com desconto')
    s3 = await p.js('__soma()')
    if tem_pergunta and not perto(s3['e'] - s0['e'], 1150): p.falha('desconto', f'despesa mudou {s3["e"] - s0["e"]}, esperado 1150')
    # Mês seguinte: as duas contas abertas de novo.
    await p.js("navigate('planning'); navMonth(1)")
    r = await p.js('() => { const pi = getPaidFixed(); return state.settings.fixedExpenses.filter(f => !f.fatura && contaNoMes(f) && fixedPago(f, pi)).map(f => f.name); }')
    if r: p.falha('virada do mês', 'contas já marcadas como pagas no mês seguinte: ' + ', '.join(r))
    await p.conferir('contas no mês seguinte')
    await p.js('state.month = mesAtualReal(); render()')
    # Mudar o valor da conta neste mês não mexe nos meses anteriores.
    ms = await p.js('[-2,-1,0,1].map(k => somarMes(mesAtualReal(), k))')
    antes = await p.js("ms => ms.map(m => valorConta(state.settings.fixedExpenses.find(f => f.name === 'Luz'), m))", ms)
    await p.js("abrirFinancas('contas'); editFixed(state.settings.fixedExpenses.findIndex(f => f.name === 'Luz'))")
    await p.pg.fill('#efAmount', '21000'); await p.js('saveEditFixed()'); await p.conferir('mudar valor da conta')
    depois = await p.js("ms => ms.map(m => valorConta(state.settings.fixedExpenses.find(f => f.name === 'Luz'), m))", ms)
    if depois[:2] != antes[:2]: p.falha('mudar valor', f'meses anteriores mudaram: {antes[:2]} virou {depois[:2]}')
    if not (perto(depois[2], 210) and perto(depois[3], 210)): p.falha('mudar valor', f'este mês e o próximo ficaram {depois[2:]}, esperado 210')
    await p.varrer('contas · ')


async def lucia(p):
    """Fala tudo por voz, do jeito que vem na cabeça."""
    await p.js('__zerar()')
    await p.cartao('Nubank', 28, 5)
    frases = [
        ('gastei 10,50 no uber', 10.5, None),
        ('paguei 1.234,56 no conserto da moto', 1234.56, None),
        ('gastei 45 no mercado no crédito', 45, 'crédito'),
        ('comprei uma televisão de 2400 em 12x no nubank', 2400, 'crédito'),
        ('recebi 350 de um freela', 350, None),
        ('gastei 0 no mercado', None, None),
        ('mercado', None, None),
        ('gastei 15 reais e 90 centavos na padaria', 15.9, None),
        ('gastei 25 no ifood 🍔', 25, None),
        ('gastei 60 no posto no débito', 60, 'débito'),
        ('gastei 100 no cartão do itaú', 100, 'crédito'),
    ]
    for frase, val, pag in frases:
        if 'itaú' in frase:
            await p.responder('__novo', '3', '10')  # cadastrar o Itaú: fecha 3, vence 10
        r = await p.voz(frase)
        if val is None:
            if r and r.get('ok') and r.get('tx') and not (r['tx']['value'] > 0):
                p.falha('voz "' + frase + '"', f'aceitou lançamento com valor {r["tx"]["value"]}')
            continue
        if not r or not r.get('ok') or not r.get('tx'):
            p.falha('voz "' + frase + '"', 'não lançou: ' + str((r or {}).get('msg')))
            continue
        if not perto(r['tx']['value'], val): p.falha('voz "' + frase + '"', f'entendeu {r["tx"]["value"]}, esperado {val}')
        if pag and r['tx']['paymentMethod'] != pag: p.falha('voz "' + frase + '"', f'pagamento {r["tx"]["paymentMethod"]}, esperado {pag}')
        d = (r['tx'].get('description') or '')
        if any(x in d.lower() for x in [' no ', ' na ', 'gastei', 'paguei', 'reais']) or d.endswith('.'):
            p.falha('voz "' + frase + '"', f'título ficou "{d}"')
    tem_itau = await p.js("!!cartaoPorNome('Itaú')")
    if not tem_itau: p.falha('voz banco novo', 'falou Itaú, aceitou cadastrar e o cartão não ficou salvo')
    await p.varrer('voz · ')


async def pedro(p):
    """Caminho infeliz: campo vazio, zero, letras, valor gigante, toque duplo, editar e excluir."""
    await p.js('__zerar()')
    await p.js("navigate('launch'); switchLaunchTab('quick')")
    n0 = await p.js('state.transactions.length')
    for v in ['', '0', 'abc', '99999999999']:
        await p.js("selectQTipo('expense')")
        await p.pg.fill('#qAmount', v)
        await p.js("selectQPlace('padaria'); escolherAtalho('qSelPay','pix')")
        await p.js('handleQuickSubmit()'); await p.pg.wait_for_timeout(400)
        await p.conferir(f'registrar com valor "{v}"'); await p.js('resetLaunch()')
    n1 = await p.js('state.transactions.length')
    if n1 != n0: p.falha('valores inválidos', f'{n1 - n0} lançamento(s) entraram com valor vazio, zero, letras ou gigante')
    # Sem local e sem pagamento
    await p.pg.fill('#qAmount', '1000')
    await p.js("_qPlace=''; _qPay=''; handleQuickSubmit()"); await p.pg.wait_for_timeout(300)
    if await p.js('state.transactions.length') != n1: p.falha('sem local', 'lançou sem local e sem pagamento')
    await p.js('resetLaunch()')
    # Toque duplo no Registrar
    await p.js("navigate('launch'); switchLaunchTab('quick'); selectQTipo('expense')")
    await p.pg.fill('#qAmount', '3300')
    await p.js("selectQPlace('farmacia'); escolherAtalho('qSelPay','pix')")
    await p.js('handleQuickSubmit(); setTimeout(handleQuickSubmit, 60);'); await p.pg.wait_for_timeout(900)
    n2 = await p.js('state.transactions.filter(t => t.value === 33).length')
    if n2 > 1: p.falha('toque duplo', f'dois toques rápidos em Registrar criaram {n2} lançamentos iguais')
    await p.js('resetLaunch()')
    # Mesmo valor de novo, de propósito: o app pergunta e a pessoa diz que é outro.
    await p.js("window.__duplicado = 'sim'")
    await p.gasto(33, 'farmacia', 'pix')
    if await p.js('state.transactions.filter(t => t.value === 33).length') != 2: p.falha('repetido', 'disse que era outro gasto de R$ 33 e não lançou')
    await p.js("window.__duplicado = null; state.transactions = state.transactions.filter((t, i, a) => !(t.value === 33 && a.findIndex(x => x.value === 33) !== i)); saveTxLocally()")
    # Editar: R$ 33 pix -> R$ 50 crédito 2x -> R$ 20 pix
    await p.cartao('Nubank', 28, 5)
    tid = await p.js('state.transactions.find(t => t.value === 33).id')
    s0 = await p.js('__soma()')
    await p.js("navigate('history')")
    await p.js(f"openEdit('{tid}')")
    await p.pg.fill('#editValue', '2000')
    await p.js("document.getElementById('editPayment').value='pix'; editCamposCartao(); saveEdit()")
    await p.pg.wait_for_timeout(300); await p.conferir('editar valor')
    s1 = await p.js('__soma()')
    if not perto(s1['e'] - s0['e'], 20 - 33): p.falha('editar valor', f'despesa mudou {s1["e"] - s0["e"]}, esperado -13')
    await p.js("navigate('history')")
    await p.js(f"openEdit('{tid}')")
    await p.js("document.getElementById('editPayment').value='crédito'; editCamposCartao(); document.getElementById('editInstallments').value='2'; saveEdit()")
    await p.pg.wait_for_timeout(300); await p.conferir('editar para crédito 2x')
    r = await p.js('id => { const t = state.transactions.find(x => String(x.id) === String(id)); let s = 0; for(let k = 0; k < 4; k++){ const m = somarMes(mesAtualReal(), k); s += comprasDoMes(m).filter(x => String(x.id) === String(id)).reduce((a, x) => a + x.value, 0); } return { s: Math.round(s * 100) / 100, cartao: t.cardName }; }', tid)
    if not perto(r['s'], 20): p.falha('editar para crédito', f'parcelas somam {r["s"]}, esperado 20')
    # Excluir
    await p.js(f"handleDelete('{tid}')"); await p.pg.wait_for_timeout(300); await p.conferir('excluir')
    if await p.js(f"state.transactions.some(t => String(t.id) === '{tid}')"): p.falha('excluir', 'o lançamento continuou lá')
    # Histórico: busca, filtros e exportar com nada
    await p.js("navigate('history')")
    for f in ["_histPag='crédito'", "_histCatF='saude'", "_histQuem='esposa'", 'limparFiltrosHist()']:
        await p.js(f + '; render()'); await p.conferir('histórico filtro ' + f)
    await p.js("try{ exportarHistorico(); }catch(e){ throw e }"); await p.conferir('exportar histórico')
    # Troca rápida de telas
    for _ in range(3):
        for t in ['dashboard', 'launch', 'history', 'planning', 'mais']:
            await p.js(f"try{{ navigate('{t}') }}catch(e){{}}")
    await p.conferir('trocar de tela rápido')


async def bia(p):
    """Profissional autônoma: clientes, recebeu, desfez."""
    await p.js('if(!state.settings.modoPro) alternarModoPro()')
    await p.js('__fecharTudo()'); await p.conferir('ligar modo profissional')
    await p.js("navigate('clients')"); await p.conferir('clientes')
    cs = await p.js('clientes().filter(c => c.ativo !== false).map(c => ({id: c.id, valor: c.valor}))')
    if not cs: p.falha('clientes', 'modo profissional sem nenhum cliente na demonstração'); return
    alvo = None
    for c in cs:
        if not await p.js(f"!!pagoCliente(clientes().find(x => x.id === '{c['id']}'), state.month)"):
            alvo = c; break
    if alvo:
        s0 = await p.js('__soma()')
        await p.responder(None); await p.js(f"clientePagou('{alvo['id']}')"); await p.pg.wait_for_timeout(700)
        await p.js('__fecharTudo()'); await p.conferir('cliente pagou')
        s1 = await p.js('__soma()')
        if not perto(s1['r'] - s0['r'], float(alvo['valor'] or 0)): p.falha('cliente pagou', f'receita mudou {s1["r"] - s0["r"]}, esperado {alvo["valor"]}')
        await p.js(f"clientePagou('{alvo['id']}')"); await p.pg.wait_for_timeout(700)
        await p.js('__fecharTudo()'); await p.conferir('desfazer pagamento do cliente')
        s2 = await p.js('__soma()')
        if not perto(s2['r'], s0['r']): p.falha('desfazer cliente', f'receita ficou {s2["r"]}, esperado {s0["r"]}')
    await p.cutucar('clients')
    await p.varrer('profissional · ')


async def rafa(p):
    """Orçamento, metas e investimentos."""
    await p.js("abrirFinancas('orcamento')"); await p.conferir('orçamento')
    await p.js("state.settings.budgets = {...(state.settings.budgets||{}), alimentacao: 1, lazer: 999999}; saveSettings(); render()")
    await p.conferir('orçamento com limite de R$ 1 e de R$ 999.999')
    await p.js("navigate('dashboard')"); await p.conferir('início com orçamento estourado')
    await p.cutucar('planning')
    await p.js("abrirFinancas('investimentos')"); await p.cutucar('planning')
    await p.js("abrirFinancas('rende')"); await p.cutucar('planning')
    await p.js("abrirFinancas('guardar')"); await p.cutucar('planning')
    await p.js("navigate('metas')"); await p.cutucar('metas')
    await p.meses(3)


async def gui(p):
    """Usa as funções novas: recorrentes, calendário, me devem, encerrar conta e cartão, retrospectiva."""
    await p.js("window.__duplicado = 'sim'")
    await p.js("""[1,2,3].forEach(k => { const m = somarMes(mesAtualReal(), -k); state.transactions.push({id: 'gym' + k, type: 'expense', value: 89.9, description: 'Academia', category: 'saude', paymentMethod: 'pix', installments: 1, date: m + '-05', time: '', timestamp: Date.now(), person: 'eu'}); }); saveTxLocally();""")
    await p.js("abrirFinancas('contas')"); await p.conferir('contas com gasto que se repete')
    if not await p.js("gastosRecorrentes().some(x => x.k === 'academia')"): p.falha('recorrentes', 'Academia 3 meses seguidos com o mesmo valor não foi detectada')
    s0 = await p.js('__soma()')
    await p.js("virarConta('academia')"); await p.conferir('virar conta')
    s1 = await p.js('__soma()')
    if not perto(s1['e'], s0['e']): p.falha('virar conta', f'a despesa do mês mudou de {s0["e"]} para {s1["e"]} só por virar conta')
    await p.js("_calDia = 5; render()"); await p.conferir('calendário com dia aberto')
    # Me devem e devo
    await p.js("abrirFinancas('devendo')"); await p.conferir('me devem e devo')
    await p.pg.fill('#divQuem', 'Zé'); await p.pg.fill('#divValor', '15000')
    s0 = await p.js('__soma()')
    await p.responder('sim'); await p.js('addDivida()'); await p.pg.wait_for_timeout(500); await p.conferir('anotar empréstimo')
    s1 = await p.js('__soma()')
    if not perto(s1['e'] - s0['e'], 150): p.falha('empréstimo', f'saída do mês mudou {s1["e"] - s0["e"]}, esperado 150')
    did = await p.js('dividas()[0].id')
    await p.responder('100,00'); await p.js(f"pagamentoDivida('{did}')"); await p.pg.wait_for_timeout(500); await p.conferir('receber parte')
    if not perto(await p.js(f"restaDivida(dividas().find(d => d.id === '{did}'))"), 50): p.falha('empréstimo', 'depois de receber 100 de 150 não ficou faltando 50')
    # Encerrar conta paga e cartão com compras: o passado não muda.
    ms = await p.js('[-3,-2,-1,0,1,2].map(k => somarMes(mesAtualReal(), k))')
    foto = "ms => ms.map(m => Math.round(saidaDoMes(getMonthTx(m), m) * 100) / 100)"
    antes = await p.js(foto, ms)
    i = await p.js("state.settings.fixedExpenses.findIndex(f => !f.fatura && f.id && mesesPagosDaConta(f.id).length)")
    if i >= 0:
        await p.responder('encerrar'); await p.js("abrirFinancas('contas')"); await p.js(f'removeFixed({i})'); await p.pg.wait_for_timeout(400); await p.conferir('encerrar conta paga')
        depois = await p.js(foto, ms)
        if antes[:4] != depois[:4]: p.falha('encerrar conta', f'o passado mudou: {antes[:4]} virou {depois[:4]}')
    antes = await p.js(foto, ms)
    await p.responder('encerrar'); await p.js("abrirFinancas('cartoes')"); await p.js('removerCartao(0)'); await p.pg.wait_for_timeout(400); await p.conferir('encerrar cartão')
    depois = await p.js(foto, ms)
    if antes != depois: p.falha('encerrar cartão', f'saídas mudaram: {antes} virou {depois}')
    await p.js("navigate('retro')"); await p.conferir('retrospectiva')
    await p.varrer('funções novas · ')


PESSOAS = [
    ('Maria', 'casal que já usa, olha tudo e cutuca botões', maria),
    ('João', 'acabou de comprar, casa vazia', joao),
    ('Ana', 'vive no cartão, 3 cartões e parcelado', ana),
    ('Carlos', 'contas fixas, desconto e virada do mês', carlos),
    ('Lúcia', 'lança tudo por voz', lucia),
    ('Pedro', 'caminho infeliz: erros de digitação, toque duplo, editar, excluir', pedro),
    ('Bia', 'profissional autônoma com clientes', bia),
    ('Rafa', 'orçamento, metas e investimentos', rafa),
    ('Gui', 'funções novas: recorrentes, calendário, empréstimos, encerrar conta e cartão, retrospectiva', gui),
]


async def main():
    so = sys.argv[1:]
    srv = None
    if porta_livre(PORTA):
        srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA), '--bind', '127.0.0.1'], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)
    total = 0
    try:
        async with async_playwright() as pw:
            b = await pw.chromium.launch()
            for nome, perfil, fn in PESSOAS:
                if so and nome.lower() not in [x.lower() for x in so]:
                    continue
                p = Pessoa(nome, perfil)
                await p.abrir(b)
                try:
                    await fn(p)
                except Exception as e:
                    p.falha('roteiro', 'parou no meio: ' + str(e).split('\n')[0][:200])
                await p.ctx.close()
                vistos = []
                for a in p.achados:
                    if a not in vistos: vistos.append(a)
                total += len(vistos)
                print(f'\n{nome} ({perfil}): {p.passos} passos, ' + (f'{len(vistos)} problema(s)' if vistos else 'nada quebrou'))
                for a in vistos[:25]:
                    print('  · ' + a)
                if len(vistos) > 25: print(f'  · e mais {len(vistos) - 25}')
            await b.close()
    finally:
        if srv: srv.terminate()
    print('\nTOTAL:', total, 'problema(s)')
    sys.exit(1 if total else 0)

asyncio.run(main())
