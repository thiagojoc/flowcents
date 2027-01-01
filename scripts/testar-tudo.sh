#!/bin/sh
# REGRA MÁXIMA: nada do app ou do site é publicado, nem dado como pronto, sem
# passar por todos estes testes. Só quando todos passam a marca é gravada, e o
# gancho de envio (scripts/gancho-envio.sh) barra a publicação sem ela.
# Instalar o gancho numa cópia nova: sh scripts/testar-tudo.sh --instalar
cd "$(git rev-parse --show-toplevel)" || exit 1
G=$(git rev-parse --git-dir)
marca(){ git ls-files -s -- app index.html ig scripts/check-and-notify.mjs | sha256sum | cut -d' ' -f1; }
um(){ if timeout 900 python3 "scripts/$1" >"/tmp/$1.log" 2>&1; then echo "ok     $1"; else echo "FALHA  $1"; grep -E "FALHA|Error" "/tmp/$1.log" | head -5; fi; }
if [ "$1" = "--um" ]; then um "$2"; exit; fi
if [ "$1" = "--marca" ]; then marca; exit; fi
cp scripts/gancho-envio.sh "$G/hooks/pre-push" && chmod +x "$G/hooks/pre-push"
[ "$1" = "--instalar" ] && { echo "gancho instalado"; exit; }
if [ -n "$(git diff --name-only -- app index.html ig scripts/check-and-notify.mjs)" ]; then echo "Rode 'git add' antes: o teste vale para o que vai ser publicado."; exit 1; fi
M=$(marca); rm -f "$G/testado"; ruim=0
curl -s -o /dev/null -m 3 http://localhost:8765/ || { (setsid nohup python3 -m http.server 8765 >/dev/null 2>&1 </dev/null &); sleep 1; }
node --check scripts/check-and-notify.mjs && node --check app/firebase-messaging-sw.js || ruim=1
cp scripts/testar-venda.js /tmp/testar-venda.cjs; if node /tmp/testar-venda.cjs greenn/webhook.gs >/tmp/venda.log 2>&1; then echo "ok     testar-venda.js"; else echo "FALHA  testar-venda.js"; grep FALHA /tmp/venda.log; ruim=1; fi
cp scripts/testar-emails.js /tmp/testar-emails.cjs; if node /tmp/testar-emails.cjs >/tmp/emails.log 2>&1; then echo "ok     testar-emails.js"; else echo "FALHA  testar-emails.js"; grep FALHA /tmp/emails.log; ruim=1; fi
# Vários ao mesmo tempo (JUNTOS=1 volta a um por vez). Os demorados saem na frente.
# Cada teste tem a sua porta: teste novo precisa de um número que ninguém usa.
# O da abertura mede tempo: roda sozinho, antes, para os outros não atrapalharem a medida.
sh scripts/testar-tudo.sh --um testar-abertura.py | tee /tmp/bateria-itens.txt
printf '%s\n' testar-festa.py testar-convite.py testar-primeiro-acesso.py testar-site.py simular-usuarios.py testar-sincronia.py testar-quitado.py testar-olhinho.py testar-acesso.py testar.py testar-faturas.py testar-abas.py testar-painel.py testar-chaves.py testar-saida.py testar-indique.py testar-casa.py testar-barra.py testar-copia.py testar-totais.py testar-datas.py testar-filtros.py testar-categorias.py testar-dinheiro.py testar-auditoria.py testar-nick.py testar-tutorial.py testar-saldo.py testar-faltas.py testar-renda.py testar-orcamento.py testar-parcelas.py testar-marcas.py | xargs -P "${JUNTOS:-3}" -n 1 sh scripts/testar-tudo.sh --um | tee -a /tmp/bateria-itens.txt
[ "$(grep -c '^ok ' /tmp/bateria-itens.txt)" = 34 ] && ! grep -q '^FALHA' /tmp/bateria-itens.txt || ruim=1
[ "$M" = "$(marca)" ] || { echo "Os arquivos mudaram durante o teste. Rode de novo."; exit 1; }
[ $ruim = 0 ] || { echo "NÃO PUBLICAR"; exit 1; }
echo "$M" > "$G/testado"; echo "TUDO TESTADO"
