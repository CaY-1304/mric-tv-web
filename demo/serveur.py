#!/usr/bin/env python3
"""Faux serveur Xtream pour tester l'app web sans vrai compte (identifiants : demo / demo)."""
import base64, json, os, re, sys, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "media")
b64 = lambda s: base64.b64encode(s.encode()).decode()

LIVE_CATS = [("1", "FR | Généraliste"), ("2", "FR | Sport"), ("3", "UK | News"), ("4", "DE | Allgemein")]
CHANNELS = {"1": ["TF1 HD", "France 2 HD", "M6 HD", "ARTE", "TMC", "W9", "C8", "France 5"], "2": ["FR | Eurosport 1", "RMC Sport 1", "beIN Sports 1"],
            "3": ["UK: BBC News", "UK: Sky News"], "4": ["DE: ARD", "DE: ZDF"]}
VOD_CATS = [("10", "|FR| NOUVEAUTÉS"), ("11", "FR | Action"), ("12", "UK | Drama")]
SER_CATS = [("20", "|FR| NOUVEAUTÉS SÉRIES"), ("21", "FR | Comédie")]
FILMS = ["Le Grand Bleu (1988)", "Intouchables (2011)", "Amélie (2001)", "La Haine (1995)", "Léon (1994)", "Le Dîner de cons (1998)",
         "OSS 117 (2006)", "Les Visiteurs (1993)", "Taxi (1998)", "Astérix: Mission Cléopâtre (2002)", "Bienvenue chez les Ch'tis (2008)", "Le Fabuleux Voyage"]
SERIES = ["Lupin", "Le Bureau des légendes", "Kaamelott", "Dix pour cent", "Engrenages", "HPI"]

def channels(cat=None):
    out, n = [], 0
    for cid, names in CHANNELS.items():
        for name in names:
            n += 1
            if cat in (None, cid):
                out.append({"num": n, "name": name, "stream_type": "live", "stream_id": 100 + n, "stream_icon": "", "category_id": cid})
    return out

def vods(cat=None):
    out = []
    for i, name in enumerate(FILMS * 30):  # 360 films : de quoi tester le défilement et la recherche
        cid = VOD_CATS[i % len(VOD_CATS)][0]
        if cat in (None, cid):
            title = name if i < len(FILMS) else re.sub(r" \(", f" {i // len(FILMS) + 1} (", name, 1)
            out.append({"num": i + 1, "name": ("FR | " if i % 2 else "") + title, "stream_type": "movie", "stream_id": 1000 + i,
                        "stream_icon": "", "rating": "7.4", "category_id": cid, "container_extension": "mkv" if i % 7 == 6 else "mp4"})
    return out

def series(cat=None):
    out = []
    for i, name in enumerate(SERIES * 4):
        cid = SER_CATS[i % len(SER_CATS)][0]
        if cat in (None, cid):
            out.append({"num": i + 1, "name": name + (f" {i // len(SERIES) + 1}" if i >= len(SERIES) else ""), "series_id": 2000 + i, "cover": "",
                        "plot": "Une série de démonstration pour tester l'application.", "genre": "Drame", "releaseDate": "2021-01-08", "category_id": cid, "backdrop_path": []})
    return out

def series_info(sid):
    name = next((s["name"] for s in series() if s["series_id"] == sid), "Série")
    eps = {}
    for season in (1, 2):
        eps[str(season)] = [{"id": str(sid * 100 + season * 10 + e), "episode_num": e, "title": f"FR | {name} - S{season:02d}E{e:02d} - Chapitre {e}",
                             "container_extension": "mp4", "season": season, "info": {"duration": "00:00:40", "movie_image": ""}} for e in (1, 2, 3)]
    return {"info": {"name": name, "plot": "Une série de démonstration pour tester l'application.", "genre": "Drame", "releaseDate": "2021-01-08", "cover": "", "backdrop_path": []}, "episodes": eps}

def epg(sid):
    now = int(time.time()); start = now - now % 3600
    titles = ["Le journal", "Le film du soir", "Documentaire : les océans", "Météo"]
    return {"epg_listings": [{"title": b64(titles[(sid + i) % 4]), "description": b64("Description du programme, avec des accents : été, forêt, Noël."),
                              "start_timestamp": str(start + i * 3600), "stop_timestamp": str(start + (i + 1) * 3600)} for i in range(4)]}

class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Expose-Headers", "Content-Length, Content-Range")
    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code); self.cors(); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def send_file(self, path, ctype):
        if not os.path.isfile(path): self.send_response(404); self.cors(); self.send_header("Content-Length", "0"); self.end_headers(); return
        size = os.path.getsize(path); start, end = 0, size - 1
        m = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        if m and (m.group(1) or m.group(2)):
            if m.group(1): start = int(m.group(1)); end = int(m.group(2)) if m.group(2) else size - 1
            else: start = max(0, size - int(m.group(2)))
            end = min(end, size - 1); self.send_response(206); self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        else: self.send_response(200)
        self.cors(); self.send_header("Accept-Ranges", "bytes"); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(end - start + 1)); self.end_headers()
        with open(path, "rb") as f:
            f.seek(start); left = end - start + 1
            try:
                while left > 0:
                    chunk = f.read(min(65536, left))
                    if not chunk: break
                    self.wfile.write(chunk); left -= len(chunk)
            except (BrokenPipeError, ConnectionResetError): pass
    def do_GET(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == "/player_api.php":
            ok = q.get("username") == "demo" and q.get("password") == "demo"
            if not ok: return self.send_json({"user_info": {"auth": 0}})
            a = q.get("action"); cat = q.get("category_id")
            if a is None: return self.send_json({"user_info": {"auth": 1, "status": "Active", "username": "demo", "exp_date": str(int(time.time()) + 58 * 86400), "is_trial": "0", "active_cons": "0", "max_connections": "1", "created_at": "1750000000"}, "server_info": {}})
            if a == "get_live_categories": return self.send_json([{"category_id": i, "category_name": n} for i, n in LIVE_CATS])
            if a == "get_vod_categories": return self.send_json([{"category_id": i, "category_name": n} for i, n in VOD_CATS])
            if a == "get_series_categories": return self.send_json([{"category_id": i, "category_name": n} for i, n in SER_CATS])
            if a == "get_live_streams": return self.send_json(channels(cat))
            if a == "get_vod_streams": return self.send_json(vods(cat))
            if a == "get_series": return self.send_json(series(cat))
            if a == "get_series_info": return self.send_json(series_info(int(q.get("series_id", 0))))
            if a == "get_vod_info": return self.send_json({"info": {"plot": "Un film de démonstration pour tester l'application web.", "genre": "Comédie, Drame", "releasedate": "2011-11-02", "duration": "00:00:40", "backdrop_path": []}})
            if a == "get_short_epg": return self.send_json(epg(int(q.get("stream_id", 0))))
            return self.send_json([])
        m = re.match(r"^/live/demo/demo/(\d+)\.m3u8$", u.path)
        if m: return self.send_file(os.path.join(ROOT, "hls", "index.m3u8"), "application/vnd.apple.mpegurl")
        m = re.match(r"^/live/demo/demo/(seg\d+\.ts)$", u.path)
        if m: return self.send_file(os.path.join(ROOT, "hls", m.group(1)), "video/mp2t")
        m = re.match(r"^/(movie|series)/demo/demo/(\d+)\.(\w+)$", u.path)
        if m:
            if m.group(3) == "mkv": return self.send_file(os.path.join(ROOT, "clip.mkv"), "video/x-matroska")  # MKV, son AC3 : converti à la volée par l'app
            if m.group(3) == "webm": return self.send_file(os.path.join(ROOT, "clip.webm"), "video/webm")  # pour l'émulateur TV, dont le Chromium ne lit pas le H.264
            if m.group(3) != "mp4": return self.send_file(os.path.join(ROOT, "absent"), "application/octet-stream")  # format « illisible » pour tester le repli
            return self.send_file(os.path.join(ROOT, "clip.mp4"), "video/mp4")
        self.send_response(404); self.cors(); self.send_header("Content-Length", "0"); self.end_headers()

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8788
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
