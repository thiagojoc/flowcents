#!/usr/bin/env python3
"""Confere se app, site e e-mails citam caminhos de tela que ainda existem.

O mapa de caminhos fica em app/index.html (const AJUDA_NICK, que o Nick usa
para responder "como eu faço X"). Este script lê os nomes reais do menu
(NAV), das seções de Finanças (SECOES_FIN) e do painel Mais, e aponta:
  1. frases antigas conhecidas (lista ANTIGOS, com o motivo);
  2. todo caminho escrito como "A > B" cujo A ou B não existe mais.
Rode depois de mudar qualquer tela de lugar ou de nome:
    python3 scripts/checar-caminhos.py
Sai com código 1 se achar algo. Os e-mails que rodam no Apps Script são os
de greenn/webhook.gs: depois de corrigir aqui, publique o script de novo.
"""
import re, sys, pathlib
RAIZ = pathlib.Path(__file__).resolve().parent.parent
ARQUIVOS = ['app/index.html', 'index.html', 'greenn/webhook.gs', 'termos.html', 'privacidade.html', 'lp/index.html']
app = (RAIZ / 'app/index.html').read_text(encoding='utf-8')

nav = re.findall(r"label:'([^']+)'", re.search(r"const NAV = \[(.*?)\];", app, re.S).group(1))
fin = re.findall(r"t:'([^']+)'", re.search(r"const SECOES_FIN = \[(.*?)\n\];", app, re.S).group(1))
mais = re.findall(r"t:'([^']+)'", re.search(r"function abrirMais\(\)\{(.*?)\n\}", app, re.S).group(1))
MAIS_EXTRAS = ['Instalar o app', 'Contar um problema ou ideia']
RAIZES = set(nav) | {'Clientes', 'Ajustes', 'Perfil', 'Configurações'}
FILHOS = {'Finanças': set(fin), 'Mais': set(mais) | set(MAIS_EXTRAS)}

# Frases que já foram verdade e não são mais. Acrescente aqui a cada mudança.
ANTIGOS = [
    (r"\b[Aa]ba Gastei\b", "a aba Gastei de Lançar virou Rápido (19/12/2026)"),
    (r"\b[Aa]ba Metas\b|menu Metas", "Metas saiu do menu de baixo e foi para Mais > Metas (13/12/2026)"),
    (r"Mais\s*(>|&gt;)\s*Histórico", "Histórico saiu de Mais e foi para o menu de baixo (13/12/2026)"),
    (r"Ir para Contas", "a aba Contas virou Finanças (12/12/2026)"),
    (r"Cadastre em Contas\b", "cartão se cadastra em Finanças > Cartões"),
    (r"(aba|tela|menu|em|na) Contas(?! a pagar)\b(?! que| do| da| de| fixas| pagas| em| e )", "a aba Contas virou Finanças"),
    (r"Mais > A casa", "A casa fica em Mais > Ajustes > A casa"),
    (r"c[óo]digo (de convite )?de 6 letras", "o código de convite tem 9 caracteres"),
    (r"Limites definidos na planilha", "o limite agora se define em Finanças > Orçamento"),
    (r'pelo "Terminei"', 'o botão de digitar o valor é "Sem nota: digitar o valor"'),
    (r"Finanças > Sobra\b|quadro Sobra\b", "Sobra virou Guardar"),
]
achados = []
def norm(x): return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", x)).strip(" .,:;\"'`")
for nome in ARQUIVOS:
    p = RAIZ / nome
    if not p.exists(): continue
    for i, linha in enumerate(p.read_text(encoding='utf-8').splitlines(), 1):
        if 'ANTIGOS' in linha or 'checar-caminhos' in linha: continue
        for rx, motivo in ANTIGOS:
            m = re.search(rx, linha)
            if m: achados.append(f"{nome}:{i}: \"{m.group(0)}\" -> {motivo}")
        # caminhos "A > B" em texto (ignora código: exige letra maiúscula nos dois lados)
        for m in re.finditer(r"\b(Início|Lançar|Histórico|Metas|Finanças|Mais|Contas)\s*(?:>|&gt;)\s*([A-ZÁÉÍÓÚÂÊÔÃÕ][^<>&\"'`]{2,45})", linha):
            a, resto = m.group(1), norm(m.group(2))
            if a not in RAIZES:
                achados.append(f"{nome}:{i}: \"{a} > {resto[:25]}\" -> \"{a}\" não é item do menu ({', '.join(nav)})")
            elif a in FILHOS and not any(resto.lower().startswith(x.lower()) for x in FILHOS[a]):
                achados.append(f"{nome}:{i}: \"{a} > {resto[:25]}\" -> não existe em {a} ({', '.join(sorted(FILHOS[a]))})")
print(f"Menu: {', '.join(nav)}\nFinanças: {', '.join(fin)}\nMais: {', '.join(mais + MAIS_EXTRAS)}")
print(f"Mapa do Nick: {len(re.findall(r'{ k:', re.search(r'const AJUDA_NICK = \[(.*?)\n\];', app, re.S).group(1)))} caminhos")
if achados:
    print(f"\n{len(achados)} texto(s) com caminho antigo:")
    print("\n".join(achados)); sys.exit(1)
print("\nNenhum caminho antigo encontrado.")
