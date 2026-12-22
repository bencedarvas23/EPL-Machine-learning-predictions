"""Die historische Studie von Anfang bis Ende.

    python studie.py                 alles der Reihe nach
    python studie.py parameterwahl   nur H, K und r auswählen (Schritt 6)
    python studie.py vergleich       Elo gegen Elo + Form, Entscheidung festlegen (Schritte 7 und 8)
    python studie.py test            Abschlusstest (Schritt 9)
    python studie.py bericht         Grafiken und ERGEBNISSE.md neu erstellen

Der Abschlusstest läuft nur, wenn die Entscheidung vorher festgelegt wurde und sich
seither weder Methode noch Daten geändert haben.
"""
import hashlib
import json
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from epl import bewertung, modelle, plan
from epl.bootstrap import Ziehungen
from epl.daten import lade_spiele
from epl.elo import elo_differenzen
from epl.merkmale import FORM_MERKMALE, form_merkmale

ORDNER = plan.ERGEBNISSE
METHODE = ["plan", "daten", "elo", "merkmale", "modelle", "bewertung", "bootstrap"]
ELO, FORM = "Elo", "Elo + Form"
GLEICH, LIGA = "Gleichverteilung", "Liga-Häufigkeiten"


# --- Hilfen --------------------------------------------------------------------------

def speichere(name, inhalt):
    ORDNER.mkdir(exist_ok=True)
    if isinstance(inhalt, pd.DataFrame):
        inhalt.to_csv(ORDNER / name, index=False, float_format="%.10g", lineterminator="\n")
    else:
        text = json.dumps(inhalt, ensure_ascii=False, indent=2)
        (ORDNER / name).write_text(text + "\n", encoding="utf-8")


def lies_json(name, hinweis):
    datei = ORDNER / name
    if not datei.exists():
        raise SystemExit(f"{name} fehlt. Zuerst ausführen: python studie.py {hinweis}")
    return json.loads(datei.read_text(encoding="utf-8"))


def pruefsumme():
    """Fingerabdruck von Methode und Daten."""
    h = hashlib.sha256()
    dateien = [plan.WURZEL / "studie.py"] + [plan.WURZEL / "epl" / f"{m}.py" for m in METHODE]
    for datei in dateien + sorted(plan.DATEN.glob("season-*.csv")):
        h.update(datei.name.encode() + datei.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def jetzt():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


# --- Schritt 6: Parameterwahl ----------------------------------------------------------

def parameterwahl():
    spiele = lade_spiele(bis_saison=max(plan.SAISONS_PARAMETERWAHL))
    gitter = pd.MultiIndex.from_product([plan.WERTE_K, plan.WERTE_H, plan.WERTE_R],
                                        names=["K", "H", "r"]).to_frame(index=False)
    print(f"Parameterwahl: {len(gitter)} Kombinationen ...")
    elo = elo_differenzen(spiele, gitter["H"], gitter["K"], gitter["r"])
    ziel = spiele[spiele["saison"].isin(plan.SAISONS_PARAMETERWAHL)]
    y, jahr = ziel["ausgang"].to_numpy(), ziel["saison"].to_numpy()

    def bewerte(j):
        P = modelle.prognosen_je_saison(spiele, elo[:, j], plan.SAISONS_PARAMETERWAHL)
        return bewertung.fehler_je_spiel(P, y)

    fehler = np.array(Parallel(n_jobs=-1)(delayed(bewerte)(j) for j in range(len(gitter))))
    gitter["log_loss"] = fehler.mean(axis=1)
    for s in plan.SAISONS_PARAMETERWAHL:
        gitter[plan.saisonname(s)] = fehler[:, jahr == s].mean(axis=1)
    # Bei exaktem Gleichstand: kleineres K, dann kleineres H, dann kleineres r
    gitter = gitter.sort_values(["log_loss", "K", "H", "r"], kind="stable").reset_index(drop=True)
    gitter.insert(0, "rang", gitter.index + 1)
    speichere("1_parameterwahl_alle.csv", gitter)

    beste = gitter.iloc[0]
    H, K, r = plan.BISHERIGE_EINSTELLUNG
    bisher = gitter[(gitter["H"] == H) & (gitter["K"] == K) & (gitter["r"] == r)].iloc[0]
    rand = [name for name, werte in (("H", plan.WERTE_H), ("K", plan.WERTE_K), ("r", plan.WERTE_R))
            if beste[name] in (werte[0], werte[-1])]
    speichere("1_parameterwahl.json", {
        "H": int(beste["H"]), "K": int(beste["K"]), "r": float(beste["r"]),
        "log_loss": float(beste["log_loss"]), "spiele": len(y), "am_rand_des_suchbereichs": rand,
        "bisherige_einstellung": {"H": H, "K": K, "r": r, "rang": int(bisher["rang"]),
                                  "log_loss": float(bisher["log_loss"])}})
    print(gitter.head(5).round(5).to_string(index=False))
    print(f"Bisherige Einstellung: Rang {int(bisher['rang'])}, Log Loss {bisher['log_loss']:.5f}")


# --- Schritte 7 und 8: Modellvergleich ---------------------------------------------------

def alle_prognosen(spiele, form, saisons, H, K, r, einzeln=False):
    """Wahrscheinlichkeiten aller Modelle für dieselben Spiele."""
    elo = elo_differenzen(spiele, H, K, r)[:, 0]
    P = {GLEICH: modelle.gleichverteilung(spiele, saisons),
         LIGA: modelle.liga_haeufigkeiten(spiele, saisons),
         ELO: modelle.prognosen_je_saison(spiele, elo, saisons),
         FORM: modelle.prognosen_je_saison(
             spiele, np.column_stack([elo, form[FORM_MERKMALE]]), saisons)}
    if einzeln:
        for weg in FORM_MERKMALE:
            rest = [m for m in FORM_MERKMALE if m != weg]
            P[f"ohne {weg}"] = modelle.prognosen_je_saison(
                spiele, np.column_stack([elo, form[rest]]), saisons)
    return P


def kennzahlen(P, y, gruppen):
    zeilen = []
    for gruppe, m in gruppen.items():
        for name, p in P.items():
            zeilen.append({"gruppe": gruppe, "modell": name, "spiele": int(m.sum()),
                           "log_loss": bewertung.log_loss(p[m], y[m]),
                           "brier": bewertung.brier(p[m], y[m]),
                           "trefferquote": bewertung.trefferquote(p[m], y[m])})
    return pd.DataFrame(zeilen)


def differenzen(P, y, gruppen, paare, ziehungen):
    """Kandidat minus Vergleichsmodell: Ein negativer Wert spricht für den Kandidaten."""
    zeilen = []
    for kandidat, vergleich in paare:
        d = bewertung.fehler_je_spiel(P[kandidat], y) - bewertung.fehler_je_spiel(P[vergleich], y)
        for gruppe, m in gruppen.items():
            for laenge, z in ziehungen.items():
                unten, oben = z.intervall(d, m)
                zeilen.append({"kandidat": kandidat, "vergleich": vergleich, "gruppe": gruppe,
                               "spiele": int(m.sum()), "blocklaenge": laenge,
                               "differenz": d[m].mean(), "unten": unten, "oben": oben})
    return pd.DataFrame(zeilen)


def alle_ziehungen(ziel):
    return {b: Ziehungen(ziel, blocklaenge=b)
            for b in [plan.BLOCKLAENGE] + plan.BLOCKLAENGEN_ZUR_PRUEFUNG}


def saisongruppen(ziel, saisons, gesamt):
    jahr = ziel["saison"].to_numpy()
    gruppen = {plan.saisonname(s): jahr == s for s in saisons}
    gruppen[gesamt] = np.ones(len(ziel), bool)
    return gruppen


def speichere_auswertung(nummer, ziel, P, gesamt, gruppen, paare, ziehungen):
    """Kennzahlen, Differenzen, Kalibrierung, Konfusionsmatrix und alle Einzelprognosen."""
    y = ziel["ausgang"].to_numpy()
    speichere(f"{nummer}_kennzahlen.csv", kennzahlen(P, y, gruppen))
    diff = differenzen(P, y, gruppen, paare, ziehungen)
    speichere(f"{nummer}_differenzen.csv", diff)
    kal, konf = [], []
    for name in (ELO, FORM):
        kal.append(bewertung.kalibrierung(P[name], y).assign(modell=name))
        k = bewertung.konfusionsmatrix(P[name], y).rename_axis("tatsaechlich").reset_index()
        konf.append(k.assign(modell=name))
    speichere(f"{nummer}_kalibrierung.csv", pd.concat(kal))
    speichere(f"{nummer}_konfusionsmatrix.csv", pd.concat(konf))
    tabelle = ziel[["saison", "datum", "stichtag", "heim", "gast", "tore_heim", "tore_gast"]].copy()
    tabelle["ausgang"] = [plan.AUSGAENGE[a] for a in y]
    for name in (LIGA, ELO, FORM):
        for a, kurz in enumerate(("heim", "remis", "gast")):
            tabelle[f"{name}: {kurz}"] = P[name][:, a].round(4)
    speichere(f"{nummer}_prognosen.csv", tabelle)
    return diff[(diff["gruppe"] == gesamt) & (diff["blocklaenge"] == plan.BLOCKLAENGE)].iloc[0]


HAUPTPAARE = [(FORM, ELO), (ELO, LIGA), (FORM, LIGA), (ELO, GLEICH), (FORM, GLEICH)]


def vergleich():
    wahl = lies_json("1_parameterwahl.json", "parameterwahl")
    H, K, r = wahl["H"], wahl["K"], wahl["r"]
    saisons = plan.SAISONS_VERGLEICH
    print(f"Modellvergleich mit H = {H}, K = {K}, r = {r} ...")
    spiele = lade_spiele(bis_saison=max(saisons))
    form = form_merkmale(spiele)
    ziel = spiele[spiele["saison"].isin(saisons)].reset_index(drop=True)
    y, jahr = ziel["ausgang"].to_numpy(), ziel["saison"].to_numpy()
    ziehungen = alle_ziehungen(ziel)
    P = alle_prognosen(spiele, form, saisons, H, K, r, einzeln=True)

    gesamt = "Alle fünf Saisons"
    gruppen = saisongruppen(ziel, saisons, gesamt)
    paare = HAUPTPAARE + [(FORM, f"ohne {m}") for m in FORM_MERKMALE]
    haupt = speichere_auswertung(2, ziel, P, gesamt, gruppen, paare, ziehungen)

    # Corona-Saisons getrennt (Abschnitt 7)
    abschnitt = ziel["abschnitt"].to_numpy()
    corona = {"2019/20 vor der Pause": abschnitt == "2019/20",
              "2019/20 nach der Pause": abschnitt == "2019/20 nach der Pause",
              "2020/21": jahr == 2020, "2021/22 bis 2023/24": jahr >= 2021}
    tabelle = differenzen(P, y, corona, [(FORM, ELO)], {3: ziehungen[3]})
    for name, spalte in ((ELO, "log_loss_elo"), (FORM, "log_loss_elo_form")):
        tabelle[spalte] = [bewertung.log_loss(P[name][m], y[m]) for m in corona.values()]
    for a, name in enumerate(("heim", "remis", "gast")):
        tabelle[f"anteil_{name}"] = [(y[m] == a).mean() for m in corona.values()]
    for name, spalte in ((ELO, "prognose_heim_elo"), (FORM, "prognose_heim_elo_form")):
        tabelle[spalte] = [P[name][m, 0].mean() for m in corona.values()]
    speichere("2_corona.csv", tabelle)

    # Andere Werte für K (Abschnitt 7 D)
    zeilen = []
    for k in sorted(set(plan.K_VARIANTEN) | {K}):
        Pk = P if k == K else alle_prognosen(spiele, form, saisons, H, k, r)
        z = differenzen(Pk, y, {gesamt: gruppen[gesamt]}, [(FORM, ELO)], {3: ziehungen[3]})
        zeilen.append(z.assign(K=k, ausgewaehlt=k == K, log_loss_elo=bewertung.log_loss(Pk[ELO], y),
                               log_loss_elo_form=bewertung.log_loss(Pk[FORM], y)))
    speichere("2_k_varianten.csv", pd.concat(zeilen))

    # Entscheidungsregel (Abschnitt 8)
    gewaehlt = FORM if haupt["oben"] < 0 else ELO
    festlegung = {
        "H": H, "K": K, "r": r, "modell_fuer_live": gewaehlt,
        "differenz": float(haupt["differenz"]),
        "intervall": [float(haupt["unten"]), float(haupt["oben"])],
        "regel": "Elo + Form nur, wenn das 95-%-Intervall vollständig unter null liegt.",
        "pruefsumme": pruefsumme()}
    alt = ORDNER / "2_festlegung.json"
    alt = json.loads(alt.read_text(encoding="utf-8")) if alt.exists() else {}
    unveraendert = alt.get("pruefsumme") == festlegung["pruefsumme"]
    festlegung["festgelegt_am"] = alt["festgelegt_am"] if unveraendert else jetzt()
    speichere("2_festlegung.json", festlegung)
    print(f"Differenz {haupt['differenz']:+.5f}, 95-%-Intervall "
          f"[{haupt['unten']:+.5f}, {haupt['oben']:+.5f}] -> gewählt: {gewaehlt}")


# --- Schritt 9: Abschlusstest ------------------------------------------------------------

def test():
    fest = lies_json("2_festlegung.json", "vergleich")
    if fest["pruefsumme"] != pruefsumme():
        raise SystemExit("Methode oder Daten haben sich seit der Festlegung geändert. "
                         "Zuerst ausführen: python studie.py vergleich")
    print("Abschlusstest ...")
    saisons = plan.SAISONS_TEST
    spiele = lade_spiele(bis_saison=max(saisons))
    ziel = spiele[spiele["saison"].isin(saisons)].reset_index(drop=True)
    P = alle_prognosen(spiele, form_merkmale(spiele), saisons, fest["H"], fest["K"], fest["r"])
    gesamt = "Beide Testsaisons"
    haupt = speichere_auswertung(3, ziel, P, gesamt, saisongruppen(ziel, saisons, gesamt),
                                 HAUPTPAARE, alle_ziehungen(ziel))
    datei = ORDNER / "3_testprotokoll.json"
    alt = json.loads(datei.read_text(encoding="utf-8")) if datei.exists() else {}
    speichere("3_testprotokoll.json", {
        "festgelegt_am": fest["festgelegt_am"],
        "zuerst_ausgewertet_am": alt.get("zuerst_ausgewertet_am", jetzt()),
        "pruefsumme": fest["pruefsumme"]})
    print(f"Differenz {haupt['differenz']:+.5f}, 95-%-Intervall "
          f"[{haupt['unten']:+.5f}, {haupt['oben']:+.5f}]")


def bericht():
    from epl.bericht import erstelle
    erstelle()


SCHRITTE = {"parameterwahl": parameterwahl, "vergleich": vergleich, "test": test, "bericht": bericht}

if __name__ == "__main__":
    auswahl = sys.argv[1:] or list(SCHRITTE)
    if unbekannt := [a for a in auswahl if a not in SCHRITTE]:
        raise SystemExit(f"Unbekannt: {', '.join(unbekannt)}. Möglich: {', '.join(SCHRITTE)}")
    for a in auswahl:
        SCHRITTE[a]()
