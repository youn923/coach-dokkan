#!/bin/bash
# Met à jour les données du site. En cas d'échec, rien n'est modifié.
set -euo pipefail
cd "$(dirname "$0")/.."
S=$(mktemp -d)
[ -f ajouts.json ] || echo '{}' > "$S/ajouts.json"
[ -f ajouts.json ] && cp ajouts.json "$S/ajouts.json"
python3 outils/maj.py "$S/sortie" data.json "$S/ajouts.json"
cd "$S/sortie"; test -s data.json; test -s persos.json
rm -f box.json _equipes*.json
R="$OLDPWD"
for f in data.json persos.json *.webp; do [ -e "$f" ] && mv "$f" "$R/$f"; done
mv ./*.json "$R/outils/"
