"""Grava o vídeo comercial do FlowFinance sem ninguém encostar no celular.

Abre o palco (video/palco.html), que mostra o app em modo demonstração
dentro de um celular desenhado, e executa o roteiro abaixo: toca nos
botões, digita, rola a tela e troca as legendas. Depois junta os sons do
próprio app nos momentos em que eles tocariam.

Uso:   python3 video/gravar.py            (com um servidor na raiz do projeto)
Saída: video/saida/flowfinance-vertical.mp4

Narração: voz sintética gratuita e local (Piper, voz pt_BR "faber", dados
em CC0). Aponte FF_VOZ para o arquivo .onnx. Sem ele, o vídeo sai só com
legenda. Cada cena dura o que a fala dela durar, então o ritmo acompanha a
narração em vez de correr na frente.
Trilha: video/trilha.mp3 (Mixkit, "Curiosity", licença gratuita).

Mudou a tela do app? Rode de novo: o vídeo sai atualizado.
"""
import asyncio, os, shutil, subprocess, sys, time
from pathlib import Path
from playwright.async_api import async_playwright

RAIZ  = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / 'video' / 'saida'
BASE  = os.environ.get('FF_BASE', 'http://localhost:8765')
L, A  = 1080, 1920
VOZ    = Path(os.environ.get('FF_VOZ', '/tmp/voz/faber.onnx'))
TRILHA = RAIZ / 'video' / 'trilha.mp3'
RITMO  = os.environ.get('FF_RITMO', '0.92')   # menor = fala mais rápida e animada
TOM    = os.environ.get('FF_TOM', '0.92')     # menor = voz mais grave

# O que a voz diz em cada cena. Escrito para ser falado: números por
# extenso e o nome do app do jeito que se pronuncia.
FALAS = [
    'Fim do mês, e o dinheiro sumiu? Não é falta de esforço. É falta de enxergar.',
    'Com o Flow Finance, a casa inteira cabe numa tela só! O que entrou, o que saiu, e o que sobra.',
    'Lançar um gasto leva cinco segundos. Valor, categoria, pronto.',
    'Conta vencendo? O aplicativo avisa antes. E quando você paga, ele comemora com você.',
    'Compras no cartão e parcelas caem no mês certo. Você vê hoje o que já está comprometido lá na frente.',
    'Todo mês, uma auditoria em português claro. Onde o gasto subiu, e onde dá para cortar.',
    'Divide as contas com alguém? No plano casal, vocês dois veem a mesma coisa, cada um no seu celular!',
    'Flow Finance! A partir de quarenta e sete reais, uma vez só. Sem mensalidade, e sem conectar no seu banco!',
]

def gerar_falas():
    """Devolve [(arquivo, duração)] por cena, ou [] se não houver voz instalada."""
    # Narração já gravada (video/voz/fala1.mp3 ... fala8.mp3) tem prioridade.
    # A atual foi gerada no Google AI Studio, voz "Mako", com direção de
    # locutor de comercial animado. Mudou o texto de uma cena? Gere a fala
    # de novo lá e troque o arquivo.
    gravadas = [RAIZ / 'video' / 'voz' / f'fala{i+1}.mp3' for i in range(len(FALAS))]
    if all(p.exists() for p in gravadas):
        dur = lambda p: float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)],
                                             capture_output=True, text=True).stdout.strip())
        return [(p, dur(p)) for p in gravadas]
    if not VOZ.exists():
        print('Sem voz em', VOZ, '· vídeo sai só com legenda.')
        return []
    pasta = SAIDA / 'voz'; pasta.mkdir(parents=True, exist_ok=True)
    out = []
    for i, fala in enumerate(FALAS):
        wav = pasta / f'fala{i+1}.wav'
        bruto = pasta / f'bruto{i+1}.wav'
        subprocess.run([sys.executable, '-m', 'piper', '-m', str(VOZ), '-c', str(VOZ) + '.json',
                        '--length-scale', RITMO, '--noise-scale', '0.75', '--noise-w-scale', '0.9',
                        '-f', str(bruto)], input=fala, text=True, capture_output=True, check=True)
        # TOM abaixo de 1 deixa a voz mais grave sem mudar a velocidade.
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(bruto), '-af',
                        f'asetrate=22050*{TOM},aresample=44100,atempo=1/{TOM},loudnorm=I=-16:TP=-1.5', str(wav)], check=True)
        d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(wav)],
                                 capture_output=True, text=True).stdout.strip())
        out.append((wav, d))
    return out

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
    sons = []   # (segundo, caminho do arquivo, volume)
    falas = gerar_falas()
    som = lambda nome: RAIZ / 'sons' / nome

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

        # Abre uma cena: troca a legenda, solta a fala e devolve uma função
        # que segura a cena até a fala terminar.
        async def cena(n, titulo, apoio):
            inicio = agora()
            await legenda(titulo, apoio)
            dur = 0
            if falas:
                arq, dur = falas[n - 1]
                sons.append((inicio + 0.45, arq, 1.0))
            async def segurar(folga=0.7):
                falta = inicio + 0.45 + dur + folga - agora()
                if falta > 0: await espera(falta)
            return segurar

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
        sons.append((0.3, som('abertura-curta.mp3'), 0.5))
        fim_cena = await cena(1, 'Fim do mês e o dinheiro *sumiu?*', 'Não é falta de esforço. É falta de enxergar.')
        await espera(4.6)
        await fim_cena()

        # ── 2. Tudo numa tela ─────────────────────────────────────────
        fim_cena = await cena(2, 'A casa inteira *numa tela só*', 'O que entrou, o que saiu e o que sobra')
        await espera(1.6)
        await rolar(330, 2.6)
        await espera(2.0)
        await fim_cena()

        # ── 3. Lançar um gasto ────────────────────────────────────────
        fim_cena = await cena(3, 'Lançou em *5 segundos*', 'Valor, categoria, pronto')
        await tocar('button[data-nav="launch"]', 1.2)
        await tocar('#qAmount', 0.2)
        await app.locator('#qAmount').type('18640', delay=170)
        await espera(0.7)
        await app.locator('#qSelOrigem').select_option(index=1)
        await espera(0.8)
        await app.locator('#qSelPay').select_option(index=1)
        await espera(0.8)
        sons.append((agora() + 0.25, som('gasto-positivo.mp3'), 0.8))
        await tocar('button[onclick="handleQuickSubmit()"]', 3.0)
        await fim_cena()

        # ── 4. Conta vencendo ─────────────────────────────────────────
        fim_cena = await cena(4, 'Conta vencendo? *O app avisa.*', 'E comemora com você quando ela é paga')
        await tocar('button[data-nav="dashboard"]', 2.6)
        sons.append((agora() + 0.3, som('pago-sino.mp3'), 0.8))
        await tocar('button[onclick^="toggleFixedPaid"]', 4.6)
        await fim_cena(0.4)
        # Dispensa o convite de anexar comprovante, para ele não seguir pelas outras telas.
        await quadro.evaluate("typeof fecharConvite === 'function' && fecharConvite()")
        await espera(0.5)

        # ── 5. Cartão e parcelas ──────────────────────────────────────
        fim_cena = await cena(5, 'Cartão e parcelas *no mês certo*', 'Veja o que já está comprometido lá na frente')
        await tocar('button[data-nav="planning"]', 2.4)
        await rolar(620, 3.0)
        await espera(2.0)
        await fim_cena()

        # ── 6. Auditoria ──────────────────────────────────────────────
        fim_cena = await cena(6, 'Uma auditoria que *fala a sua língua*', 'Onde subiu, onde dá para cortar')
        await tocar('button[data-nav="charts"]', 2.0)
        await rolar(640, 3.2)
        await espera(2.4)
        await fim_cena()

        # ── 7. A casa ─────────────────────────────────────────────────
        fim_cena = await cena(7, 'Plano casal: *os dois veem tudo*', 'Cada um no seu celular, a mesma casa')
        await tocar('button[data-nav="settings"]', 1.0)
        alvo = await quadro.evaluate("(() => { const c = document.getElementById('cardCasa'); return c ? c.getBoundingClientRect().top + window.scrollY - 110 : 0; })()")
        await rolar(alvo, 2.4)
        await espera(2.4)
        await fim_cena()

        # ── 8. Fecho ──────────────────────────────────────────────────
        inicio8 = agora()
        await pg.evaluate('encerrar()')
        d8 = 0
        if falas:
            sons.append((inicio8 + 0.6, falas[7][0], 1.0)); d8 = falas[7][1]
        await espera(max(4.6, 0.6 + d8 + 1.6))

        fim = agora()
        await ctx.close()
        await nav.close()
        if erros: print('ERROS NA PÁGINA:', erros[:5])

    webm = sorted(bruto.glob('*.webm'))[-1]
    mp4  = SAIDA / 'flowfinance-vertical.mp4'
    # Sons do próprio app, cada um no instante em que tocaria.
    entradas, filtros, rotulos = ['-i', str(webm)], [], []
    for i, (t, arq, vol) in enumerate(sons, start=1):
        entradas += ['-i', str(arq)]
        filtros.append(f'[{i}:a]aresample=44100,adelay={int(t*1000)}|{int(t*1000)},volume={vol}[a{i}]')
        rotulos.append(f'[a{i}]')
    if TRILHA.exists():
        n = len(sons) + 1
        entradas += ['-stream_loop', '-1', '-i', str(TRILHA)]
        # Baixa sob a voz, com entrada e saída suaves.
        filtros.append(f'[{n}:a]aresample=44100,volume=0.065,afade=t=in:d=1.2,afade=t=out:st={max(0, fim-2.2):.2f}:d=2.2[trilha]')
        rotulos.append('[trilha]')
    filtros.append(''.join(rotulos) + f'amix=inputs={len(rotulos)}:normalize=0:duration=longest,alimiter=limit=0.95[aud]')
    cmd = ['ffmpeg', '-y', *entradas, '-filter_complex', ';'.join(filtros),
           '-map', '0:v', '-map', '[aud]', '-t', f'{fim:.2f}',
           '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', '30',
           '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', str(mp4)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-1500:]); sys.exit(1)
    print(f'OK {mp4}  {fim:.1f}s  {mp4.stat().st_size/1e6:.1f} MB')

asyncio.run(main())
