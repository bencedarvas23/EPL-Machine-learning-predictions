"""Die historische Studie von Anfang bis Ende.

    python studie.py                 alles der Reihe nach
    python studie.py parameterwahl   nur H, K und r auswählen (Schritt 6)
    python studie.py vergleich       Elo gegen Elo + Form, Entscheidung festlegen (Schritte 7 und 8)
    python studie.py test            Abschlusstest (Schritt 9)
    python studie.py bericht         Grafiken und ERGEBNISSE.md neu erstellen

Jeder Schritt prüft, ob die gespeicherten Entscheidungen der früheren Schritte noch zu
Methode und Daten passen und unverändert sind (epl/nachweis.py). Ein abgeschlossener
Testlauf wird ins Archiv kopiert, bevor ihn ein neuer ersetzt.
"""
import json
import sys

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from epl import bewertung, modelle, nachweis, plan
from epl.bootstrap import Ziehungen
from epl.daten import lade_spiele
from epl.elo import elo_differenzen
from epl.merkmale import FORM_MERKMALE, form_merkmale

ELO, FORM = "Elo", "Elo + Form"
GLEICH, LIGA = "Gleichverteilung", "Liga-Häufigkeiten"


# --- Hilfen --------------------------------------------------------------------------

def speichere(name, inhalt):
    """Speichert Zahlen in voller Genauigkeit. Gerundet wird erst im Bericht."""
    plan.ERGEBNISSE.mkdir(exist_ok=True)
    datei = plan.ERGEBNISSE / name
    if isinstance(inhalt, pd.DataFrame):
        # Ohne float_format schreibt pandas die kürzeste Zahl, die exakt zurückgelesen werden kann.
        inhalt.to_csv(datei, index=False, lineterminator="\n")
    else:
        text = json.dumps(inhalt, ensure_ascii=False, indent=2)
        datei.write_text(text + "\n", encoding="utf-8")


# --- Schritt 6: Parameterwahl ----------------------------------------------------------

def parameterwahl():
    nachweis.archiviere_bei_neuem_stand()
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
    speichere(nachweis.RANGLISTE, gitter)

    beste = gitter.iloc[0]
    H, K, r = plan.BISHERIGE_EINSTELLUNG
    bisher = gitter[(gitter["H"] == H) & (gitter["K"] == K) & (gitter["r"] == r)].iloc[0]
    rand = [name for name, werte in (("H", plan.WERTE_H), ("K", plan.WERTE_K), ("r", plan.WERTE_R))
            if beste[name] in (werte[0], werte[-1])]
    wahl = {
        "H": int(beste["H"]), "K": int(beste["K"]), "r": float(beste["r"]),
        "log_loss": float(beste["log_loss"]), "spiele": len(y), "am_rand_des_suchbereichs": rand,
        "bisherige_einstellung": {"H": H, "K": K, "r": r, "rang": int(bisher["rang"]),
                                  "log_loss": float(bisher["log_loss"])},
        "stand": nachweis.stand(max(plan.SAISONS_PARAMETERWAHL)),
        "rangliste_sha256": nachweis.sha256(plan.ERGEBNISSE / nachweis.RANGLISTE)}
    speichere(nachweis.WAHL, wahl | {"kennung": nachweis.kennung(wahl)})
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
    return {b: Ziehungen(ziel, blocklaenge=b) for b in plan.alle_blocklaengen()}


def saisongruppen(ziel, saisons, gesamt):
    jahr = ziel["saison"].to_numpy()
    gruppen = {plan.saisonname(s): jahr == s for s in saisons}
    gruppen[gesamt] = np.ones(len(ziel), bool)
    return gruppen


def auswertung(nummer, ziel, P, gruppen, paare, ziehungen):
    """Kennzahlen, Differenzen, Kalibrierung, Konfusionsmatrix und alle Einzelprognosen."""
    y = ziel["ausgang"].to_numpy()
    kal, konf = [], []
    for name in (ELO, FORM):
        kal.append(bewertung.kalibrierung(P[name], y).assign(modell=name))
        k = bewertung.konfusionsmatrix(P[name], y).rename_axis("tatsaechlich").reset_index()
        konf.append(k.assign(modell=name))
    prognosen = ziel[["saison", "datum", "stichtag", "heim", "gast", "tore_heim", "tore_gast"]].copy()
    prognosen["ausgang"] = [plan.AUSGAENGE[a] for a in y]
    for name in (LIGA, ELO, FORM):
        for a, kurz in enumerate(("heim", "remis", "gast")):
            prognosen[f"{name}: {kurz}"] = P[name][:, a]
    return {f"{nummer}_kennzahlen.csv": kennzahlen(P, y, gruppen),
            f"{nummer}_differenzen.csv": differenzen(P, y, gruppen, paare, ziehungen),
            f"{nummer}_kalibrierung.csv": pd.concat(kal),
            f"{nummer}_konfusionsmatrix.csv": pd.concat(konf),
            f"{nummer}_prognosen.csv": prognosen}


def hauptvergleich(diff, gesamt):
    """Elo + Form gegen Elo über alle Spiele einer Phase, mit der Hauptblocklänge."""
    return diff[(diff["kandidat"] == FORM) & (diff["vergleich"] == ELO) & (diff["gruppe"] == gesamt)
                & (diff["blocklaenge"] == plan.BLOCKLAENGE)].iloc[0]


HAUPTPAARE = [(FORM, ELO), (ELO, LIGA), (FORM, LIGA), (ELO, GLEICH), (FORM, GLEICH)]


def vergleich():
    nachweis.archiviere_bei_neuem_stand()
    wahl = nachweis.gepruefte_wahl()
    H, K, r = wahl["H"], wahl["K"], wahl["r"]
    saisons = plan.SAISONS_VERGLEICH
    print(f"Modellvergleich mit H = {H}, K = {K}, r = {r} ...")
    spiele = lade_spiele(bis_saison=max(saisons))
    form = form_merkmale(spiele)
    ziel = spiele[spiele["saison"].isin(saisons)].reset_index(drop=True)
    y, jahr = ziel["ausgang"].to_numpy(), ziel["saison"].to_numpy()
    ziehungen = alle_ziehungen(ziel)
    haupt_ziehung = {plan.BLOCKLAENGE: ziehungen[plan.BLOCKLAENGE]}
    P = alle_prognosen(spiele, form, saisons, H, K, r, einzeln=True)

    gesamt = "Alle fünf Saisons"
    gruppen = saisongruppen(ziel, saisons, gesamt)
    paare = HAUPTPAARE + [(FORM, f"ohne {m}") for m in FORM_MERKMALE]
    tabellen = auswertung(2, ziel, P, gruppen, paare, ziehungen)

    # Corona-Saisons getrennt (Abschnitt 7)
    abschnitt = ziel["abschnitt"].to_numpy()
    corona = {"2019/20 vor der Pause": abschnitt == "2019/20",
              "2019/20 nach der Pause": abschnitt == "2019/20 nach der Pause",
              "2020/21": jahr == 2020, "2021/22 bis 2023/24": jahr >= 2021}
    tabelle = differenzen(P, y, corona, [(FORM, ELO)], haupt_ziehung)
    for name, spalte in ((ELO, "log_loss_elo"), (FORM, "log_loss_elo_form")):
        tabelle[spalte] = [bewertung.log_loss(P[name][m], y[m]) for m in corona.values()]
    for a, name in enumerate(("heim", "remis", "gast")):
        tabelle[f"anteil_{name}"] = [(y[m] == a).mean() for m in corona.values()]
    for name, spalte in ((ELO, "prognose_heim_elo"), (FORM, "prognose_heim_elo_form")):
        tabelle[spalte] = [P[name][m, 0].mean() for m in corona.values()]
    tabellen["2_corona.csv"] = tabelle

    # Andere Werte für K (Abschnitt 7 D)
    zeilen = []
    for k in sorted(set(plan.K_VARIANTEN) | {K}):
        Pk = P if k == K else alle_prognosen(spiele, form, saisons, H, k, r)
        z = differenzen(Pk, y, {gesamt: gruppen[gesamt]}, [(FORM, ELO)], haupt_ziehung)
        zeilen.append(z.assign(K=k, ausgewaehlt=k == K, log_loss_elo=bewertung.log_loss(Pk[ELO], y),
                               log_loss_elo_form=bewertung.log_loss(Pk[FORM], y)))
    tabellen["2_k_varianten.csv"] = pd.concat(zeilen)

    # Entscheidungsregel (Abschnitt 8)
    haupt = hauptvergleich(tabellen["2_differenzen.csv"], gesamt)
    gewaehlt = FORM if haupt["oben"] < 0 else ELO
    festlegung = {
        "H": H, "K": K, "r": r, "modell_fuer_live": gewaehlt,
        "differenz": float(haupt["differenz"]),
        "intervall": [float(haupt["unten"]), float(haupt["oben"])], "regel": plan.REGEL,
        "blocklaenge": plan.BLOCKLAENGE, "wiederholungen": plan.WIEDERHOLUNGEN,
        "startwert": plan.STARTWERT, "saisons_vergleich": saisons, "saisons_test": plan.SAISONS_TEST,
        "kennung_parameterwahl": wahl["kennung"], "stand": nachweis.stand()}
    festlegung["kennung"] = nachweis.kennung(festlegung)
    # Nur eine inhaltlich identische Festlegung behält ihren Zeitpunkt.
    datei = plan.ERGEBNISSE / nachweis.FESTLEGUNG
    alt = json.loads(datei.read_text(encoding="utf-8")) if datei.exists() else {}
    if alt.get("kennung") == festlegung["kennung"] == nachweis.kennung(alt):
        festlegung["festgelegt_am"] = alt["festgelegt_am"]
    else:
        nachweis.archiviere_testlauf()
        festlegung["festgelegt_am"] = nachweis.jetzt()
    for name, inhalt in tabellen.items():
        speichere(name, inhalt)
    speichere(nachweis.FESTLEGUNG, festlegung)
    print(f"Differenz {haupt['differenz']:+.5f}, 95-%-Intervall "
          f"[{haupt['unten']:+.5f}, {haupt['oben']:+.5f}] -> gewählt: {gewaehlt}")


# --- Schritt 9: Abschlusstest ------------------------------------------------------------

def test():
    fest = nachweis.gepruefte_festlegung()
    print("Abschlusstest ...")
    saisons = plan.SAISONS_TEST
    spiele = lade_spiele(bis_saison=max(saisons))
    ziel = spiele[spiele["saison"].isin(saisons)].reset_index(drop=True)
    P = alle_prognosen(spiele, form_merkmale(spiele), saisons, fest["H"], fest["K"], fest["r"])
    gesamt = "Beide Testsaisons"
    tabellen = auswertung(3, ziel, P, saisongruppen(ziel, saisons, gesamt), HAUPTPAARE, alle_ziehungen(ziel))
    haupt = hauptvergleich(tabellen["3_differenzen.csv"], gesamt)
    datei = plan.ERGEBNISSE / nachweis.PROTOKOLL
    alt = json.loads(datei.read_text(encoding="utf-8")) if datei.exists() else {}
    gleich = (alt.get("kennung_festlegung"), alt.get("festgelegt_am")) == (fest["kennung"], fest["festgelegt_am"])
    protokoll = {
        "kennung_festlegung": fest["kennung"], "festgelegt_am": fest["festgelegt_am"],
        "zuerst_ausgewertet_am": alt["zuerst_ausgewertet_am"] if gleich else nachweis.jetzt(),
        "fruehere_testlaeufe": nachweis.fruehere_testlaeufe()}
    for name, inhalt in tabellen.items():
        speichere(name, inhalt)
    speichere(nachweis.PROTOKOLL, protokoll)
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
