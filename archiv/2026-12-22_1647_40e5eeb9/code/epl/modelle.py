"""Wahrscheinlichkeiten schätzen (Abschnitte 1 und 5 im README)."""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import plan


def neue_regression():
    """Standardisieren, dann multinomiale logistische Regression mit L2-Strafe.

    scikit-learn nennt den Kehrwert von C seit Version 1.10 `alpha`. Die strenge
    Toleranz sorgt dafür, dass sehr ähnliche Kombinationen sauber verglichen werden.
    """
    return make_pipeline(StandardScaler(),
                         LogisticRegression(alpha=1 / plan.C, solver="lbfgs", tol=1e-8, max_iter=2000))


def trainiere(X, y):
    modell = neue_regression().fit(X, y)
    if list(modell.classes_) != [0, 1, 2]:
        raise ValueError("Im Training fehlen Ausgänge.")
    return modell


def prognosen_je_saison(spiele, X, saisons):
    """Für jede Saison neu trainieren und alle ihre Spiele vorhersagen.

    Trainiert wird ausschliesslich mit Saisons ab 2001/02, die vor der
    vorhergesagten Saison liegen. Die Zeilen von X enthalten bereits nur den
    Informationsstand am jeweiligen Stichtag.
    """
    X = np.asarray(X, dtype=float)
    X = X[:, None] if X.ndim == 1 else X
    y, jahr = spiele["ausgang"].to_numpy(), spiele["saison"].to_numpy()
    P = np.full((len(spiele), 3), np.nan)
    for s in saisons:
        training = (jahr >= plan.ERSTE_TRAININGSSAISON) & (jahr < s)
        P[jahr == s] = trainiere(X[training], y[training]).predict_proba(X[jahr == s])
    return P[np.isin(jahr, saisons)]


def gleichverteilung(spiele, saisons):
    return np.full((spiele["saison"].isin(saisons).sum(), 3), 1 / 3)


def liga_haeufigkeiten(spiele, saisons):
    """Anteile der drei Ausgänge in denselben Trainingssaisons."""
    y, jahr = spiele["ausgang"].to_numpy(), spiele["saison"].to_numpy()
    P = np.full((len(spiele), 3), np.nan)
    for s in saisons:
        training = (jahr >= plan.ERSTE_TRAININGSSAISON) & (jahr < s)
        P[jahr == s] = np.bincount(y[training], minlength=3) / training.sum()
    return P[np.isin(jahr, saisons)]
