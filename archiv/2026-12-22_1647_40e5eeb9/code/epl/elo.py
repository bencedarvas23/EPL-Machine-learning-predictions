"""Teamstärke mit Elo (Abschnitt 3 im README).

Die Funktion rechnet viele Kombinationen von H, K und r gleichzeitig: Jedes Team
hat nicht eine Zahl als Rating, sondern eine Liste mit einem Rating pro Kombination.
"""
import numpy as np

from . import plan


def erwartung(d):
    """Erwartung E für das Heimteam bei einem Vorsprung von d Punkten."""
    return 1.0 / (1.0 + plan.ELO_BASIS ** (-np.asarray(d, dtype=float) / plan.ELO_ABSTAND))


def startratings(schluss, teams_neu, r):
    """Ratings zu Saisonbeginn aus den Schlussratings der Vorsaison."""
    mittel = np.mean(list(schluss.values()), axis=0)
    absteiger = [t for t in schluss if t not in teams_neu]
    aufsteiger_rating = np.mean([schluss[t] for t in absteiger], axis=0)
    return {t: mittel + r * (schluss[t] - mittel) if t in schluss else aufsteiger_rating.copy()
            for t in sorted(teams_neu)}


def elo_differenzen(spiele, H, K, r):
    """Ratingdifferenz Heim minus Gast für jedes Spiel, Stand am Stichtag.

    H, K, r dürfen einzelne Zahlen oder gleich lange Listen sein.
    Ergebnis: Tabelle mit einer Zeile pro Spiel und einer Spalte pro Kombination.
    `spiele` muss nach Datum sortiert sein.
    """
    H, K, r = (np.atleast_1d(np.asarray(x, dtype=float)) for x in (H, K, r))
    H, K, r = np.broadcast_arrays(H, K, r)
    differenzen = np.empty((len(spiele), len(H)))
    ratings = {}

    for _, saison in spiele.groupby("saison", sort=True):
        teams = set(saison["heim"]) | set(saison["gast"])
        if ratings:
            ratings = startratings(ratings, teams, r)
        else:
            ratings = {t: np.full(len(H), plan.STARTRATING) for t in sorted(teams)}

        for _, zeitraum in saison.groupby("stichtag", sort=True):
            # 1. Zuerst alle Prognosen des Zeitraums mit demselben Stand festhalten.
            for i, heim, gast in zip(zeitraum.index, zeitraum["heim"], zeitraum["gast"]):
                differenzen[i] = ratings[heim] - ratings[gast]
            # 2. Danach die Ergebnisse in der tatsächlichen Reihenfolge eintragen.
            for heim, gast, ausgang in zip(zeitraum["heim"], zeitraum["gast"], zeitraum["ausgang"]):
                S = (1.0, 0.5, 0.0)[ausgang]
                E = erwartung(ratings[heim] + H - ratings[gast])
                aenderung = K * (S - E)
                ratings[heim] = ratings[heim] + aenderung
                ratings[gast] = ratings[gast] - aenderung
    return differenzen
