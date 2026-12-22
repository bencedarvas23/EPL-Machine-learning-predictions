"""Gepaarter Block-Bootstrap (Abschnitt 8 im README).

Statt einzelner Spiele werden ganze Blöcke aufeinanderfolgender Spielwochen gezogen.
Die Ziehungen werden einmal erzeugt und für alle Vergleiche wiederverwendet.
"""
import numpy as np

from . import plan


class Ziehungen:
    """Gezogene Spielwochen für jeden Abschnitt eines Zeitraums."""

    def __init__(self, spiele, blocklaenge=plan.BLOCKLAENGE,
                 wiederholungen=plan.WIEDERHOLUNGEN, startwert=plan.STARTWERT):
        rng = np.random.default_rng(startwert)
        self.abschnitt = spiele["abschnitt"].to_numpy()
        self.woche = np.empty(len(spiele), dtype=int)       # Nummer der Woche im Abschnitt
        self.gezogen = {}
        for name in dict.fromkeys(self.abschnitt):           # zeitliche Reihenfolge
            m = self.abschnitt == name
            wochen, nummer = np.unique(spiele["woche"].to_numpy()[m], return_inverse=True)
            self.woche[m] = nummer
            n = len(wochen)
            bloecke = int(np.ceil(n / blocklaenge))
            start = rng.integers(0, n, size=(wiederholungen, bloecke))
            # Block = Startwoche und die folgenden; am Ende geht es vorne weiter.
            index = (start[:, :, None] + np.arange(blocklaenge)) % n
            index = index.reshape(wiederholungen, -1)[:, :n]
            # Wie oft kommt jede Woche in jeder Wiederholung vor?
            anzahl = np.zeros((wiederholungen, n))
            np.add.at(anzahl, (np.arange(wiederholungen)[:, None], index), 1)
            self.gezogen[name] = anzahl

    def intervall(self, differenz, auswahl=None):
        """95-%-Intervall für die mittlere Differenz der ausgewählten Spiele.

        `auswahl` muss ganze Abschnitte umfassen.
        """
        differenz = np.asarray(differenz, dtype=float)
        auswahl = np.ones(len(differenz), bool) if auswahl is None else np.asarray(auswahl)
        gesamt = 0.0
        for name, anzahl in self.gezogen.items():
            m = self.abschnitt == name
            if not auswahl[m].any():
                continue
            if not auswahl[m].all():
                raise ValueError(f"Abschnitt '{name}' ist nur teilweise ausgewählt.")
            n = anzahl.shape[1]
            summe = np.bincount(self.woche[m], weights=differenz[m], minlength=n)
            spiele = np.bincount(self.woche[m], minlength=n)
            mittel = (anzahl @ summe) / (anzahl @ spiele)
            gesamt = gesamt + mittel * m.sum() / auswahl.sum()
        unten, oben = np.quantile(gesamt, [0.025, 0.975])
        return float(unten), float(oben)
