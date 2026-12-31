#!/usr/bin/env python3
"""App aberto em duas abas: a aba velha não pode desfazer o que foi salvo em outro
aparelho. E mudança feita sem internet continua subindo quando o app volta."""
import asyncio, os, subprocess, sys, time
_p = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(_p, 'testar-convite.py'), encoding='utf-8').read().split('\nasync def rodar()')[0].replace("'PORTA = 8841'", "'PORTA = 8872'")
exec(compile(_src.replace('__file__', repr(os.path.join(_p, 'testar-convite.py'))), 'convite', 'exec'))
async def espera(pg, ms=900): await pg.wait_for_timeout(ms)
async def volta(pg): await pg.reload(); await pg.wait_for_function(VISTO, timeout=30000, polling=50); await espera(pg, 1800)
async def rodar():
    async with async_playwright() as p:
        for nome, B in (('chromium', p.chromium), ('webkit', p.webkit)):
            print(nome); br = await B.launch(); c, a = await nova(br, '2026-12-27T10:00', perm='granted'); casa = lambda: a.b.d['casas/c1']
            await a.evaluate("()=>{state.settings.cards=[{nome:'Ouro',fechamento:25,vencimento:8,comprometido:{'2027-01':434.68}}];prepararFaturas();state.settings.faturaAjuste={'2027-01':{fat_ouro:434.68}};saveSettings();return saveFixedToFirestore()}"); await espera(a)
            b = await c.new_page(); b.erros = []; b.on('pageerror', lambda e: b.erros.append(str(e))); await b.add_init_script(notif('granted', 'granted')); await b.goto(f'http://localhost:{PORTA}/app/'); await b.wait_for_function(VISTO, timeout=30000, polling=50); await espera(b, 1800)
            def celular():   # o celular salva o valor certo
                casa()['cards'][0]['comprometido'] = {'2027-01': 978.37}; casa()['faturaAjuste']['2027-01'] = {'fat_ouro': 978.37}; casa()['paidFixed'] = {'2026-12': ['z']}; a.b.ver += 1
            certo = lambda: casa()['cards'][0]['comprometido'].get('2027-01') == 978.37 and casa()['faturaAjuste']['2027-01'].get('fat_ouro') == 978.37 and casa()['paidFixed'].get('2026-12') == ['z']
            celular()
            await b.evaluate("async()=>{await loadFixedFromFirestore();await saveFixedToFirestore()}"); await espera(b)   # uma aba vê o novo
            ok(certo(), 'a aba que leu a nuvem não estraga nada')
            await a.evaluate("()=>{saveSettings();guardarPagosLocal()}")   # a outra guarda o que tinha
            await volta(a); ok(certo(), 'reabrir a aba velha não desfaz o que o celular salvou'); ok(await a.evaluate("valorFaturaMes(cartaoPorNome('Ouro'),'2027-01')") == 978.37, 'e ela passa a mostrar o valor certo')
            # a aba velha grava outra coisa, sem recarregar
            casa()['cards'][0]['comprometido'] = {'2027-01': 500}; casa()['faturaAjuste']['2027-01'] = {'fat_ouro': 500}; a.b.ver += 1
            await b.evaluate("async()=>{await loadFixedFromFirestore()}"); await espera(b, 500)
            await a.evaluate("()=>{state.settings.budgets.mercado=321;saveSettings();return saveFixedToFirestore()}"); await espera(a)
            ok(casa()['cards'][0]['comprometido']['2027-01'] == 500 and casa()['faturaAjuste']['2027-01']['fat_ouro'] == 500 and casa()['budgets'].get('mercado') == 321, 'mudar outra coisa na aba velha leva só essa coisa')
            await volta(b); await volta(a); ok(casa()['cards'][0]['comprometido']['2027-01'] == 500 and casa()['budgets'].get('mercado') == 321, 'e continua certo depois de reabrir as duas')
            await b.close()
            # sem internet: a mudança fica no aparelho e sobe depois
            await a.evaluate("()=>{window.__sr=window.salvarCasa;state.settings.budgets.lazer=77;saveSettings()}"); await volta(a); await espera(a, 800); ok(casa()['budgets'].get('lazer') == 77 and casa()['cards'][0]['comprometido']['2027-01'] == 500, 'mudança que não tinha subido sobe ao reabrir')
            # carimbo da versão anterior não prova nada: vale a nuvem
            await a.evaluate("()=>{const s=JSON.parse(localStorage.ff_settings);s._carimbo='velho1';s.cards[0].comprometido={'2027-01':1};localStorage.ff_base_carimbo='velho1';window.onpagehide=null;const t=JSON.stringify(s);localStorage.ff_settings=t;window.saveSettings=()=>{}}"); await volta(a); ok(casa()['cards'][0]['comprometido']['2027-01'] == 500, 'aparelho que vem da versão anterior com dado velho: vale a nuvem')
            ok(not a.erros and not b.erros, f'sem erro {a.erros[:2]} {b.erros[:2]}'); await c.close(); await br.close()
srv_ = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORTA)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(rodar())
finally: srv_.terminate()
print('ABAS OK' if not falhas else f'{len(falhas)} FALHA(S)'); sys.exit(bool(falhas))
