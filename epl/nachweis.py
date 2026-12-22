"""Nachweis, welche Methode, Daten und Entscheidung hinter einem Ergebnis stehen.

Der Stand ist ein Fingerabdruck von Code und Daten. Die Kennung ist ein Fingerabdruck
einer gespeicherten Entscheidung. Beide decken versehentliche Änderungen und veraltete
Dateien auf. Sie schützen nicht vor jemandem, der Datei und Kennung gemeinsam fälscht,
und die Zeitstempel stammen nur von der Uhr des eigenen Rechners. Wer die Reihenfolge
nach aussen belegen will, veröffentlicht die Festlegung vor dem Test, zum Beispiel als
Commit auf GitHub.
"""
import hashlib
import json
import shutil
from datetime import datetime, timezone

import pandas as pd

from . import plan

METHODE = ["plan", "daten", "elo", "merkmale", "modelle", "bewertung", "bootstrap", "nachweis"]
WAHL, RANGLISTE = "1_parameterwahl.json", "1_parameterwahl_alle.csv"
FESTLEGUNG, PROTOKOLL = "2_festlegung.json", "3_testprotokoll.json"
# Diese Angaben gehören nicht zum Inhalt der Entscheidung.
NICHT_IN_KENNUNG = {"kennung", "festgelegt_am", "rangliste_sha256"}


class NachweisFehler(SystemExit):
    """Beendet das Programm mit einer verständlichen Meldung."""


def jetzt():
    """Zeitpunkt auf die Millisekunde genau, denn zwischen den Schritten vergehen oft nur Sekunden."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3] + " UTC"


def _bytes(datei):
    return datei.read_bytes().replace(b"\r\n", b"\n")


def sha256(datei):
    return hashlib.sha256(_bytes(datei)).hexdigest()


def stand(bis_saison=plan.LETZTE_SAISON):
    """Fingerabdruck der Methode und der Daten bis einschliesslich `bis_saison`."""
    dateien = [plan.WURZEL / "studie.py"] + [plan.WURZEL / "epl" / f"{m}.py" for m in METHODE]
    dateien += [plan.DATEN / f"season-{j % 100:02d}{(j + 1) % 100:02d}.csv"
                for j in range(plan.ERSTE_SAISON, bis_saison + 1)]
    h = hashlib.sha256()
    for datei in dateien:
        h.update(datei.name.encode() + _bytes(datei))
    return h.hexdigest()


def kennung(inhalt):
    """Fingerabdruck einer Entscheidung.

    Kommazahlen zählen auf acht Stellen genau. So ergibt dieselbe Rechnung auch auf
    einem anderen Rechner dieselbe Kennung.
    """
    def runde(x):
        if isinstance(x, dict):
            return {k: runde(v) for k, v in x.items() if k not in NICHT_IN_KENNUNG}
        if isinstance(x, list):
            return [runde(v) for v in x]
        return round(x, 8) if isinstance(x, float) else x
    text = json.dumps(runde(inhalt), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()


def lies(name, schritt, ordner=None):
    datei = (ordner or plan.ERGEBNISSE) / name
    if not datei.exists():
        raise NachweisFehler(f"{name} fehlt. Zuerst ausführen: python studie.py {schritt}")
    return json.loads(datei.read_text(encoding="utf-8"))


def _verlange(bedingung, meldung, schritt):
    if not bedingung:
        raise NachweisFehler(f"{meldung} Zuerst ausführen: python studie.py {schritt}")


def gepruefte_wahl():
    """Parameterwahl laden: Stand aktuell, Datei unverändert, Werte gleich Rang 1."""
    schritt = "parameterwahl"
    wahl = lies(WAHL, schritt)
    _verlange(wahl.get("stand") == stand(max(plan.SAISONS_PARAMETERWAHL)),
              "Methode oder Daten haben sich seit der Parameterwahl geändert.", schritt)
    _verlange(wahl.get("kennung") == kennung(wahl), f"{WAHL} wurde nachträglich verändert.", schritt)
    rangliste = plan.ERGEBNISSE / RANGLISTE
    _verlange(rangliste.exists() and sha256(rangliste) == wahl["rangliste_sha256"],
              f"{RANGLISTE} fehlt oder wurde nachträglich verändert.", schritt)
    erster = pd.read_csv(rangliste, float_precision="round_trip").sort_values(
        ["log_loss", "K", "H", "r"]).iloc[0]
    _verlange(all(erster[p] == wahl[p] for p in ("H", "K", "r")),
              "Die gewählten Werte stehen nicht auf Rang 1 der Rangliste.", schritt)
    return wahl


def gepruefte_festlegung():
    """Festlegung laden: Stand aktuell, Datei unverändert, passend zur Parameterwahl."""
    wahl, schritt = gepruefte_wahl(), "vergleich"
    fest = lies(FESTLEGUNG, schritt)
    _verlange(fest.get("stand") == stand(),
              "Methode oder Daten haben sich seit der Festlegung geändert.", schritt)
    _verlange(fest.get("kennung") == kennung(fest), f"{FESTLEGUNG} wurde nachträglich verändert.", schritt)
    _verlange(fest["kennung_parameterwahl"] == wahl["kennung"],
              "Die Festlegung gehört zu einer anderen Parameterwahl.", schritt)
    return fest


def geprueftes_protokoll():
    """Testprotokoll laden und prüfen, dass es zur aktuellen Festlegung gehört."""
    fest = gepruefte_festlegung()
    protokoll = lies(PROTOKOLL, "test")
    _verlange(all(protokoll.get(p) == fest[k] for p, k in
                  (("kennung_festlegung", "kennung"), ("festgelegt_am", "festgelegt_am"))),
              "Der Abschlusstest gehört zu einer anderen Festlegung.", "test")
    return protokoll


def fruehere_testlaeufe():
    """Alle archivierten Testläufe, der älteste zuerst."""
    laeufe = []
    for datei in plan.ARCHIV.glob(f"*/ergebnisse/{PROTOKOLL}"):
        p = json.loads(datei.read_text(encoding="utf-8"))
        laeufe.append({"ordner": datei.parent.parent.name, "festgelegt_am": p["festgelegt_am"],
                       "zuerst_ausgewertet_am": p["zuerst_ausgewertet_am"]})
    return sorted(laeufe, key=lambda x: (x["zuerst_ausgewertet_am"], x["ordner"]))


def archiviere_testlauf():
    """Kopiert einen abgeschlossenen Testlauf ins Archiv, bevor ihn ein neuer ersetzt."""
    if not (plan.ERGEBNISSE / PROTOKOLL).exists():
        return
    p = lies(PROTOKOLL, "test")
    marke = (p.get("kennung_festlegung") or p["pruefsumme"])[:8]
    zeit = p["festgelegt_am"].removesuffix(" UTC").replace(" ", "_").replace(":", "").replace(".", "")
    ziel = plan.ARCHIV / f"{zeit}_{marke}"
    if not ziel.exists():
        shutil.copytree(plan.ERGEBNISSE, ziel / "ergebnisse")
        if plan.BERICHT.exists():
            shutil.copy2(plan.BERICHT, ziel / plan.BERICHT.name)
        dateien = sorted(d for d in ziel.rglob("*") if d.suffix in (".csv", ".json", ".md"))
        (ziel / "SHA256SUMS").write_text(
            "".join(f"{sha256(d)}  {d.relative_to(ziel).as_posix()}\n" for d in dateien), encoding="utf-8")
        print(f"Früherer Testlauf aufbewahrt: archiv/{ziel.name}")
    for datei in [*plan.ERGEBNISSE.glob("2_*"), *plan.ERGEBNISSE.glob("3_*")]:
        datei.unlink()


def archiviere_bei_neuem_stand():
    """Ein Testlauf mit anderer Methode oder anderen Daten wird nie überschrieben."""
    if (plan.ERGEBNISSE / PROTOKOLL).exists():
        fest = plan.ERGEBNISSE / FESTLEGUNG
        alt = json.loads(fest.read_text(encoding="utf-8")).get("stand") if fest.exists() else None
        if alt != stand():
            archiviere_testlauf()
