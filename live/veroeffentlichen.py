"""Dateien eines Stichtags als Release auf GitHub veröffentlichen (Abschnitt 6).

Verwendet das Programm `gh`, das auf GitHub bereits eingerichtet ist. Massgebend ist
immer das Release. Bricht ein Lauf nach der Veröffentlichung ab, holt der nächste die
Dateien von dort zurück und berechnet nichts neu.
"""
import json
import shutil
import subprocess

import pandas as pd

from epl import plan

from . import modell, regeln
from .auswertung import lies_verzeichnis

TYPEN = {".csv": "text/csv", ".json": "application/json", ".md": "text/markdown"}


def _gh(*argumente, roh=False):
    lauf = subprocess.run(["gh", "api", *argumente], capture_output=True)
    if lauf.returncode:
        raise SystemExit(f"GitHub hat abgelehnt: {lauf.stderr.decode(errors='replace').strip()}")
    return lauf.stdout if roh else json.loads(lauf.stdout or "null")


def alle_releases(projekt):
    releases, seite = [], 1
    while teil := _gh(f"repos/{projekt}/releases?per_page=100&page={seite}"):
        releases, seite = releases + teil, seite + 1
    return releases


def _trage_ein(release, stichtag):
    """Ergänzt die Liste der Veröffentlichungen. Der Zeitpunkt stammt von GitHub."""
    verzeichnis = lies_verzeichnis()
    zeile = {"stichtag": stichtag, "release": release["tag_name"], "adresse": release["html_url"],
             "veroeffentlicht_am": release["published_at"], "unveraenderlich": bool(release.get("immutable"))}
    neu = pd.concat([verzeichnis[verzeichnis["stichtag"] != stichtag], pd.DataFrame([zeile])], ignore_index=True)
    regeln.TIPPS.mkdir(exist_ok=True)
    neu.sort_values("stichtag").to_csv(regeln.TIPPS / "veroeffentlichungen.csv", index=False, lineterminator="\n")
    return zeile


def gleiche_ab(projekt):
    """Holt veröffentlichte Tipps zurück, die im Projektordner fehlen, und räumt Entwürfe weg."""
    bekannt = set(lies_verzeichnis()["release"])
    for release in alle_releases(projekt):
        name = release["tag_name"]
        if not name.startswith(("tipps-", "regeln-")):
            continue
        if release["draft"]:
            _gh("-X", "DELETE", f"repos/{projekt}/releases/{release['id']}")
        elif name.startswith("tipps-") and name not in bekannt:
            stichtag = name.split("-", 2)[2]
            ordner = regeln.TIPPS / stichtag
            shutil.rmtree(ordner, ignore_errors=True)
            ordner.mkdir(parents=True)
            for datei in release["assets"]:
                inhalt = _gh("-H", "Accept: application/octet-stream",
                             f"repos/{projekt}/releases/assets/{datei['id']}", roh=True)
                (ordner / datei["name"]).write_bytes(inhalt)
            _trage_ein(release, stichtag)


def _entwurf(projekt, commit, name, titel, text, dateien):
    """Legt ein Release als Entwurf an und hängt die Dateien an. Es ist noch nicht öffentlich."""
    entwurf = _gh("-X", "POST", f"repos/{projekt}/releases", "-F", "draft=true", "-f", f"tag_name={name}",
                  "-f", f"target_commitish={commit}", "-f", f"name={titel}", "-f", f"body={text}")
    for datei in dateien:
        _gh("-X", "POST", "-H", f"Content-Type: {TYPEN[datei.suffix]}", "--input", str(datei),
            f"https://uploads.github.com/repos/{projekt}/releases/{entwurf['id']}/assets?name={datei.name}")
    return entwurf["id"]


def _oeffentlich(projekt, nummer):
    _gh("-X", "PATCH", f"repos/{projekt}/releases/{nummer}", "-F", "draft=false")
    release = _gh(f"repos/{projekt}/releases/{nummer}")
    if not release.get("immutable"):
        print("::warning::Das Release ist nicht unveränderlich. Bitte in den Einstellungen einschalten.")
    return release


def veroeffentliche_regeln(projekt, commit):
    """Hält Regeln und Modellversion einmalig fest, bevor der erste Tipp erscheint."""
    name = f"regeln-{regeln.VERSION}"
    if any(r["tag_name"] == name and not r["draft"] for r in alle_releases(projekt)):
        return
    nummer = _entwurf(projekt, commit, name, f"Regeln und Modell {regeln.VERSION}",
                      "Regeln der Live-Prognosen und das fest trainierte Modell, veröffentlicht vor dem ersten Live-Tipp.",
                      [plan.WURZEL / "README_Live-Prognosen.md", modell.datei()])
    print("Regeln veröffentlicht:", _oeffentlich(projekt, nummer)["html_url"])


def veroeffentliche(projekt, commit, ordner, letzte_frist):
    """Veröffentlicht die Dateien eines Stichtags.

    Alles wird zuerst als Entwurf hochgeladen. Vor dem letzten Schritt wird die Frist
    nochmals geprüft.
    """
    name = f"tipps-{len(lies_verzeichnis()) + 1:03d}-{ordner.name}"
    nummer = _entwurf(projekt, commit, name, f"Live-Tipps zum Stichtag {pd.Timestamp(ordner.name):%d.%m.%Y}",
                      (ordner / "TIPPS.md").read_text(encoding="utf-8"), sorted(ordner.iterdir()))
    if pd.Timestamp.now(tz="UTC") > letzte_frist:
        _gh("-X", "DELETE", f"repos/{projekt}/releases/{nummer}")
        raise SystemExit("Die Frist ist während der Veröffentlichung abgelaufen. Es gibt keine Live-Tipps.")
    return _trage_ein(_oeffentlich(projekt, nummer), ordner.name)
