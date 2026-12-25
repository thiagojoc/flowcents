#!/bin/sh
# Barra o envio de mudança no app ou no site que não passou em testar-tudo.sh.
cd "$(git rev-parse --show-toplevel)" || exit 1
P="app index.html ig scripts/check-and-notify.mjs"
git diff --quiet origin/main HEAD -- $P && exit 0
A=$(git ls-tree -r HEAD -- $P | awk '{print $1" "$3" 0\t"$4}' | sha256sum | cut -d' ' -f1)
[ "$A" = "$(cat "$(git rev-parse --git-dir)/testado" 2>/dev/null)" ] && exit 0
echo "ENVIO BARRADO: esta versão não passou em scripts/testar-tudo.sh" >&2; exit 1
