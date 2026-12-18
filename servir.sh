#!/bin/bash
# Met l'app à disposition du Mac et des téléphones du même Wi-Fi.  Usage : bash servir.sh
cd "$(dirname "$0")"
PORT=8790
IP="$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null)"
echo "Sur ce Mac        : http://localhost:$PORT"
[ -n "$IP" ] && echo "Sur le téléphone  : http://$IP:$PORT   (même Wi-Fi ; laisse cette fenêtre ouverte)"
echo "Arrêter : Ctrl+C"
exec python3 -m http.server "$PORT" --bind 0.0.0.0
