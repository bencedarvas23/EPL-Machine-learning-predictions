"""Grafiken für den Bericht. Liest nur gespeicherte Ergebnisse, rechnet nichts Neues."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter, MultipleLocator

from . import plan

BLAU, ORANGE, GRAU = "#257de0", "#f47230", "#8a8a8a"
TEXT, NEBENTEXT, LINIE = "#191919", "#666666", "#e6e6e6"
FARBEN = {"Elo": BLAU, "Elo + Form": ORANGE}

plt.rcParams.update({
    "font.size": 11, "text.color": TEXT, "axes.labelcolor": NEBENTEXT, "xtick.color": NEBENTEXT,
    "ytick.color": NEBENTEXT, "axes.edgecolor": LINIE, "axes.grid": True, "grid.color": LINIE,
    "grid.linewidth": 0.8, "axes.axisbelow": True, "axes.spines.top": False,
    "axes.spines.right": False, "axes.titlesize": 12, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "axes.titlecolor": TEXT, "xtick.major.size": 0,
    "ytick.major.size": 0})


def komma(stellen, plus=False):
    def f(x, _=None):
        x = 0.0 if abs(x) < 10 ** -(stellen + 2) else x
        text = f"{x:+.{stellen}f}" if plus and x else f"{x:.{stellen}f}"
        return text.replace(".", ",").replace("-", "−")
    return f


def _speichere(fig, name):
    ordner = plan.ERGEBNISSE / "grafiken"
    ordner.mkdir(parents=True, exist_ok=True)
    fig.savefig(ordner / name, dpi=160, facecolor="white", bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)


def parameter(gitter, wahl):
    """Bester erreichbarer Fehler für jeden einzelnen Wert von H, K und r."""
    fig, achsen = plt.subplots(1, 3, figsize=(10.5, 3.4), sharey=True, layout="constrained")
    titel = {"H": "Heimbonus H", "K": "Anpassungsfaktor K", "r": "Ratingübernahme r"}
    for ax, p in zip(achsen, titel):
        kurve = gitter.groupby(p)["log_loss"].min()
        ax.plot(kurve.index, kurve, color=BLAU, lw=2, solid_capstyle="round")
        ax.plot(wahl[p], kurve[wahl[p]], "o", ms=11, color=BLAU, mec="white", mew=2, zorder=3)
        wert = f"{wahl[p] * 100:.0f} %" if p == "r" else f"{wahl[p]}"
        ax.set_title(f"{titel[p]}, gewählt: {wert}")
        ax.grid(axis="x", visible=False)
        ax.yaxis.set_major_formatter(FuncFormatter(komma(3)))
    achsen[0].xaxis.set_major_locator(MultipleLocator(20))
    achsen[2].xaxis.set_major_locator(MultipleLocator(0.25))
    achsen[2].xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x * 100:.0f} %"))
    achsen[0].set_ylabel("Log Loss (kleiner ist besser)")
    _speichere(fig, "parameterwahl.png")


def modelle(phasen):
    """Log Loss aller Modelle, je Phase ein Feld."""
    fig, achsen = plt.subplots(1, len(phasen), figsize=(10.5, 2.9), sharex=True, sharey=True,
                               layout="constrained")
    for ax, (titel, k) in zip(achsen, phasen.items()):
        k = k.set_index("modell")["log_loss"]
        namen = ["Gleichverteilung", "Liga-Häufigkeiten", "Elo", "Elo + Form"]
        for i, n in enumerate(reversed(namen)):
            ax.plot(k[n], i, "o", ms=11, color=FARBEN.get(n, GRAU), mec="white", mew=2, zorder=3)
            ax.annotate(komma(3)(k[n]), (k[n], i), xytext=(0, 9), textcoords="offset points",
                        ha="center", color=TEXT)
        ax.set_yticks(range(4), list(reversed(namen)), color=TEXT)
        ax.set_ylim(-0.5, 3.7)
        ax.set_xlim(0.955, 1.115)
        ax.set_title(titel)
        ax.set_xlabel("Log Loss (weiter links ist besser)")
        ax.xaxis.set_major_formatter(FuncFormatter(komma(2)))
    _speichere(fig, "modelle.png")


def differenzen(phasen):
    """Unterschied Elo + Form minus Elo mit 95-%-Intervall, je Saison und gesamt."""
    zeilen = [(len(d), titel, d) for titel, d in phasen.items()]
    fig, achsen = plt.subplots(len(zeilen), 1, figsize=(9, 5.4), sharex=True, layout="constrained",
                               height_ratios=[n + 0.6 for n, _, _ in zeilen])
    for ax, (n, titel, d) in zip(achsen, zeilen):
        for i, z in enumerate(d.iloc[::-1].itertuples()):
            gesamt = i == 0
            farbe = TEXT if gesamt else GRAU
            ax.plot([z.unten, z.oben], [i, i], color=farbe, lw=3 if gesamt else 2,
                    solid_capstyle="round")
            ax.plot(z.differenz, i, "o", ms=11 if gesamt else 9, color=farbe, mec="white", mew=2, zorder=3)
        ax.axvline(0, color=NEBENTEXT, lw=1.5, ls=(0, (4, 2.7)), zorder=1)
        ax.set_yticks(range(n), d["gruppe"].iloc[::-1], color=TEXT)
        ax.get_yticklabels()[0].set_fontweight("bold")
        ax.set_ylim(-0.6, n - 0.4)
        ax.grid(axis="y", visible=False)
        ax.set_title(titel)
    ax.set_xlim(-0.0125, 0.0125)
    ax.xaxis.set_major_formatter(FuncFormatter(komma(3, plus=True)))
    ax.set_xlabel("◄  Form hilft          Unterschied im Log Loss          Form schadet  ►")
    _speichere(fig, "differenz.png")


def kalibrierung(phasen, modell, mindestens):
    """Prognose gegen Wirklichkeit; auf der Diagonalen wäre das Modell perfekt."""
    fig, achsen = plt.subplots(len(phasen), 3, figsize=(10, 6.6), sharex=True, sharey=True,
                               layout="constrained")
    for reihe, (titel, k) in zip(achsen, phasen.items()):
        for ax, ausgang in zip(reihe, plan.AUSGAENGE):
            g = k[(k["modell"] == modell) & (k["ausgang"] == ausgang) & (k["spiele"] >= mindestens)]
            ax.plot([0, 1], [0, 1], color=NEBENTEXT, lw=1.5, ls=(0, (4, 2.7)), zorder=1)
            ax.scatter(g["prognose"], g["beobachtet"], s=40 + 260 * np.sqrt(g["spiele"] / 1700),
                       color=BLAU, edgecolor="white", linewidth=1.5, zorder=3)
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.set_xticks([0.2, 0.4, 0.6, 0.8])
            ax.set_yticks([0.2, 0.4, 0.6, 0.8])
            for achse in (ax.xaxis, ax.yaxis):
                achse.set_major_formatter(FuncFormatter(lambda x, _: f"{x * 100:.0f} %"))
            ax.set_title(ausgang if ax in achsen[0] else "")
        reihe[0].set_ylabel(f"{titel}\n\ntatsächlich eingetroffen", color=TEXT)
    for ax in achsen[-1]:
        ax.set_xlabel("vorhergesagt")
    _speichere(fig, "kalibrierung.png")
