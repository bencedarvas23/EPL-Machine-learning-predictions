"""Baut die ganze Website in den Ordner dist/ und prüft sie.

    python website_bauen.py

portfolio/ kommt nach dist/, website/ (EPL Forecast) nach dist/epl/. Braucht nur Python, keine Pakete.
"""
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import unquote, urldefrag, urlsplit

WURZEL = Path(__file__).resolve().parent
ENDUNGEN = {".html", ".css", ".js", ".json", ".webp", ".png", ".jpg", ".svg", ".ico", ".mp4", ".woff2", ".txt", ".pdf"}
GROESSTE_DATEI = 25 * 1024 * 1024          # Grenze von Cloudflare je Datei
ALTE_ADRESSEN = re.compile(r"netlify|github\.io|raw\.githubusercontent\.com|epl-forecast/", re.I)


def baue(ziel):
    shutil.rmtree(ziel, ignore_errors=True)
    for quelle, ordner in ((WURZEL / "portfolio", ziel), (WURZEL / "website", ziel / "epl")):
        shutil.copytree(quelle, ordner, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".*"))
    for name in ("_headers", "404.html"):
        shutil.copy(WURZEL / "cloudflare" / name, ziel / name)
    setze_kurse_ein(ziel)
    # Das Programm auf Cloudflare muss die Grösse der Filme kennen, um Ausschnitte zu liefern
    filme = {"/" + p.relative_to(ziel).as_posix(): p.stat().st_size for p in sorted(ziel.rglob("*.mp4"))}
    (WURZEL / "cloudflare" / "filme.json").write_text(json.dumps(filme, indent=1) + "\n", encoding="utf-8")


def setze_kurse_ein(ziel):
    """Aktuelle Aktienkurse aus portfolio/kurse.json in beide Sprachfassungen des Portfolios."""
    kurse = json.dumps(json.loads((ziel / "kurse.json").read_text(encoding="utf-8")), separators=(",", ":"))
    for name in ("index.html", "en.html"):
        text, anzahl = re.subn(r'(<script id="pxdata" type="application/json">).*?(</script>)', lambda t: t[1] + kurse + t[2],
                               (ziel / name).read_text(encoding="utf-8"), flags=re.S)
        if anzahl != 1:
            sys.exit(f"{name}: Platz für die Aktienkurse nicht gefunden")
        (ziel / name).write_text(text, encoding="utf-8")


def verweise(datei, text):
    """Adressen, die eine HTML- oder CSS-Datei verwendet."""
    if datei.suffix == ".css":
        return re.findall(r"url\(\s*['\"]?([^'\")]+)", text)
    ohne_skripte = re.sub(r"(<script\b[^>]*>).*?</script>", r"\1", text, flags=re.S)
    return re.findall(r"\s(?:href|src|poster)=[\"']([^\"']*)", ohne_skripte)


def pruefe(ziel):
    """Liefert alle Fehler der gebauten Website als Liste."""
    fehler = []
    for name in ("index.html", "en.html", "404.html", "epl/index.html", "epl/en.html", "epl/daten.json"):
        if not (ziel / name).is_file():
            fehler.append(f"{name} fehlt")
    for datei in sorted(p for p in ziel.rglob("*") if p.is_file()):
        name = datei.relative_to(ziel).as_posix()
        if name == "_headers":
            continue
        if datei.suffix not in ENDUNGEN:
            fehler.append(f"{name}: Dateien dieser Art gehören nicht auf die Website")
            continue
        if datei.stat().st_size > GROESSTE_DATEI:
            fehler.append(f"{name}: grösser als 25 MB")
        if datei.suffix not in {".html", ".css", ".js", ".json"}:
            continue
        text = datei.read_text(encoding="utf-8")
        if treffer := ALTE_ADRESSEN.search(text):
            fehler.append(f"{name}: alte Adresse «{treffer.group()}»")
        if datei.suffix == ".json":
            try:
                json.loads(text)
            except ValueError as grund:
                fehler.append(f"{name}: kein gültiges JSON ({grund})")
        if datei.suffix not in {".html", ".css"}:
            continue
        for verweis in verweise(datei, text):
            adresse = urldefrag(verweis)[0]
            teile = urlsplit(adresse)
            if teile.scheme or teile.netloc or not teile.path:
                continue
            pfad = unquote(teile.path)
            gesucht = ziel / pfad.lstrip("/") if pfad.startswith("/") else datei.parent / pfad
            if pfad.endswith("/"):
                gesucht /= "index.html"
            if not gesucht.is_file():
                fehler.append(f"{name}: «{verweis}» führt ins Leere")
    return fehler


def main():
    ziel = WURZEL / "dist"
    baue(ziel)
    if fehler := pruefe(ziel):
        sys.exit("Die Website ist nicht in Ordnung:\n" + "\n".join(fehler))
    dateien = [p for p in ziel.rglob("*") if p.is_file()]
    print(f"dist/ ist fertig: {len(dateien)} Dateien, {sum(p.stat().st_size for p in dateien) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
