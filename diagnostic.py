#!/usr/bin/env python3
"""Diagnostic de lecture : pourquoi un flux ne se lit-il pas dans un navigateur ?

Usage : python3 diagnostic.py   (à lancer quand rien n'est en lecture ailleurs : le compte n'a qu'une connexion)

Les identifiants sont demandés ici, dans le terminal. Ils ne sont écrits nulle part et n'apparaissent pas dans
le résultat : seuls le protocole (http/https), le nom de la machine, le code de réponse, le type de fichier et
les codecs sont affichés. Les chemins, identifiants, mots de passe et jetons sont remplacés par « … ».
"""
import getpass, json, re, shutil, subprocess, sys, urllib.error, urllib.parse, urllib.request

UAS = {
    "navigateur iPhone": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1",
    "lecteur VLC (app TV)": "VLC/3.0.20 LibVLC/3.0.20",
}
BROWSER = UAS["navigateur iPhone"]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


HOP = urllib.request.build_opener(NoRedirect)


def mask(url):
    """« https://hôte:port/…ext » : rien de ce qui suit le nom de la machine n'est affiché."""
    u = urllib.parse.urlsplit(url)
    ext = re.search(r"\.([a-z0-9]{2,5})$", u.path or "", re.I)
    return f"{u.scheme}://{u.netloc.split('@')[-1]}/…{('.' + ext.group(1)) if ext else ''}"


def kind_of(data):
    if data[:4] == b"\x1aE\xdf\xa3": return "MKV"
    if data[4:8] == b"ftyp": return "MP4"
    if data[:7] == b"#EXTM3U": return "liste HLS"
    if data[:1] == b"G" and (len(data) < 189 or data[188:189] == b"G"): return "flux TS"
    if data[:4] == b"RIFF": return "AVI"
    if data[:1] in (b"{", b"[", b"<"): return "texte / page d'erreur"
    return "inconnu" if data else "vide"


def get(url, ua, limit=4096):
    """Un seul saut : (code, en-têtes, début du contenu) ou (None, erreur, b'')."""
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Range": f"bytes=0-{limit - 1}", "Origin": "https://exemple.vercel.app"})
    try:
        with HOP.open(req, timeout=15) as r:
            return r.status, r.headers, r.read(limit)
    except urllib.error.HTTPError as e:
        return e.code, e.headers, b""
    except Exception as e:
        return None, type(e).__name__, b""


def follow(url, ua):
    """Suit les redirections en affichant chaque étape (masquée). Renvoie (url finale, code, en-têtes, début du contenu)."""
    for _ in range(6):
        code, headers, data = get(url, ua)
        if code is None:
            print(f"      {mask(url)}  →  pas de réponse ({headers})")
            return url, None, None, b""
        loc = headers.get("Location")
        if code in (301, 302, 303, 307, 308) and loc:
            print(f"      {mask(url)}  →  {code}, redirige")
            url = urllib.parse.urljoin(url, loc)
            continue
        print(f"      {mask(url)}  →  {code} · {headers.get('Content-Type', '?')} · {kind_of(data)} · accès entre sites : {headers.get('Access-Control-Allow-Origin') or 'non'}")
        return url, code, headers, data
    return url, None, None, b""


def https_too(url, ua):
    """Le même flux existe-t-il en HTTPS ? (indispensable pour une page hébergée en HTTPS)"""
    if url.startswith("https://"):
        return True
    code, headers, data = get("https://" + url[len("http://"):], ua)
    ok = code in (200, 206) and kind_of(data) not in ("texte / page d'erreur", "vide", "inconnu")
    print(f"      même adresse en HTTPS  →  {'OK' if ok else 'non (' + str(code if code else headers) + ')'}")
    return ok


def codecs(url, ua):
    if not shutil.which("ffprobe"):
        return ""
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-user_agent", ua, "-show_entries", "stream=codec_type,codec_name", "-of", "csv=p=0", url],
                             capture_output=True, text=True, timeout=40).stdout
    except Exception:
        return ""
    pairs = [l.split(",")[:2] for l in out.strip().splitlines() if "," in l]
    return " · ".join(sorted({f"{b if b in ('video', 'audio') else a} {a if b in ('video', 'audio') else b}" for a, b in pairs if "subtitle" not in (a, b)}))


def api(base, user, pwd, action, extra=""):
    url = f"{base}/player_api.php?username={urllib.parse.quote(user)}&password={urllib.parse.quote(pwd)}" + (f"&action={action}" if action else "") + extra
    req = urllib.request.Request(url, headers={"User-Agent": BROWSER})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def main():
    print("Diagnostic de lecture — à lancer quand rien n'est en lecture ailleurs.\n")
    host = re.sub(r"^[a-z]+:/+", "", input("Serveur (ex. line.exemple.xyz) : ").strip(), flags=re.I).rstrip("/")
    user = input("Identifiant : ").strip()
    pwd = getpass.getpass("Mot de passe (ne s'affiche pas) : ")
    verdict = []

    base = None
    print("\n1. Catalogue")
    for scheme in ("https", "http"):
        try:
            o = api(f"{scheme}://{host}", user, pwd, None)
            ok = str((o.get("user_info") or {}).get("auth")) == "1"
            print(f"   {scheme} : {'connexion acceptée' if ok else 'identifiants refusés'}")
            if ok and not base: base = f"{scheme}://{host}"
        except urllib.error.HTTPError as e:
            print(f"   {scheme} : réponse {e.code}" + (" (identifiants refusés)" if e.code in (401, 403, 511, 513) else ""))
        except Exception as e:
            print(f"   {scheme} : pas de réponse ({type(e).__name__})")
    if not base:
        print("\n→ Connexion impossible : vérifie l'adresse et les identifiants."); return
    seg = f"{urllib.parse.quote(user)}/{urllib.parse.quote(pwd)}"

    print("\n2. Une chaîne en direct")
    try:
        cats = api(base, user, pwd, "get_live_categories")
        cat = next((c for c in cats if re.search(r"\bFR\b|france", c.get("category_name", ""), re.I)), cats[0])
        ch = api(base, user, pwd, "get_live_streams", "&category_id=" + str(cat["category_id"]))[0]
        for ext, label in (("m3u8", "format HLS (celui des navigateurs)"), ("ts", "format TS (celui de l'app TV)")):
            for name, ua in UAS.items():
                print(f"   {label}, vu comme {name} :")
                final, code, headers, data = follow(f"{base}/live/{seg}/{ch['stream_id']}.{ext}", ua)
                good = code in (200, 206) and kind_of(data) in ("liste HLS", "flux TS")
                if good and ext == "m3u8":
                    first = next((l.strip() for l in data.decode("utf-8", "replace").splitlines() if l.strip() and not l.startswith("#")), "")
                    if first:
                        segurl = urllib.parse.urljoin(final, first)
                        print(f"      morceaux vidéo servis par : {mask(segurl)}")
                        final = segurl if segurl.startswith("http://") else final
                secure = good and https_too(final, ua)
                if ext == "m3u8" and name == "navigateur iPhone":
                    verdict.append("Direct : " + ("lisible depuis une page HTTPS (Vercel)." if secure else "lisible seulement depuis une page HTTP (flux non disponible en HTTPS)." if good else f"refusé à un navigateur en HLS (code {code})."))
                if ext == "m3u8" and name != "navigateur iPhone" and good and not any("refusé" not in v for v in verdict[-1:]):
                    verdict.append("        Le même flux est accepté pour VLC : le fournisseur filtre les navigateurs.")
    except Exception as e:
        print(f"   test impossible ({type(e).__name__})")

    print("\n3. Des films")
    try:
        cats = api(base, user, pwd, "get_vod_categories")
        cat = next((c for c in cats if re.search(r"\bFR\b|france", c.get("category_name", ""), re.I)), cats[0])
        films = api(base, user, pwd, "get_vod_streams", "&category_id=" + str(cat["category_id"]))
        exts = {}
        for f in films: exts[f.get("container_extension") or "?"] = exts.get(f.get("container_extension") or "?", 0) + 1
        print("   formats dans cette catégorie : " + ", ".join(f"{n} en {e}" for e, n in sorted(exts.items(), key=lambda x: -x[1])))
        picks = []
        for e in sorted(exts, key=lambda x: -exts[x])[:2]:
            picks.append(next(f for f in films if (f.get("container_extension") or "?") == e))
        for f in picks:
            ext = f.get("container_extension") or "mp4"
            print(f"   un film en {ext}, vu comme navigateur iPhone :")
            final, code, headers, data = follow(f"{base}/movie/{seg}/{f['stream_id']}.{ext}", BROWSER)
            good = code in (200, 206) and kind_of(data) in ("MKV", "MP4", "AVI", "flux TS")
            secure = good and https_too(final, BROWSER)
            cd = codecs(final, BROWSER) if good else ""
            if cd: print(f"      codecs : {cd}")
            safari = good and kind_of(data) == "MP4" and not re.search(r"audio (ac3|eac3|dts|truehd)", cd)
            verdict.append(f"Film {ext} : " + ("refusé à un navigateur (code %s)." % code if not good else
                           ("lisible par Safari" if safari else "illisible par Safari (" + kind_of(data) + (", " + cd if cd else "") + ")") +
                           (", y compris depuis une page HTTPS." if secure else ", mais seulement depuis une page HTTP.")))
    except Exception as e:
        print(f"   test impossible ({type(e).__name__})")

    print("\n== Résumé ==")
    for v in verdict: print(" • " + v)
    print("\nAucun identifiant ni jeton n'apparaît ci-dessus.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nInterrompu.")
