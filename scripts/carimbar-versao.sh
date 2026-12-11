#!/bin/sh
# Rodar antes de publicar uma mudança no app: grava a versão no app e em
# app/versao.json, para os aparelhos saberem que há versão nova.
cd "$(git rev-parse --show-toplevel)" || exit 1
V=$(date -u +%Y%m%d%H%M%S)
sed -i "s/VERSAO_APP = '[^']*'/VERSAO_APP = '$V'/" app/index.html
printf '{"v":"%s"}\n' "$V" > app/versao.json
echo "versão $V"
