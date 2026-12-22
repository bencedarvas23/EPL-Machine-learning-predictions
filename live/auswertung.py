"""Live-Tipps auswerten (Abschnitt 7)."""
import numpy as np
import pandas as pd

from epl import bewertung, plan
from epl.bootstrap import Ziehungen

from . import regeln, tipps

MIN_WOCHEN = 6          # zwei Blöcke zu drei Spielwochen, darunter gibt es kein Intervall


def lies_verzeichnis():
    """Liste aller Veröffentlichungen mit dem Zeitpunkt von GitHub."""
    datei = regeln.TIPPS / "veroeffentlichungen.csv"
    if not datei.exists():
        return pd.DataFrame(columns=["stichtag", "release", "adresse", "veroeffentlicht_am", "unveraenderlich"])
    return pd.read_csv(datei)


def alle_tipps(verzeichnis):
    """Alle veröffentlichten Tippdateien untereinander."""
    teile = [pd.read_csv(regeln.TIPPS / z.stichtag / "tipps.csv", float_precision="round_trip")
             .assign(veroeffentlicht_am=pd.Timestamp(z.veroeffentlicht_am), adresse=z.adresse)
             for z in verzeichnis.itertuples()]
    return pd.concat(teile, ignore_index=True) if teile else None


def status(liste, spiele):
    """Ordnet jedem Tipp einen Status zu und ergänzt das heutige Wissen über das Spiel.

    gewertet    rechtzeitig, Spiel beendet
    offen       rechtzeitig, Spiel noch nicht beendet
    verschoben  das Spiel fand nicht im getippten Zeitraum statt
    zu spät     nach der Frist veröffentlicht, zählt nicht
    """
    heute = spiele[["heim", "gast", "anpfiff", "tore_heim", "tore_gast", "beendet"]]
    t = liste.drop(columns="anpfiff").merge(heute, on=["heim", "gast"], how="left", validate="many_to_one")
    getippt = pd.to_datetime(t["stichtag"]).dt.tz_localize(regeln.LONDON)
    tatsaechlich = t["anpfiff"].map(tipps.stichtag, na_action="ignore")
    fristen = {tag: tipps.frist(tipps.im_zeitraum(spiele, tag)) for tag in getippt.unique()}
    zu_spaet = t["veroeffentlicht_am"] > getippt.map(fristen)
    t["status"] = np.select([tatsaechlich != getippt, zu_spaet, t["beendet"].astype(bool)],
                            ["verschoben", "zu spät", "gewertet"], "offen")
    diff = t["tore_heim"] - t["tore_gast"]
    t["ausgang"] = np.select([diff > 0, diff == 0], [0, 1], 2)
    return t.sort_values(["anpfiff", "heim"], kind="stable").reset_index(drop=True)


def ohne_tipp(t, spiele, jetzt):
    """Spiele seit dem Live-Start, die ohne rechtzeitigen Tipp begonnen haben."""
    beginn = pd.Timestamp(t["stichtag"].min(), tz=regeln.LONDON)
    begonnen = spiele[(spiele["anpfiff"] >= beginn) & (spiele["anpfiff"] <= jetzt)]
    gueltig = t[t["status"].isin(["gewertet", "offen"])][["heim", "gast"]].assign(gueltig=True)
    fehlt = begonnen.merge(gueltig, on=["heim", "gast"], how="left")
    fehlt = fehlt[fehlt["gueltig"].isna()].copy()
    spaet = set(map(tuple, t.loc[t["status"] == "zu spät", ["heim", "gast"]].to_numpy()))
    fehlt["grund"] = ["Tipp nach der Frist veröffentlicht" if p in spaet else "Kein Tipp für diesen Zeitraum"
                      for p in zip(fehlt["heim"], fehlt["gast"])]
    return fehlt[["anpfiff", "heim", "gast", "grund"]]


def kennzahlen(g, liga):
    """Log Loss, Brier Score und Trefferquote für Modell und Vergleiche."""
    y = g["ausgang"].to_numpy()
    prognosen = {"Elo-Modell": g[tipps.AUSGAENGE].to_numpy(),
                 "Liga-Häufigkeiten": np.tile(liga, (len(g), 1)),
                 "Gleichverteilung": np.full((len(g), 3), 1 / 3)}
    tabelle = [{"name": name, "log_loss": float(bewertung.log_loss(P, y)), "brier": float(bewertung.brier(P, y)),
                "treffer": float(bewertung.trefferquote(P, y))} for name, P in prognosen.items()]
    fehler = {name: bewertung.fehler_je_spiel(P, y) for name, P in prognosen.items()}
    d = fehler["Elo-Modell"] - fehler["Liga-Häufigkeiten"]
    tage = g["anpfiff"].dt.tz_localize(None).dt.normalize()
    wochen = tage - pd.to_timedelta((tage.dt.dayofweek - 1) % 7, unit="D")
    intervall = None
    if wochen.nunique() >= MIN_WOCHEN:
        gezogen = Ziehungen(pd.DataFrame({"abschnitt": plan.saisonname(regeln.SAISON), "woche": wochen}))
        intervall = list(gezogen.intervall(d))
    return {"spiele": len(g), "tabelle": tabelle, "differenz": float(d.mean()), "intervall": intervall}


def bilanz(spiele, modell, jetzt):
    """Alles, was der Live-Bericht zeigt. None, solange es keinen veröffentlichten Tipp gibt."""
    verzeichnis = lies_verzeichnis()
    if verzeichnis.empty:
        return None
    t = status(alle_tipps(verzeichnis), spiele)
    g = t[t["status"] == "gewertet"]
    voll = g[g["vermerk"] == "vollständig"]
    liga = modell["liga_haeufigkeiten"]
    ergebnis = {
        "vorlaeufig": bool((~spiele["beendet"]).any()), "tipps": t, "ohne_tipp": ohne_tipp(t, spiele, jetzt),
        "gesamt": kennzahlen(g, liga) if len(g) else None,
        "ohne_unvollstaendige": kennzahlen(voll, liga) if 0 < len(voll) < len(g) else None,
        "kalibrierung": None}
    if len(g):
        ergebnis["kalibrierung"] = bewertung.kalibrierung(g[tipps.AUSGAENGE].to_numpy(), g["ausgang"].to_numpy())
    return ergebnis
