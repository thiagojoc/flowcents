#!/usr/bin/env python3
"""Teste do site (index.html). Rodar antes de TODA publicação que mexa no site.

Confere, no celular (390), no notebook (1024 e 1366) e no monitor (1440):
  - nenhum erro de código;
  - nenhuma sobra de rolagem lateral;
  - um título principal só;
  - a seção das partículas fica presa na tela enquanto rola (no computador);
  - nenhuma tela vazia ao rolar a página inteira;
  - botões de compra com link e planos antes dos recursos.
Sai com código 1 se achar qualquer problema.
Uso: python3 scripts/testar-site.py [http://localhost:8765/]
"""
import asyncio, io, sys
from playwright.async_api import async_playwright
from PIL import Image, ImageStat

URL = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8765/'
TAMANHOS = [(390, 844, True), (1024, 768, False), (1366, 768, False), (1440, 900, False)]

async def main():
    problemas = []
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--no-sandbox'])
        for w, h, cel in TAMANHOS:
            ctx = await b.new_context(viewport={'width': w, 'height': h}, is_mobile=cel, has_touch=cel)
            pg = await ctx.new_page(); erros = []
            pg.on('pageerror', lambda e: erros.append(str(e)[:160]))
            await pg.goto(URL, wait_until='domcontentloaded'); await pg.wait_for_timeout(3000)
            ev = pg.evaluate
            def ruim(msg): problemas.append(f'{w}px: {msg}')
            sobra = await ev('document.documentElement.scrollWidth - innerWidth')
            if sobra > 1: ruim(f'rolagem lateral de {sobra}px')
            if await ev("document.querySelectorAll('h1').length") != 1: ruim('mais de um título principal')
            if await ev("[...document.querySelectorAll('[data-compra]')].some(a => !/^https:\\/\\//.test(a.href))"): ruim('botão de compra sem link')
            if not await ev("document.getElementById('planos').offsetTop < document.getElementById('recursos').offsetTop"): ruim('planos depois dos recursos')
            if not cel:
                topo, alt = await ev("[document.getElementById('story').offsetTop, document.getElementById('story').offsetHeight]")
                for f in (0.3, 0.6):
                    await ev(f'scrollTo(0, {int(topo + (alt - h) * f)})'); await pg.wait_for_timeout(900)
                    y = await ev("document.querySelector('.story-pin').getBoundingClientRect().top")
                    if abs(y) > 4: ruim(f'seção das partículas não prende na tela (topo em {int(y)}px a {int(f*100)}% da seção)')
                    if not await ev("document.querySelectorAll('.story-txt .c.on').length"): ruim(f'seção das partículas sem texto a {int(f*100)}%')
            total = await ev('document.documentElement.scrollHeight'); y = 0; vazias = []
            while y < total - h // 2:
                await ev(f'scrollTo(0, {y})'); await pg.wait_for_timeout(450)
                im = Image.open(io.BytesIO(await pg.screenshot(type='jpeg', quality=60))).convert('L').crop((0, 90, w, h))
                if ImageStat.Stat(im).stddev[0] < 6: vazias.append(y)
                y += h
            if vazias: ruim('tela vazia ao rolar, em y = ' + ', '.join(map(str, vazias[:6])))
            if erros: ruim('erro de código: ' + ' | '.join(erros[:3]))
            print(f'{w}x{h}: altura {total}px ({total / h:.1f} telas)')
            await ctx.close()
        await b.close()
    if problemas:
        print('\nPROBLEMAS NO SITE:'); [print(' -', x) for x in problemas]; sys.exit(1)
    print('SITE OK')
asyncio.run(main())
