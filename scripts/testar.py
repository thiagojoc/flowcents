#!/usr/bin/env python3
"""Bateria de testes do FlowCents. Roda antes de toda publicação e no GitHub
a cada envio. Se qualquer coisa falhar, sai com erro e lista o que quebrou.

Uso: python3 scripts/testar.py   (sobe um servidor local sozinho)
"""
# Marca: a logo e sempre o arquivo do icone. Desenho refeito a mao ja saiu errado no login, no Face ID e em 8 reels (24/12).
import os as _os, sys as _sys
_app = open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', 'app', 'index.html'), encoding='utf-8').read()
if '52 80,70 62' in _app or 'class="login-logo-icon" src="icon-512.png"' not in _app or 'login-logo-text">Flow<b>Cents</b>' not in _app:
    print('FALHOU: logo fora do padrao da marca'); _sys.exit(1)
import asyncio, json, subprocess, sys, time, os, socket
from playwright.async_api import async_playwright

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTA = 8799

# Frase falada → (valor, categoria). Cobre os erros que já aconteceram.
FRASES = [
    ("gastei 5 reais na vendinha", 5, "alimentacao"),
    ("gastei 12 no mercadinho", 12, "alimentacao"),
    ("paguei 30 na bodega", 30, "alimentacao"),
    ("comprei pão na padoca 7 reais", 7, "alimentacao"),
    ("comprei uma quentinha de 18", 18, "restaurante"),
    ("gastei 22 na drogaria", 22, "saude"),
    ("gastei 50 de gasolina no pix", 50, "transporte"),
    ("paguei 8 de van", 8, "transporte"),
    ("gastei 300 no material de construção", 300, "moradia"),
    ("paguei 150 de luz", 150, "moradia"),
    ("paguei 25 no barbeiro", 25, "beleza"),
    ("comprei ração 90 reais", 90, "pets"),
    ("recebi 2000 de salário", 2000, "salario"),
    ("gastei cinquenta reais no mercado", 50, "alimentacao"),
    ("gastei 4,50 no café", 4.5, "alimentacao"),
    ("gastei 3 mil e quinhentos no notebook em 10x", 3500, None),
    ("gastei 2 mil e trezentos no conserto do carro", 2300, "transporte"),
    ("gastei 1 mil e 200 na geladeira", 1200, "moradia"),
    ("comprei tênis em 5x no cartão", 0, "vestuario"),
    ("gastei 100 no cartão nubank no mercado", 100, "alimentacao"),
    ("gastei 25 com remédio na farmácia no débito", 25, "saude"),
    ("gastei 30 na barraca do zé", 30, "alimentacao"),   # local criado pela casa
]
# Auditoria de categorias (20/12/2026): cada linha é "categoria|frase".
# Gasto comum tem que cair na categoria certa, alimentação principalmente.
CATEGORIAS = [tuple(l.strip().split('|', 1)) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'categorias.txt'), encoding='utf-8') if '|' in l]
DESCRICOES = [
    ("gastei 200 no cartão em 3x na loja de roupa", "Loja de Roupa"),
    ("gastei 100 no cartão nubank no mercado", "Mercado"),
]


def porta_livre(p):
    with socket.socket() as s:
        return s.connect_ex(('127.0.0.1', p)) != 0


async def rodar():
    falhas = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 390, 'height': 844})
        erros = []
        pg.on('pageerror', lambda e: erros.append(str(e)))
        await pg.goto(f'http://127.0.0.1:{PORTA}/app/?demo=1&limpo=1')
        await pg.evaluate("localStorage.setItem('ff_festa', todayStr() + '|3|0|*')")  # o efeito de data especial tem teste próprio (testar-festa.py)
        await pg.wait_for_timeout(2500)

        # 1. Toda tela abre sem erro
        telas = await pg.evaluate("NAV.map(n=>n.id).concat(['clientes','agenda'])")
        for t in telas:
            antes = len(erros)
            await pg.evaluate(f"state.view={json.dumps(t)};render()")
            await pg.wait_for_timeout(300)
            if len(erros) > antes:
                falhas.append(f"tela {t}: {erros[-1]}")

        # 2. O que vai para a nuvem da casa vira JSON sem quebrar, mesmo com campos vazios
        r = await pg.evaluate("""(()=>{const bak=JSON.stringify(state.settings);
          try{CAMPOS_CASA.forEach(f=>{ if(f!=='paidFixed') delete state.settings[f]; });
              CAMPOS_CASA.forEach(f=>JSON.parse(JSON.stringify(valorLocalCasa(f)))); return 'ok';}
          catch(e){return String(e);} finally{state.settings=JSON.parse(bak);} })()""")
        if r != 'ok':
            falhas.append(f"salvar na nuvem: {r}")
        faltando = await pg.evaluate("CAMPOS_CASA.filter(f=>!(f in PADRAO_CASA))")
        if faltando:
            falhas.append(f"campos da casa sem valor padrão: {faltando}")

        # 3. Lançamento falado
        await pg.evaluate("state.settings.locaisProprios=[{id:'p_bz',label:'Barraca do Zé',icon:'📍',cat:'alimentacao'}]")
        res = await pg.evaluate("async fr=>{const o=[];for(const f of fr){try{const x=await callAI(f);o.push([x.value,x.category,x.description]);}catch(e){o.push(['ERRO',String(e),''])}}return o}",
                                [f[0] for f in FRASES] + [d[0] for d in DESCRICOES])
        for (frase, valor, cat), (v, c, _) in zip(FRASES, res):
            if v == 'ERRO':
                falhas.append(f"voz '{frase}': {c}"); continue
            if abs((v or 0) - valor) > 0.001:
                falhas.append(f"voz '{frase}': valor {v}, esperado {valor}")
            if cat and c != cat:
                falhas.append(f"voz '{frase}': categoria {c}, esperado {cat}")
        rc = await pg.evaluate("async fr=>{const o=[];for(const f of fr){try{const x=await callAI(f);o.push(x.category);}catch(e){o.push('ERRO '+e)}}return o}", [c[1] for c in CATEGORIAS])
        for (esp, frase), c in zip(CATEGORIAS, rc):
            if c != esp:
                falhas.append(f"categoria '{frase}': {c}, esperado {esp}")
        for (frase, desc), (_, _, d) in zip(DESCRICOES, res[len(FRASES):]):
            if d != desc:
                falhas.append(f"voz '{frase}': descrição '{d}', esperado '{desc}'")

        # 4. Lançamento rápido: escolher local, criar local novo, registrar
        await pg.evaluate("state.view='launch';_launchTab='quick';_qPlace='';_qPay='';render()")
        await pg.wait_for_timeout(300)
        topo = await pg.evaluate("[...document.querySelectorAll('#qLocaisTop .chip-local')].map(b=>b.dataset.v)")
        for fixo in ('lanchonete', 'hortifruti', 'shopping'):
            if fixo not in topo:
                falhas.append(f"lançamento rápido: {fixo} não aparece no topo")
        try:
            await pg.fill('#qAmount', '1890')
            await pg.click("text=Não achei, vou escrever")
            await pg.fill('#qLocalNome', 'teste da esquina')
            await pg.select_option('#qLocalGrupo', 'alimentacao')
            await pg.wait_for_timeout(300)
            val = await pg.eval_on_selector('#qAmount', 'e=>e.value')
            if val != '18,90':
                falhas.append(f"lançamento rápido: valor digitado se perdeu ({val})")
            await pg.select_option('#qSelPay', 'pix')
            pg.on('dialog', lambda d: asyncio.ensure_future(d.dismiss()))
            await pg.click("text=Registrar gasto")
            await pg.wait_for_timeout(1200)
            tx = await pg.evaluate("state.lastResult&&state.lastResult.tx&&[state.lastResult.tx.category,state.lastResult.tx.value]")
            if tx != ['alimentacao', 18.9]:
                falhas.append(f"lançamento rápido: gasto salvo errado {tx}")
        except Exception as e:
            falhas.append(f"lançamento rápido: {e}")

        # 5. Nick: perguntas de dinheiro do dia a dia têm resposta própria
        nick = await pg.evaluate("qs=>qs.map(q=>{const x=respostaMascote(q);return [q,!!x.naoSei,x.texto]})",
            ["como faço para guardar mais dinheiro?", "preciso ficar rico", "preciso ganhar mais dinheiro", "quero uma renda extra", "como sair das dívidas?", "quanto sobra esse mês?"])
        for q, naoSei, texto in nick:
            if naoSei or texto.startswith('Toque em Lançar'):
                falhas.append(f"Nick '{q}': resposta errada ({texto[:60]})")
        for _ in range(12):
            fim = await pg.evaluate("(()=>{const x=respostaMascote('qual o melhor time do brasil');return [!!x.naoSei,x.texto]})()")
            if not fim[0] or '10000' in fim[1] or '—' in fim[1]:
                falhas.append(f"Nick: resposta de 'não sei' errada ({fim[1][:60]})"); break
        conceitos = {"o que é reserva de emergência?": "imprevisto", "como funciona o rotativo do cartão?": "rotativo",
            "o que é juros compostos": "juro", "o que é CDI": "CDI", "vale a pena parcelar ou pagar à vista?": "desconto",
            "estou sem dinheiro": "essencial", "me conta uma piada": "", "como cadastro um cartão?": "Cartões",
            "como faço pra lançar?": "Lançar", "quanto sobra esse mês?": "sobram"}
        for q, deve in conceitos.items():
            x = await pg.evaluate("q=>{const x=respostaMascote(q);return [!!x.naoSei,x.texto]}", q)
            if x[0] or (deve and deve not in x[1]):
                falhas.append(f"Nick '{q}': resposta errada ({x[1][:60]})")

        # 5b. Nick: família (brinca sem confirmar ninguém)
        for q in ["você é o Nicolas?", "você é filho do dono do app?", "é o filho do Thiago?", "você é irmão do Thomas?", "quem te criou?", "você é filho da Ise?"]:
            x = await pg.evaluate("q=>{const x=respostaMascote(q);return [!!x.naoSei,x.texto]}", q)
            if x[0] or "Thiago" in x[1] or "Nicolas" in x[1]:
                falhas.append(f"Nick família '{q}': resposta errada ({x[1][:60]})")

        # 5c. Busca no histórico, aviso de repetido e cartão citado na frase
        r = await pg.evaluate("""()=>{
          const n = buscarNoHistorico('a').length;
          const t0 = state.transactions[0];
          const rep = t0 ? !!lancamentoRepetido({type:t0.type, value:t0.value, date:t0.date}) : true;
          const nao = !lancamentoRepetido({type:'expense', value:987654.32, date:todayStr()});
          // Mesmo valor no mesmo dia só é repetido se bater a categoria ou o lugar (31/12: telefonia x parque)
          const g = state.transactions, H = todayStr(), P = (d, c, x) => !!lancamentoRepetido({type:'expense', value:7654.32, date:H, description:d, category:c, ...x});
          state.transactions = [{id:'rp', type:'expense', value:7654.32, date:H, description:'Telefonia', category:'servicos'}];
          const cat = [P('Parque','lazer') === false, P('Internet','servicos') === true, P('Telefonia','lazer') === true, P('telefonia','outros') === true, P('Parque','outros') === false, P('Telefonia','servicos',{date:somarMes(H.slice(0,7),-2)+'-01'}) === false];
          state.transactions = [{id:'rp', type:'expense', value:7654.32, date:H, description:'Telefonia', category:'outros'}];
          cat.push(P('Parque','outros') === false, P('Telefonia','outros') === true);
          state.transactions = g;
          const val = t0 ? buscarNoHistorico(String(Math.floor(t0.value))).length > 0 : true;
          return [n, rep, nao, val, cat.every(Boolean), cat];
        }""")
        if not (r[1] and r[2] and r[3] and r[4]):
            falhas.append(f"busca/repetido com problema: {r}")

        # 6. Modo profissional: Início, Lançar e depois Clientes
        ordem = await pg.evaluate("state.settings.modoPro=true; const o=navItens().map(n=>n.id); state.settings.modoPro=false; o")
        if ordem[:3] != ['dashboard', 'launch', 'clients']:
            falhas.append(f"barra do modo profissional fora de ordem: {ordem}")

        # Compra no dia do fechamento: cada cartão diz se entra na fatura que fecha ou na próxima
        v = await pg.evaluate("""() => { const g = state.settings.cards; state.settings.cards = [{nome:'A',fechamento:20,vencimento:27},{nome:'B',fechamento:20,vencimento:27,viraNoDia:true},{nome:'C',fechamento:28,vencimento:5,viraNoDia:true},{nome:'D',fechamento:28,vencimento:5}];
            const mes = todayStr().slice(0,7), f = (n, d) => { const c = state.settings.cards.find(x => x.nome === n), dia = String(diaQueFechaNoMes(c, mes) + d).padStart(2,'0'); return mesDaFatura({type:'expense',paymentMethod:'crédito',cardName:n,date:mes+'-'+dia}); };
            const p = k => somarMes(mes, k), r = [f('A',-1)===p(0), f('A',0)===p(0), f('A',1)===p(1), f('B',-1)===p(0), f('B',0)===p(1), f('B',1)===p(1), f('D',0)===p(1), f('C',-1)===p(1), f('C',0)===p(2)];
            state.settings.cards = g; return r; }""")
        if not all(v):
            falhas.append(f"dia do fechamento na fatura errada: {v}")

        # 7. Dois aparelhos: cópia velha nunca ganha da nuvem. Foi o defeito de 23/12:
        #    um aparelho antigo abria o app e sobrescrevia as datas dos cartões.
        j = await pg.evaluate("""async () => {
            const boa = [{nome:'Inter',fechamento:31,vencimento:7,fechamentoConferido:'2026-12'},{nome:'Novo',fechamento:5,vencimento:12}];
            const velha = [{nome:'Inter',fechamento:30,vencimento:7,estimado:true},{nome:'Apagado',fechamento:1,vencimento:8}];
            const r = {};
            // aparelho sem base, lendo e gravando: a nuvem vale inteira
            r.lerSemBase = JSON.stringify(juntarSemBase(velha, boa)) === JSON.stringify(boa);
            r.gravarSemBase = JSON.stringify(juntarParaGravar(null, 'cards', velha, boa)) === JSON.stringify(boa);
            // casa nova (nuvem vazia): o que está no aparelho entra
            r.casaNova = JSON.stringify(juntarParaGravar(null, 'cards', velha, undefined)) === JSON.stringify(velha) && JSON.stringify(juntarSemBase(velha, [])) === JSON.stringify(velha);
            // aparelho com base: a mudança daqui e a mudança de lá convivem
            const base = {cards:[{nome:'Inter',fechamento:30,vencimento:7}]};
            const aqui = [{nome:'Inter',fechamento:30,vencimento:7,limite:500}], la = [{nome:'Inter',fechamento:31,vencimento:7},{nome:'Novo',fechamento:5,vencimento:12}];
            const m = juntarParaGravar(base, 'cards', aqui, la), i = m.find(c => c.nome === 'Inter');
            r.comBase = !!i && i.limite === 500 && i.fechamento === 31 && m.some(c => c.nome === 'Novo');
            // aparelho com base e sem mudança local: fica o que veio de lá
            r.semMudanca = JSON.stringify(juntarParaGravar(base, 'cards', base.cards, la)) === JSON.stringify(la);
            // resgate: reconhece a nuvem com cópia velha e devolve a versão boa
            const guarda = state.settings.cards; state.settings.cards = boa;
            r.sinal = nuvemComCopiaVelha({cards: velha}, {cards: boa}) === true && nuvemComCopiaVelha({cards: boa}, {cards: boa}) === false;
            const rest = preferirLocal(boa, velha); r.resgate = rest.find(c => c.nome === 'Inter').fechamento === 31 && !rest.find(c => c.nome === 'Inter').estimado;
            state.settings.cards = guarda;
            // trava contra apagão (defeito de 23/12 à noite: navegador com dados de outra casa zerou cartões e contas)
            const C = n => Array.from({length:n}, (_, i) => ({nome:'c'+i})), F = n => Array.from({length:n}, (_, i) => ({id:'f'+i}));
            // base de uma casa e dados de outra: a base nao vale e a nuvem manda (apagao de 23/12, 22:41)
            { const g = k => localStorage.getItem(k), antes = ['ff_base_casa','ff_base_casa_id','ff_base_carimbo','ff_settings'].map(k => [k, g(k)]), cs = state.settings._carimbo, cid = _casaId;
              _casaId = 'casa_teste'; localStorage.removeItem('ff_base_carimbo'); delete state.settings._carimbo;
              atualizarBaseCasa({cards:boa}); r.carimboIgual = !!baseCasa();
              state.settings._carimbo = undefined; r.carimboFalta = baseCasa() === null;
              state.settings._carimbo = 'outro'; r.carimboOutro = baseCasa() === null;
              r.carimboNuvem = JSON.stringify(juntarParaGravar(baseCasa(), 'cards', [], boa)) === JSON.stringify(boa);
              _casaId = cid; state.settings._carimbo = cs; antes.forEach(([k, v]) => v === null ? localStorage.removeItem(k) : localStorage.setItem(k, v)); }
            r.extratoRuim = lerCSV('Data;Descricao;Valor\\n99/99/2026;A;50\\n31/02/2026;B;5\\n10/12/2026;C;1e999\\n11/12/2026;D;-20,50').length === 1;
            // campo de data vazio precisa mostrar onde tocar (no iPhone ele aparece em branco)
            { const h = document.createElement('div'); h.innerHTML = '<input type="date" class="input"><input type="time" class="input" value="08:00">'; document.body.appendChild(h); await new Promise(x => setTimeout(x, 60));
              const v = [...h.querySelectorAll('.cdata')].map(x => getComputedStyle(x.querySelector('.dica')).display + x.querySelector('.dica').textContent); r.dataComDica = v.length === 2 && v[0] === 'blockEscolher data' && v[1].startsWith('none'); h.remove(); }
            r.travaZerou = !!gravacaoApagaDemais({cards:C(7), fixedExpenses:F(25)}, {cards:[], fixedExpenses:[{id:'x'}]});
            r.travaTres = !!gravacaoApagaDemais({cards:C(7)}, {cards:C(4)});
            r.travaPagos = !!gravacaoApagaDemais({paidFixed:{'2026-12':['a','b','c','d','e']}}, {paidFixed:{'2026-12':['z']}});
            r.usoNormal = gravacaoApagaDemais({cards:C(7), fixedExpenses:F(25), paidFixed:{'2026-12':['a','b','c','d','e']}}, {cards:C(6), fixedExpenses:F(24).concat([{id:'novo'}]), paidFixed:{'2026-12':['a','b','c','d']}}) === null;
            r.casaNovaLivre = gravacaoApagaDemais({}, {cards:C(2)}) === null && gravacaoApagaDemais({cards:C(1)}, {cards:[]}) === null;
            return r;
        }""")
        ruins = [k for k, v in j.items() if not v]
        if ruins:
            falhas.append(f"junção entre aparelhos com problema: {ruins}")

        for e in erros:
            msg = f"erro na página: {e}"
            if msg not in falhas:
                falhas.append(msg)
        await b.close()
    return falhas


def main():
    srv = None
    if porta_livre(PORTA):
        srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)
    try:
        falhas = asyncio.run(rodar())
    finally:
        if srv:
            srv.terminate()
    if falhas:
        print("FALHOU:")
        for f in falhas:
            print(" -", f)
        sys.exit(1)
    print("TUDO OK")


if __name__ == '__main__':
    main()
