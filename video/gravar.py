"""Grava o vídeo comercial do FlowFinance sem ninguém encostar no celular.

Abre o palco (video/palco.html), que mostra o app em modo demonstração
dentro de um celular desenhado, e executa o roteiro abaixo: toca nos
botões, digita, rola a tela e troca as legendas. Depois junta os sons do
próprio app nos momentos em que eles tocariam.

Uso:   python3 video/gravar.py            (com um servidor na raiz do projeto)
Saída: video/saida/flowfinance-vertical.mp4

Mudou a tela do app? Rode de novo: o vídeo sai atualizado.
"""
import asyncio, os, shutil, subprocess, sys, time
from pathlib import Path
from playwright.async_api import async_playwright

RAIZ  = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / 'video' / 'saida'
BASE  = os.environ.get('FF_BASE', 'http://localhost:8765')
L, A  = 1080, 1920

TOQUE_JS = """
(() => {
  const st = document.createElement('style');
  st.textContent = `.ff-toque{position:fixed;width:54px;height:54px;margin:-27px 0 0 -27px;border-radius:50%;
    background:rgba(255,255,255,.28);border:2px solid rgba(255,255,255,.75);pointer-events:none;z-index:99999;
    animation:fftq .55s ease-out forwards}
    @keyframes fftq{from{transform:scale(.35);opacity:1}to{transform:scale(1.25);opacity:0}}`;
  document.head.appendChild(st);
  window.ffToque = (x, y) => { const d = document.createElement('div'); d.className = 'ff-toque';
    d.style.left = x + 'px'; d.style.top = y + 'px'; document.body.appendChild(d); setTimeout(() => d.remove(), 600); };
})()
"""

async def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    bruto = SAIDA / 'bruto'
    shutil.rmtree(bruto, ignore_errors=True)
    sons = []   # (segundo, arquivo, volume)

    async with async_playwright() as p:
        nav = await p.chromium.launch()
        ctx = await nav.new_context(viewport={'width': L, 'height': A}, locale='pt-BR',
                                    timezone_id='America/Sao_Paulo',
                                    record_video_dir=str(bruto), record_video_size={'width': L, 'height': A})
        pg = await ctx.new_page()
        t0 = time.monotonic()
        agora = lambda: time.monotonic() - t0
        erros = []
        pg.on('pageerror', lambda e: erros.append(str(e)))

        await pg.goto(f'{BASE}/video/palco.html', wait_until='load')
        app = pg.frame_locator('#cel')
        quadro = next(f for f in pg.frames if 'demo=1' in f.url)
        await quadro.evaluate(TOQUE_JS)

        espera  = lambda s: pg.wait_for_timeout(int(s * 1000))
        legenda = lambda t, s='': pg.evaluate('([t,s]) => legenda(t,s)', [t, s])

        async def tocar(seletor, pausa=0.5):
            el = app.locator(seletor).first
            await el.scroll_into_view_if_needed()
            cx = await el.evaluate('e => { const r = e.getBoundingClientRect(); return [r.left + r.width/2, r.top + r.height/2]; }')
            await quadro.evaluate('([x,y]) => ffToque(x,y)', cx)
            await espera(0.18)
            await el.click()
            await espera(pausa)

        async def rolar(y, dur=1.4):
            await quadro.evaluate("""([y,d]) => new Promise(ok => {
                const de = window.scrollY, t0 = performance.now();
                const passo = t => { const k = Math.min(1, (t - t0) / d), e = k < .5 ? 2*k*k : 1 - Math.pow(-2*k + 2, 2) / 2;
                  window.scrollTo(0, de + (y - de) * e); k < 1 ? requestAnimationFrame(passo) : ok(); };
                requestAnimationFrame(passo); })""", [y, dur * 1000])

        # ── 1. Abertura: a moeda enchendo, depois o início ────────────
        sons.append((0.3, 'abertura-impacto.mp3', 0.55))
        await legenda('Fim do mês e o dinheiro *sumiu?*', 'Não é falta de esforço. É falta de enxergar.')
        await espera(4.6)

        # ── 2. Tudo numa tela ─────────────────────────────────────────
        await legenda('A casa inteira *numa tela só*', 'O que entrou, o que saiu e o que sobra')
        await espera(1.0)
        await rolar(330, 1.6)
        await espera(2.2)

        # ── 3. Lançar um gasto ────────────────────────────────────────
        await legenda('Lançou em *5 segundos*', 'Valor, categoria, pronto')
        await tocar('button[data-nav="launch"]', 0.9)
        await tocar('#qAmount', 0.2)
        await app.locator('#qAmount').type('18640', delay=110)
        await espera(0.4)
        await app.locator('#qSelOrigem').select_option(index=1)
        await espera(0.5)
        await app.locator('#qSelPay').select_option(index=1)
        await espera(0.5)
        sons.append((agora() + 0.25, 'gasto-moeda.mp3', 0.9))
        await tocar('button[onclick="handleQuickSubmit()"]', 2.4)

        # ── 4. Conta vencendo ─────────────────────────────────────────
        await legenda('Conta vencendo? *O app avisa.*', 'E comemora com você quando ela é paga')
        await tocar('button[data-nav="dashboard"]', 1.6)
        sons.append((agora() + 0.3, 'pago-plateia.mp3', 0.7))
        await tocar('button[onclick^="toggleFixedPaid"]', 4.2)
        # Dispensa o convite de anexar comprovante, para ele não seguir pelas outras telas.
        await quadro.evaluate("typeof fecharConvite === 'function' && fecharConvite()")
        await espera(0.5)

        # ── 5. Cartão e parcelas ──────────────────────────────────────
        await legenda('Cartão e parcelas *no mês certo*', 'Veja o que já está comprometido lá na frente')
        await tocar('button[data-nav="planning"]', 1.5)
        await rolar(620, 2.0)
        await espera(2.2)

        # ── 6. Auditoria ──────────────────────────────────────────────
        await legenda('Uma auditoria que *fala a sua língua*', 'Onde subiu, onde dá para cortar')
        await tocar('button[data-nav="charts"]', 1.5)
        await rolar(640, 2.2)
        await espera(2.6)

        # ── 7. A casa ─────────────────────────────────────────────────
        await legenda('Uma compra. *A casa toda.*', 'Você e quem divide as contas, vendo a mesma coisa')
        await tocar('button[data-nav="settings"]', 0.8)
        alvo = await quadro.evaluate("(() => { const c = document.getElementById('cardCasa'); return c ? c.getBoundingClientRect().top + window.scrollY - 110 : 0; })()")
        await rolar(alvo, 1.8)
        await espera(3.0)

        # ── 8. Fecho ──────────────────────────────────────────────────
        await pg.evaluate('encerrar()')
        await espera(4.6)

        fim = agora()
        await ctx.close()
        await nav.close()
        if erros: print('ERROS NA PÁGINA:', erros[:5])

    webm = sorted(bruto.glob('*.webm'))[-1]
    mp4  = SAIDA / 'flowfinance-vertical.mp4'
    # Sons do próprio app, cada um no instante em que tocaria.
    entradas, filtros, rotulos = ['-i', str(webm)], [], []
    for i, (t, arq, vol) in enumerate(sons, start=1):
        entradas += ['-i', str(RAIZ / 'sons' / arq)]
        filtros.append(f'[{i}:a]adelay={int(t*1000)}|{int(t*1000)},volume={vol}[a{i}]')
        rotulos.append(f'[a{i}]')
    filtros.append(''.join(rotulos) + f'amix=inputs={len(sons)}:normalize=0,apad[aud]')
    cmd = ['ffmpeg', '-y', *entradas, '-filter_complex', ';'.join(filtros),
           '-map', '0:v', '-map', '[aud]', '-t', f'{fim:.2f}',
           '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', '30',
           '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', str(mp4)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-1500:]); sys.exit(1)
    print(f'OK {mp4}  {fim:.1f}s  {mp4.stat().st_size/1e6:.1f} MB')

asyncio.run(main())
