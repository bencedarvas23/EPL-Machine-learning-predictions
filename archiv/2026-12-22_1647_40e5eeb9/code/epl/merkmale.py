"""Die drei zusätzlichen Merkmale (Abschnitt 4 im README).

Alle Werte sind Heimteam minus Gastteam und beruhen nur auf Spielen vor dem Stichtag.
"""
from collections import defaultdict, deque

import numpy as np
import pandas as pd

from . import plan

FORM_MERKMALE = ["form", "tordifferenz", "ortsform"]
PUNKTE_HEIM = (3, 1, 0)      # Punkte des Heimteams bei Ausgang 0, 1, 2
PUNKTE_GAST = (0, 1, 3)


def _serie(laenge):
    return defaultdict(lambda: deque(maxlen=laenge))


def _summe(werte, laenge, ligamittel):
    """Summe über das Zeitfenster; fehlende Spiele zählen mit dem Ligamittel."""
    return sum(werte) + (laenge - len(werte)) * ligamittel


def form_merkmale(spiele):
    """Eine Zeile pro Spiel: drei Merkmale und die Zahl der vorhandenen Spiele."""
    zeilen = {}
    punkte = _serie(plan.FENSTER_FORM)
    tore = _serie(plan.FENSTER_TORE)
    zuhause = _serie(plan.FENSTER_ORT)
    auswaerts = _serie(plan.FENSTER_ORT)
    vorsaison = None

    for _, saison in spiele.groupby("saison", sort=True):
        teams = set(saison["heim"])
        if vorsaison is None:
            # 2000/01 baut nur die Serien auf und wird nie zum Training verwendet.
            mittel_heim = mittel_gast = mittel_alle = np.nan
        else:
            mittel_heim = vorsaison["ausgang"].map(lambda a: PUNKTE_HEIM[a]).mean()
            mittel_gast = vorsaison["ausgang"].map(lambda a: PUNKTE_GAST[a]).mean()
            mittel_alle = (mittel_heim + mittel_gast) / 2
            for team in teams - set(vorsaison["heim"]):      # Aufsteiger beginnen neu
                for serie in (punkte, tore, zuhause, auswaerts):
                    serie.pop(team, None)

        for _, zeitraum in saison.groupby("stichtag", sort=True):
            for i, h, g in zip(zeitraum.index, zeitraum["heim"], zeitraum["gast"]):
                zeilen[i] = {
                    "form": _summe(punkte[h], plan.FENSTER_FORM, mittel_alle)
                            - _summe(punkte[g], plan.FENSTER_FORM, mittel_alle),
                    # Das Ligamittel der Tordifferenz ist immer 0.
                    "tordifferenz": (sum(tore[h]) - sum(tore[g])) / plan.FENSTER_TORE,
                    "ortsform": (_summe(zuhause[h], plan.FENSTER_ORT, mittel_heim)
                                 - _summe(auswaerts[g], plan.FENSTER_ORT, mittel_gast))
                                / plan.FENSTER_ORT,
                    "n_form_heim": len(punkte[h]), "n_form_gast": len(punkte[g]),
                    "n_tore_heim": len(tore[h]), "n_tore_gast": len(tore[g]),
                    "n_ort_heim": len(zuhause[h]), "n_ort_gast": len(auswaerts[g]),
                }
            for h, g, th, tg, a in zip(zeitraum["heim"], zeitraum["gast"], zeitraum["tore_heim"],
                                       zeitraum["tore_gast"], zeitraum["ausgang"]):
                punkte[h].append(PUNKTE_HEIM[a])
                punkte[g].append(PUNKTE_GAST[a])
                zuhause[h].append(PUNKTE_HEIM[a])
                auswaerts[g].append(PUNKTE_GAST[a])
                tore[h].append(th - tg)
                tore[g].append(tg - th)
        vorsaison = saison
    return pd.DataFrame.from_dict(zeilen, orient="index").sort_index()
