"""Prüft eine veröffentlichte Website gegen den gebauten Ordner dist/.

    python website_bauen.py
    python website_pruefen.py https://bence.darvas.ch
"""
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DIST = Path(__file__).resolve().parent / "dist"
# Cloudflare fügt auf darvas.ch die eigene Besucherstatistik in jede HTML-Seite ein
STATISTIK = re.compile(rb'(?:<!-- Cloudflare Pages Analytics -->)?<script[^>]*static\.cloudflareinsights\.com/beacon[^>]*></script>\n?')


def hole(adresse, **kopf):
    anfrage = urllib.request.Request(adresse, headers={"User-Agent": "website-pruefung", **kopf})
    try:
        with urllib.request.urlopen(anfrage, timeout=60) as antwort:
            inhalt = antwort.read()
            if "text/html" in antwort.headers.get("Content-Type", ""):
                inhalt = STATISTIK.sub(b"", inhalt)
            return antwort.status, antwort.headers, inhalt
    except urllib.error.HTTPError as fehler:
        return fehler.code, fehler.headers, fehler.read()


def pruefe_datei(basis, name):
    status, _, inhalt = hole(f"{basis}/{name}")
    if status != 200:
        return f"/{name}: Status {status}"
    return None if inhalt == (DIST / name).read_bytes() else f"/{name}: anderer Inhalt als in dist/"


def pruefe(basis):
    namen = [p.relative_to(DIST).as_posix() for p in DIST.rglob("*") if p.is_file() and p.name != "_headers"]
    with ThreadPoolExecutor(8) as gruppe:
        fehler = [f for f in gruppe.map(lambda n: pruefe_datei(basis, n), sorted(namen)) if f]
    for adresse, datei in (("/", "index.html"), ("/epl/", "epl/index.html"), ("/epl", "epl/index.html")):
        status, _, inhalt = hole(basis + adresse)
        if status != 200 or inhalt != (DIST / datei).read_bytes():
            fehler.append(f"{adresse}: Status {status} oder falsche Seite")
    if (status := hole(basis + "/gibt-es-nicht")[0]) != 404:
        fehler.append(f"Unbekannte Adresse: Status {status} statt 404")
    film = "epl/film/wembley.mp4"
    status, kopf, inhalt = hole(f"{basis}/{film}", Range="bytes=1000-1999")
    if status != 206 or inhalt != (DIST / film).read_bytes()[1000:2000] or not kopf.get("Content-Range"):
        fehler.append(f"Film: Ausschnitte funktionieren nicht (Status {status}), Safari spielt ihn dann nicht ab")
    return len(namen), fehler


def leitet_auf_https(basis):
    """Ob die Adresse ohne «s» zur sicheren Adresse führt."""
    with urllib.request.urlopen(urllib.request.Request(basis.replace("https://", "http://", 1), headers={"User-Agent": "website-pruefung"}), timeout=60) as antwort:
        return antwort.url.startswith("https://")


def main():
    if len(sys.argv) != 2 or not sys.argv[1].startswith("http"):
        sys.exit(__doc__)
    basis = sys.argv[1].rstrip("/")
    for versuch in range(4):                       # eine neue Fassung ist nicht überall sofort sichtbar
        if versuch:
            time.sleep(20)
        anzahl, fehler = pruefe(basis)
        if not fehler:
            print(f"{basis}: alle {anzahl} Dateien in Ordnung")
            if not leitet_auf_https(basis):
                print("::warning::http:// führt nicht automatisch zu https://")
            return
    sys.exit(f"{basis} ist nicht in Ordnung:\n" + "\n".join(fehler))


if __name__ == "__main__":
    main()
