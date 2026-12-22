"""Tippliste für die nächsten Premier-League-Spiele (README_Live-Prognosen.md, Stufe 1).

    python tippliste.py vorschau     Vorschau auf den nächsten Zeitraum, ohne Wertung
    python tippliste.py              Live-Tipps für den laufenden Zeitraum schreiben
    python tippliste.py --unvollstaendig
                                     dasselbe kurz vor der Frist, obwohl Ergebnisse fehlen
    python tippliste.py modell       Modellversion einmalig trainieren und festhalten

Live-Tipps entstehen nur ab 09:00 Uhr am Stichtag und bis eine Stunde vor dem ersten
Anpfiff (Londoner Zeit). Bestehende Tipps werden nie überschrieben. Das Programm schreibt
nur Dateien. Gültig wird ein Tipp erst mit der Veröffentlichung.
"""
import sys

import pandas as pd

from epl.daten import lade_spiele
from live import anzeige, modell as m, quelle, rating, regeln, tipps


def vorbereitung(jetzt):
    modell, historie = m.lade(), lade_spiele()
    start = rating.saisonstart(historie, regeln.VEREINE.values(), modell["H"], modell["K"], modell["r"])
    spiele = quelle.hole()
    quelle.pruefe_zeit(spiele, jetzt)
    vorher = tipps.letzter_datenstand()
    hinweise = quelle.vergleiche(vorher, spiele) if vorher is not None else []
    for h in hinweise:
        print("Geändertes Ergebnis:", h)
    return modell, start, spiele, hinweise


def vorschau(jetzt):
    modell, start, spiele, _ = vorbereitung(jetzt)
    kommend = spiele[spiele["anpfiff"] > jetzt]
    if kommend.empty:
        raise SystemExit("Es stehen keine Spiele mehr an.")
    tag = tipps.stichtag(kommend["anpfiff"].min())
    liste, tabelle, _ = tipps.speichere_vorschau(spiele, tag, modell, start, jetzt)
    print(f"Vorschau zum Stichtag {anzeige.zeit(tag)} Uhr (kein Live-Tipp)\n")
    print(anzeige.tipptabelle(liste), "\n\n" + anzeige.rangtabelle(tabelle), "\n\nGespeichert in vorschau/")


def live(jetzt, unvollstaendig=False):
    tag = tipps.stichtag(jetzt)
    if jetzt < tag + regeln.VEROEFFENTLICHUNG_AB:
        raise SystemExit("Live-Tipps entstehen erst ab 09:00 Uhr Londoner Zeit.")
    if (regeln.TIPPS / f"{tag:%Y-%m-%d}").exists():
        raise SystemExit(f"Für den {tag:%d.%m.%Y} gibt es bereits Tipps. Sie bleiben unverändert.")
    modell, start, spiele, hinweise = vorbereitung(jetzt)
    runde = tipps.im_zeitraum(spiele, tag)
    if runde.empty:
        print(f"Im Zeitraum ab {anzeige.zeit(tag)} Uhr gibt es keine Spiele.")
        return
    if jetzt > tipps.frist(runde):
        raise SystemExit(f"Die Frist ist am {anzeige.zeit(tipps.frist(runde))} Uhr abgelaufen. Es gibt keine Live-Tipps.")
    fehlend = tipps.berechne(spiele, tag, modell, start)[2]
    if fehlend and not unvollstaendig:
        raise SystemExit("Es fehlen Ergebnisse: " + ", ".join(fehlend) + ". Später erneut versuchen. "
                         "Kurz vor der Frist: python tippliste.py --unvollstaendig")
    ordner, liste = tipps.speichere(spiele, tag, modell, start, jetzt, hinweise)
    print(anzeige.tipptabelle(liste))
    print(f"\nGespeichert in tipps/{ordner.name}/. Veröffentlichen bis {anzeige.zeit(tipps.frist(runde))} Uhr (London).")


def main(argumente):
    jetzt = pd.Timestamp.now(tz=regeln.LONDON)
    if argumente == ["modell"]:
        print("Festgehalten:", m.lege_fest(lade_spiele())["version"])
    elif argumente == ["vorschau"]:
        vorschau(jetzt)
    elif argumente in ([], ["--unvollstaendig"]):
        live(jetzt, bool(argumente))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
