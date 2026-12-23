"""Automatischer Ablauf auf GitHub (README_Live-Prognosen.md, Stufe 2).

    python automatik.py                  Tipps veröffentlichen, falls fällig, und Website-Daten erneuern
    python automatik.py --nur-website    nur die Daten der Website erneuern, nichts veröffentlichen

GitHub startet dieses Programm mehrmals pro Stunde (.github/workflows/live.yml). Vor dem ersten
Tipp veröffentlicht es einmalig die Regeln und das Modell. Ist nichts zu tun, ändert ein
Lauf nichts.
"""
import os
import sys

import pandas as pd

from epl.daten import lade_spiele
from live import auswertung, modell as m, quelle, rating, regeln, tipps, veroeffentlichen, website

STAND = regeln.WURZEL / "stand" / "spieldaten.csv"
KURZ_VOR_FRIST = pd.Timedelta(hours=3)


def hole_spiele(jetzt):
    """Aktuelle Spieldaten oder, bei einem Fehler, der letzte gute Stand mit Warnung."""
    alt = tipps.lies_spieldaten(STAND) if STAND.exists() else None
    try:
        spiele = quelle.hole()
        quelle.pruefe_zeit(spiele, jetzt)
        hinweise = quelle.vergleiche(alt, spiele) if alt is not None else []
    except quelle.DatenFehler as fehler:
        if alt is None:
            raise
        return alt, [], str(fehler)
    STAND.parent.mkdir(exist_ok=True)
    STAND.write_bytes(tipps.als_csv(spiele))
    return spiele, hinweise, None


def tippe(spiele, hinweise, modell, start, jetzt, projekt, commit):
    """Veröffentlicht die Tipps des laufenden Zeitraums, falls sie fällig sind.

    Liefert eine Warnung für die Website oder None.
    """
    tag = tipps.stichtag(jetzt)
    runde = tipps.im_zeitraum(spiele, tag)
    if runde.empty or f"{tag:%Y-%m-%d}" in set(auswertung.lies_verzeichnis()["stichtag"]):
        return None
    frist = tipps.frist(runde)
    if not tag + regeln.VEROEFFENTLICHUNG_AB <= jetzt <= frist:
        return None
    fehlend = tipps.berechne(spiele, tag, modell, start)[2]
    if fehlend and frist - jetzt > KURZ_VOR_FRIST:
        return "Es fehlen noch Ergebnisse: " + ", ".join(fehlend) + ". Die Tipps erscheinen, sobald sie vorliegen."
    veroeffentlichen.veroeffentliche_regeln(projekt, commit)
    ordner = tipps.speichere(spiele, tag, modell, start, jetzt, hinweise)[0]
    zeile = veroeffentlichen.veroeffentliche(projekt, commit, ordner, frist)
    print("Veröffentlicht:", zeile["adresse"], zeile["veroeffentlicht_am"])
    return None


def main(argumente):
    if set(argumente) - {"--nur-website"}:
        raise SystemExit(__doc__)
    jetzt = pd.Timestamp.now(tz=regeln.LONDON)
    projekt = os.environ.get("GITHUB_REPOSITORY")       # fehlt auf dem eigenen Rechner
    modell = m.lade()
    start = rating.saisonstart(lade_spiele(), regeln.VEREINE.values(), modell["H"], modell["K"], modell["r"])
    spiele, hinweise, warnung = hole_spiele(jetzt)
    for h in hinweise:
        print("Geändertes Ergebnis:", h)
    if warnung:
        print(f"::warning::{warnung}")
        warnung = "Die Spieldaten konnten nicht erneuert werden. Neue Tipps erscheinen erst, wenn die Prüfung wieder gelingt."
    elif projekt and "--nur-website" not in argumente:
        veroeffentlichen.gleiche_ab(projekt)
        warnung = tippe(spiele, hinweise, modell, start, jetzt, projekt, os.environ["LIVE_COMMIT"])
    geaendert = website.schreibe(spiele, modell, start, jetzt, warnung)
    print("Website-Daten:", "erneuert" if geaendert else "unverändert")


if __name__ == "__main__":
    main(sys.argv[1:])
