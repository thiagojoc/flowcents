#!/bin/sh
# REGRA MÁXIMA: nada do app ou do site é publicado, nem dado como pronto, sem
# passar por todos estes testes. Só quando todos passam a marca é gravada, e o
# gancho de envio (scripts/gancho-envio.sh) barra a publicação sem ela.
# Instalar o gancho numa cópia nova: sh scripts/testar-tudo.sh --instalar
cd "$(git rev-parse --show-toplevel)" || exit 1
G=$(git rev-parse --git-dir)
marca(){ git ls-files -s -- app index.html ig scripts/check-and-notify.mjs | sha256sum | cut -d' ' -f1; }
if [ "$1" = "--marca" ]; then marca; exit; fi
cp scripts/gancho-envio.sh "$G/hooks/pre-push" && chmod +x "$G/hooks/pre-push"
[ "$1" = "--instalar" ] && { echo "gancho instalado"; exit; }
if [ -n "$(git diff --name-only -- app index.html ig scripts/check-and-notify.mjs)" ]; then echo "Rode 'git add' antes: o teste vale para o que vai ser publicado."; exit 1; fi
M=$(marca); rm -f "$G/testado"; ruim=0
curl -s -o /dev/null -m 3 http://localhost:8765/ || { (setsid nohup python3 -m http.server 8765 >/dev/null 2>&1 </dev/null &); sleep 1; }
node --check scripts/check-and-notify.mjs && node --check app/firebase-messaging-sw.js || ruim=1
cp scripts/testar-venda.js /tmp/testar-venda.cjs; if node /tmp/testar-venda.cjs greenn/webhook.gs >/tmp/venda.log 2>&1; then echo "ok     testar-venda.js"; else echo "FALHA  testar-venda.js"; grep FALHA /tmp/venda.log; ruim=1; fi
for t in testar.py testar-barra.py testar-copia.py testar-sincronia.py testar-casa.py testar-saida.py testar-chaves.py testar-indique.py testar-painel.py testar-quitado.py testar-olhinho.py testar-acesso.py testar-totais.py testar-faturas.py testar-abas.py testar-abertura.py testar-festa.py testar-datas.py testar-convite.py testar-filtros.py testar-categorias.py testar-dinheiro.py testar-auditoria.py testar-primeiro-acesso.py simular-usuarios.py testar-site.py; do
  if timeout 900 python3 "scripts/$t" >"/tmp/$t.log" 2>&1; then echo "ok     $t"; else echo "FALHA  $t"; grep -E "FALHA|Error" "/tmp/$t.log" | head -5; ruim=1; fi
done
[ "$M" = "$(marca)" ] || { echo "Os arquivos mudaram durante o teste. Rode de novo."; exit 1; }
[ $ruim = 0 ] || { echo "NÃO PUBLICAR"; exit 1; }
echo "$M" > "$G/testado"; echo "TUDO TESTADO"
