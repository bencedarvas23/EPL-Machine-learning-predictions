"""Kennzahlen für Wahrscheinlichkeitsprognosen (Abschnitte 6 und 9 im README)."""
import numpy as np
import pandas as pd

from . import plan


def fehler_je_spiel(P, y):
    """-ln der Wahrscheinlichkeit, die das Modell dem echten Ausgang gab."""
    return -np.log(P[np.arange(len(y)), y])


def log_loss(P, y):
    return fehler_je_spiel(P, y).mean()


def brier(P, y):
    """Quadrierte Abweichungen über die drei Ausgänge addiert, dann gemittelt."""
    return ((P - np.eye(3)[y]) ** 2).sum(axis=1).mean()


def tippgewichte(P):
    """1 für den wahrscheinlichsten Ausgang; bei Gleichstand wird der Tipp geteilt."""
    spitze = np.isclose(P, P.max(axis=1, keepdims=True), rtol=0, atol=1e-12)
    return spitze / spitze.sum(axis=1, keepdims=True)


def trefferquote(P, y):
    return tippgewichte(P)[np.arange(len(y)), y].mean()


def konfusionsmatrix(P, y):
    """Zeilen: tatsächlicher Ausgang. Spalten: getippter Ausgang."""
    G = tippgewichte(P)
    return pd.DataFrame([G[y == a].sum(axis=0) for a in range(3)],
                        index=plan.AUSGAENGE, columns=plan.AUSGAENGE)


def kalibrierung(P, y):
    """Prognose und Wirklichkeit in Zehn-Prozentpunkt-Gruppen, je Ausgang getrennt."""
    zeilen = []
    for a, name in enumerate(plan.AUSGAENGE):
        gruppe = np.minimum((P[:, a] * 10).astype(int), 9)
        for g in np.unique(gruppe):
            m = gruppe == g
            zeilen.append({"ausgang": name, "gruppe": f"{g * 10} bis {g * 10 + 10} %",
                           "spiele": int(m.sum()), "prognose": P[m, a].mean(),
                           "beobachtet": (y[m] == a).mean()})
    return pd.DataFrame(zeilen)
