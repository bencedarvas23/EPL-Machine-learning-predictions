"""Der Versuchsplan in Zahlen.

Alle Festlegungen aus dem README stehen an dieser einen Stelle. Der übrige Code
liest sie nur. Eine Saison wird mit ihrem Startjahr bezeichnet: 2014 = 2014/15.
"""
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
DATEN = WURZEL / "daten" / "premier-league"
ERGEBNISSE = WURZEL / "ergebnisse"
ARCHIV = WURZEL / "archiv"             # frühere Testläufe, werden nie verändert
BERICHT = WURZEL / "ERGEBNISSE.md"

# Zeitaufteilung (Abschnitt 7)
ERSTE_SAISON = 2000               # baut nur Ratings und Formwerte auf
ERSTE_TRAININGSSAISON = 2001
SAISONS_PARAMETERWAHL = [2014, 2015, 2016, 2017, 2018]
SAISONS_VERGLEICH = [2019, 2020, 2021, 2022, 2023]
SAISONS_TEST = [2024, 2025]
LETZTE_SAISON = 2025
NEUSTART_2020 = "2020-06-17"      # erster Spieltag nach der Corona-Pause

# Elo (Abschnitt 3)
STARTRATING = 1500.0
ELO_BASIS, ELO_ABSTAND = 10.0, 400.0

# Suchbereich für H, K und r (Abschnitt 7 A)
WERTE_H = list(range(0, 121, 5))
WERTE_K = list(range(5, 51, 5))
WERTE_R = [0.0, 0.25, 0.5, 0.75, 1.0]
BISHERIGE_EINSTELLUNG = (60, 20, 0.75)
K_VARIANTEN = [10, 20, 30]        # Abschnitt 7 D

# Zeitfenster der Merkmale (Abschnitt 4)
FENSTER_FORM = 5
FENSTER_TORE = 10
FENSTER_ORT = 5

# Regression (Abschnitt 5): L2-Regularisierung mit C = 1
C = 1.0

# Block-Bootstrap (Abschnitt 8)
WIEDERHOLUNGEN = 10_000
STARTWERT = 42
BLOCKLAENGE = 3
BLOCKLAENGEN_ZUR_PRUEFUNG = [2, 5]

# Entscheidungsregel (Abschnitt 8)
REGEL = "Elo + Form nur, wenn das 95-%-Intervall vollständig unter null liegt, sonst Elo."

AUSGAENGE = ["Heimsieg", "Unentschieden", "Auswärtssieg"]   # Codes 0, 1, 2


def saisonname(jahr):
    """2014 -> '2014/15'"""
    return f"{jahr}/{(jahr + 1) % 100:02d}"


def alle_blocklaengen():
    """Zuerst die Hauptlänge, dann die Kontrollwerte, jede Länge einmal."""
    return list(dict.fromkeys([BLOCKLAENGE, *BLOCKLAENGEN_ZUR_PRUEFUNG]))
