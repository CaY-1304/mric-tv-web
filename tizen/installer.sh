#!/bin/bash
# App TV pour TV Samsung (Tizen).
#   bash tizen/installer.sh                 prépare tizen/build/ et, si Tizen Studio est là, le paquet TV.wgt signé
#   bash tizen/installer.sh 192.168.1.50    pareil, puis installe et lance l'app sur la TV à cette adresse
# Une seule fois avant : TV en mode développeur, Tizen Studio, profil de certificat Samsung (voir tizen/README.md).
set -euo pipefail
cd "$(dirname "$0")"
TV_IP="${1:-}"
PROFIL="${TIZEN_PROFILE:-TV}"                  # nom du profil de certificat dans le Certificate Manager
STUDIO="${TIZEN_STUDIO:-$HOME/tizen-studio}"
TIZEN="$STUDIO/tools/ide/bin/tizen"
SDB="$STUDIO/tools/sdb"
[ -x "$TIZEN" ] || [ ! -f "$TIZEN.bat" ] || TIZEN="$TIZEN.bat"   # Windows (Git Bash)
APP_ID="MricTVweb0.TV"                         # doit suivre tizen:application dans config.xml

rm -rf build && mkdir -p build/icons
cp config.xml build/
cp ../icons/icon-512.png build/icon.png
cp ../icons/*.png build/icons/
cp ../favicon.ico ../manifest.json build/
# la page web, avec la bibliothèque du lecteur de la TV à la place de hls.js (inutile sur TV)
sed 's#<script src="https://cdnjs.cloudflare.com/ajax/libs/hls.js/[^"]*"></script>#<script src="$WEBAPIS/webapis/webapis.js"></script>#' ../index.html > build/index.html
grep -qF '$WEBAPIS/webapis/webapis.js' build/index.html || { echo "✗ balise hls.js introuvable dans index.html : adapter la ligne sed de ce script."; exit 1; }
echo "✓ Dossier prêt : tizen/build"
# paquet non signé, pour l'émulateur (tvemu) : pas besoin de Tizen Studio ni de certificat
if command -v zip >/dev/null; then
  rm -f TV-emulateur.wgt && (cd build && zip -qr ../TV-emulateur.wgt .)
  echo "✓ Paquet pour l'émulateur : tizen/TV-emulateur.wgt"
fi

if [ ! -x "$TIZEN" ] && [ ! -f "$TIZEN" ]; then
  echo "Tizen Studio introuvable dans $STUDIO : pas de paquet .wgt. Voir tizen/README.md."
  exit 0
fi
"$TIZEN" package -t wgt -s "$PROFIL" -- "$PWD/build" \
  || { echo "✗ Signature impossible : il faut un profil de certificat nommé « $PROFIL » (tizen/README.md, étape 4)."; exit 1; }
WGT="$(cd build && ls *.wgt | head -1)"
echo "✓ Paquet : tizen/build/$WGT"
[ -z "$TV_IP" ] && exit 0

"$SDB" connect "$TV_IP" \
  || { echo "✗ TV injoignable à $TV_IP : mode développeur avec l'IP de cet ordinateur, TV redémarrée, même réseau (tizen/README.md, étape 2)."; exit 1; }
SERIAL="$TV_IP:26101"
"$TIZEN" install -n "$WGT" -s "$SERIAL" -- "$PWD/build"
"$TIZEN" run -p "$APP_ID" -s "$SERIAL"
echo "✓ Installée et lancée sur la TV ($TV_IP). Elle s'appelle « TV » dans les applis."
