"""Automatischer Ablauf auf GitHub (README_Live-Prognosen.md, Stufe 2).

    python automatik.py                  Tipps veröffentlichen, falls fällig, und Website-Daten erneuern
    python automatik.py --erste-runde    dasselbe, erlaubt aber auch die allererste Runde
    python automatik.py --nur-website    nur die Daten der Website erneuern, nichts veröffentlichen

GitHub startet dieses Programm stündlich (.github/workflows/live.yml). Solange noch nie
eine Runde veröffentlicht wurde, tippt es nur mit --erste-runde. So beginnt der Betrieb
unter Aufsicht. Ist nichts zu tun, ändert ein Lauf nichts.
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


def tippe(spiele, hinweise, modell, start, jetzt, projekt, commit, erste_runde):
    """Veröffentlicht die Tipps des laufenden Zeitraums, falls sie fällig sind.

    Liefert eine Warnung für die Website oder None.
    """
    tag = tipps.stichtag(jetzt)
    runde = tipps.im_zeitraum(spiele, tag)
    verzeichnis = auswertung.lies_verzeichnis()
    if runde.empty or f"{tag:%Y-%m-%d}" in set(verzeichnis["stichtag"]):
        return None
    frist = tipps.frist(runde)
    if not tag + regeln.VEROEFFENTLICHUNG_AB <= jetzt <= frist:
        return None
    if verzeichnis.empty and not erste_runde:
        print("Die erste Runde wird unter Aufsicht veröffentlicht (--erste-runde).")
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
    if set(argumente) - {"--erste-runde", "--nur-website"}:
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
        warnung = tippe(spiele, hinweise, modell, start, jetzt, projekt, os.environ["LIVE_COMMIT"], "--erste-runde" in argumente)
    geaendert = website.schreibe(spiele, modell, start, jetzt, warnung)
    print("Website-Daten:", "erneuert" if geaendert else "unverändert")
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as ausgabe:
            ausgabe.write(f"geaendert={str(geaendert).lower()}\n")


if __name__ == "__main__":
    main(sys.argv[1:])
