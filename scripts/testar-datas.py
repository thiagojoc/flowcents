#!/usr/bin/env python3
"""O que é de data especial só aparece no dia certo. Nasceu em 26/12/2026: o
gorro de Natal ficou no ar depois do Natal porque nenhum teste olhava o dia seguinte."""
import asyncio, os, sys, subprocess
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIAS = [('2026-12-01', 0), ('2026-12-23', 0), ('2026-12-24', 1), ('2026-12-25', 1), ('2026-12-26', 0), ('2026-12-31', 0), ('2027-01-01', 0), ('2027-02-24', 0), ('2027-12-24', 1)]
async def main():
    ruim = 0; srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8795', '-d', RAIZ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch()
            for url, sel in (('app/?demo=1&limpo=1', '.logo'), ('?site=1', '.marca')):
                for dia, quer in DIAS:
                    for hora in ('00:01', '23:58'):
                        g = await b.new_page(timezone_id='America/Maceio')
                        await g.add_init_script("{const D=Date,z=D.now(),a=new D('%sT%s:00-03:00').getTime();window.Date=class extends D{constructor(...x){x.length?super(...x):super(a+D.now()-z)}static now(){return a+D.now()-z}}}" % (dia, hora))
                        for _ in range(40):
                            try: await g.goto('http://127.0.0.1:8795/' + url, wait_until='domcontentloaded'); break
                            except Exception: await asyncio.sleep(.25)
                        await g.wait_for_selector(sel, state='attached')
                        tem = await g.evaluate("s=>getComputedStyle(document.querySelector(s),'::before').backgroundImage.includes('svg')", sel)
                        if tem != bool(quer): ruim += 1; print('FALHA ', url, dia, hora, 'gorro', tem)
                        await g.close()
            # Tela aberta na virada do dia 25 para o 26
            g = await b.new_page(timezone_id='America/Maceio'); await g.clock.install(time='2026-12-25T23:59:00-03:00'); await g.goto('http://127.0.0.1:8795/app/?demo=1&limpo=1'); await g.wait_for_selector('.logo')
            antes = await g.evaluate("document.documentElement.classList.contains('natal')"); await g.clock.run_for(125000); depois = await g.evaluate("document.documentElement.classList.contains('natal')")
            if not antes or depois: ruim += 1; print('FALHA  virada com o app aberto', antes, depois)
            await b.close()
    finally: srv.kill()
    print('FALHOU' if ruim else 'DATAS OK'); sys.exit(bool(ruim))
asyncio.run(main())
