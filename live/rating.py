"""Elo-Ratings bis zum Stichtag nachführen (Abschnitt 2). Die Formeln stammen aus epl/elo.py."""
from epl import plan
from epl.elo import erwartung, startratings


def nachfuehren(ratings, spiele, H, K):
    """Trägt beendete Spiele der Reihe nach ein und liefert neue Ratings."""
    ratings = dict(ratings)
    for s in spiele.itertuples():
        S = 1.0 if s.tore_heim > s.tore_gast else 0.5 if s.tore_heim == s.tore_gast else 0.0
        aenderung = K * (S - erwartung(ratings[s.heim] + H - ratings[s.gast]))
        ratings[s.heim] += aenderung
        ratings[s.gast] -= aenderung
    return ratings


def saisonstart(historie, teams, H, K, r):
    """Ratings zu Beginn der Saison nach `historie`. `teams` sind die Teams der neuen Saison."""
    ratings = None
    for _, saison in historie.groupby("saison", sort=True):
        dabei = set(saison["heim"])
        ratings = startratings(ratings, dabei, r) if ratings else dict.fromkeys(dabei, plan.STARTRATING)
        ratings = nachfuehren(ratings, saison, H, K)
    return startratings(ratings, set(teams), r)
