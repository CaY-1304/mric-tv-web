#!/bin/bash
# Fabrique les vidéos de test du faux serveur (40 s d'image de mire + un flux « direct »). Demande ffmpeg.
set -e
cd "$(dirname "$0")"
mkdir -p media/hls
ffmpeg -loglevel error -y -f lavfi -i "testsrc2=size=640x360:rate=25" -f lavfi -i "sine=frequency=440:sample_rate=44100" -t 40 \
  -c:v libx264 -preset veryfast -pix_fmt yuv420p -g 50 -c:a aac -b:a 96k -movflags +faststart media/clip.mp4
# un « film » en MKV comme chez les fournisseurs : image H.264, deux pistes son AC3 5.1 (anglais puis français), 2 minutes
ffmpeg -loglevel error -y -f lavfi -i "testsrc2=size=640x360:rate=24" -f lavfi -i "sine=frequency=440:sample_rate=48000" -f lavfi -i "sine=frequency=880:sample_rate=48000" -t 120 \
  -map 0:v -map 1:a -map 2:a -c:v libx264 -preset veryfast -bf 2 -g 48 -pix_fmt yuv420p -b:v 500k \
  -c:a ac3 -ac 6 -b:a 192k -metadata:s:a:0 language=eng -metadata:s:a:1 language=fre media/clip.mkv
# la même mire en WebM (VP8 + Opus) : seul format vidéo que lit le Chromium de l'émulateur TV (tvemu)
ffmpeg -loglevel error -y -i media/clip.mp4 -c:v libvpx -b:v 600k -c:a libopus media/clip.webm
ffmpeg -loglevel error -y -i media/clip.mp4 -c copy -f hls -hls_time 4 -hls_list_size 0 -hls_segment_filename "media/hls/seg%03d.ts" media/hls/index.m3u8
echo "✓ Vidéos de test prêtes. Lance : python3 demo/serveur.py   (identifiants : demo / demo, serveur http://localhost:8788)"
