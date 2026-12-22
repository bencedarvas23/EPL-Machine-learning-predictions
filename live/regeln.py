"""Die festen Regeln der Live-Prognosen (README_Live-Prognosen.md).

H, K und r stehen nicht hier. Sie kommen aus der Festlegung der Studie.
"""
from pathlib import Path

import pandas as pd

WURZEL = Path(__file__).resolve().parent.parent
TIPPS = WURZEL / "tipps"                    # veröffentlichte Tippdateien, werden nie überschrieben
VORSCHAU = WURZEL / "vorschau"              # Vorschau ohne Wertung, wird jedes Mal ersetzt
MODELLE = WURZEL / "live" / "modelle"
KORREKTUREN = WURZEL / "live" / "korrekturen.csv"

SAISON = 2026                               # 2026/27
VERSION = "elo-2026-27-v1"
LONDON = "Europe/London"

# Abschnitt 4: Zeitplan
VEROEFFENTLICHUNG_AB = pd.Timedelta(hours=9)      # nach dem Stichtag um 00:00 Uhr
FRIST_VOR_ANPFIFF = pd.Timedelta(hours=1)         # vor dem ersten Spiel des Zeitraums

# Abschnitt 3: Datenquelle
QUELLE = "https://raw.githubusercontent.com/olbauday/FPL-Core-Insights/main/data/2026-2027"
SPIELRUNDEN = range(1, 39)

# Vereinsnummer der Quelle -> Name in den Trainingsdaten
VEREINE = {
    1: "Man United", 2: "Leeds", 3: "Arsenal", 4: "Newcastle", 6: "Tottenham",
    7: "Aston Villa", 8: "Chelsea", 9: "Coventry", 11: "Everton", 14: "Liverpool",
    17: "Nott'm Forest", 31: "Crystal Palace", 36: "Brighton", 40: "Ipswich", 43: "Man City",
    54: "Fulham", 56: "Sunderland", 88: "Hull", 91: "Bournemouth", 94: "Brentford",
}
AUFSTEIGER = {"Coventry", "Hull", "Ipswich"}


def zeitraum_ende(stichtag):
    """Beginn des nächsten Zeitraums: Dienstag -> Freitag, Freitag -> Dienstag."""
    return stichtag + pd.DateOffset(days=3 if stichtag.dayofweek == 1 else 4)
