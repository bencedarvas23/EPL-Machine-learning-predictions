"""Das fest trainierte Modell (Abschnitt 1).

Gewichte und Einstellungen einer Modellversion stehen in live/modelle/<version>.json.
Die Datei entsteht einmal vor dem ersten Live-Tipp und wird danach nie überschrieben.
"""
import json

import numpy as np

from epl import modelle, nachweis, plan
from epl.elo import elo_differenzen

from . import regeln


def trainiere(historie, H, K, r, erste_saison=plan.ERSTE_TRAININGSSAISON):
    """Regression auf allen Saisons der Historie ab 2001/02."""
    x = elo_differenzen(historie, H, K, r)
    dabei = (historie["saison"] >= erste_saison).to_numpy()
    y = historie["ausgang"].to_numpy()[dabei]
    skala, regression = (s for _, s in modelle.trainiere(x[dabei], y).steps)
    return {"H": H, "K": K, "r": r,
            "training": {"von": plan.saisonname(erste_saison), "spiele": int(dabei.sum()),
                         "bis": plan.saisonname(int(historie["saison"].max()))},
            "mittelwert": float(skala.mean_[0]), "streuung": float(skala.scale_[0]),
            "grundwerte": regression.intercept_.tolist(), "gewichte": regression.coef_[:, 0].tolist(),
            "liga_haeufigkeiten": (np.bincount(y, minlength=3) / len(y)).tolist()}


def wahrscheinlichkeiten(modell, x):
    """Softmax über die drei Werte. Spalten: Heimsieg, Unentschieden, Auswärtssieg."""
    skaliert = (np.asarray(x, dtype=float) - modell["mittelwert"]) / modell["streuung"]
    z = np.add(modell["grundwerte"], np.outer(skaliert, modell["gewichte"]))
    e = np.exp(z - z.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


def datei(version=regeln.VERSION):
    return regeln.MODELLE / f"{version}.json"


def lege_fest(historie):
    """Trainiert die Modellversion und speichert sie, falls es sie noch nicht gibt."""
    if datei().exists():
        raise SystemExit(f"{datei().name} besteht bereits und wird nicht überschrieben.")
    fest = nachweis.gepruefte_festlegung()
    if fest["modell_fuer_live"] != "Elo":
        raise SystemExit("Die Studie hat ein anderes Modell gewählt.")
    modell = {"version": regeln.VERSION, "saison": plan.saisonname(regeln.SAISON),
              **trainiere(historie, fest["H"], fest["K"], fest["r"]),
              "kennung_festlegung": fest["kennung"], "stand_studie": fest["stand"]}
    modell |= {"kennung": nachweis.kennung(modell)}
    datei().write_text(json.dumps(modell, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return modell


def lade():
    """Lädt die Modellversion und prüft sie gegen die Festlegung der Studie."""
    if not datei().exists():
        raise SystemExit("Es gibt noch kein Modell. Zuerst ausführen: python tippliste.py modell")
    modell = json.loads(datei().read_text(encoding="utf-8"))
    fest = nachweis.gepruefte_festlegung()
    if modell["kennung"] != nachweis.kennung(modell):
        raise SystemExit(f"{datei().name} wurde nachträglich verändert.")
    if modell["kennung_festlegung"] != fest["kennung"] or any(modell[p] != fest[p] for p in ("H", "K", "r")):
        raise SystemExit("Das Modell gehört zu einer anderen Festlegung der Studie.")
    return modell
