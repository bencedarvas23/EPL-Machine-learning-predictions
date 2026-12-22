"""Erstellt ERGEBNISSE.md und die Grafiken aus den gespeicherten Ergebnissen.

Jede Schlussfolgerung hängt an einer Bedingung. Kommen andere Zahlen heraus, ändert
sich auch der Satz.
"""
from math import exp

import pandas as pd

from . import grafiken, nachweis, plan
from .grafiken import komma

ELO, FORM, LIGA, GLEICH = "Elo", "Elo + Form", "Liga-Häufigkeiten", "Gleichverteilung"
MINDESTENS = 20        # kleinere Gruppen zeigt die Kalibrierungsgrafik nicht


def csv(name, ordner=None):
    return pd.read_csv((ordner or plan.ERGEBNISSE) / name, float_precision="round_trip")


def tabelle(kopf, zeilen):
    linien = ["| " + " | ".join(kopf) + " |", "|---|" + "---:|" * (len(kopf) - 1)]
    return "\n".join(linien + ["| " + " | ".join(map(str, z)) + " |" for z in zeilen])


z3, z4, d4 = komma(3), komma(4), komma(4, plus=True)


def pro(x, stellen=0):
    return komma(stellen)(100 * x) + " %"


def ganz(n):
    return f"{int(n):,}".replace(",", "’")


def intervall(z):
    return f"{d4(z.unten)} bis {d4(z.oben)}"


def auswahl(d, kandidat, vergleich, block=None):
    block = block or plan.BLOCKLAENGE
    return d[(d["kandidat"] == kandidat) & (d["vergleich"] == vergleich) & (d["blocklaenge"] == block)]


def phase(saisons):
    trenner = " und " if len(saisons) == 2 else " bis "
    return plan.saisonname(saisons[0]) + (trenner + plan.saisonname(saisons[-1]) if len(saisons) > 1 else "")


# --- Sätze, die von den Ergebnissen abhängen -----------------------------------------------

def urteil(z):
    """Der Satz zur Entscheidungsregel aus Abschnitt 8."""
    if z.oben < 0:
        return "Das Intervall liegt vollständig unter null. Die Daten sprechen für Elo + Form."
    if z.unten > 0:
        return "Das Intervall liegt vollständig über null. Die Daten sprechen für Elo allein."
    return "Das Intervall enthält die Null. Die Daten lassen offen, ob die Form hilft oder schadet."


def satz_antwort(h2, h3):
    """Kurzantwort aus Modellvergleich (h2) und Abschlusstest (h3)."""
    def lage(z):
        return -1 if z.oben < 0 else 1 if z.unten > 0 else 0
    a, b = lage(h2), lage(h3)
    if a == b == 0:
        return "Ein verlässlicher Vorteil ist nicht nachweisbar. Beide Intervalle enthalten die Null."
    if a == b:
        return ("Ja, in beiden Phasen verbessern die Merkmale die Prognosen." if a < 0
                else "Nein, in beiden Phasen verschlechtern die Merkmale die Prognosen.")
    text = {-1: "spricht für die Merkmale", 0: "lässt die Richtung offen", 1: "spricht gegen die Merkmale"}
    return f"Die Phasen sind sich nicht einig. Der Modellvergleich {text[a]}, der Abschlusstest {text[b]}."


def satz_referenz(z2, z3_):
    """Ist Elo in beiden Phasen verlässlich besser als die Liga-Häufigkeiten?"""
    if z2.oben < 0 and z3_.oben < 0:
        return "Elo allein ist in beiden Phasen verlässlich besser als die Liga-Häufigkeiten."
    return "Elo allein ist nicht in beiden Phasen verlässlich besser als die Liga-Häufigkeiten."


def satz_heimbonus(gitter, grenze=1e-4):
    """Wie genau bestimmt die Suche den Heimbonus?"""
    beste = gitter.groupby("H")["log_loss"].min()
    nah = beste[beste <= beste.min() + grenze].index
    abstand = gitter["log_loss"].nsmallest(2).diff().iloc[-1]
    text = f"Rang 1 und Rang 2 trennen nur {komma(8)(abstand)} im Log Loss. "
    if len(nah) > 1:
        text += (f"Mit passendem K und r liegen alle Heimboni von {nah.min()} bis {nah.max()} höchstens "
                 f"{komma(4)(grenze)} hinter dem besten Wert. H = {beste.idxmin()} ist also der beste getestete Wert, "
                 "aber kein auf fünf Punkte genau gemessener Heimvorteil. ")
        if len(nah) >= 0.8 * len(beste):
            text += "Das ist plausibel, weil die Regression einen allgemeinen Heimvorteil ohnehin selbst lernt."
    return text.strip()


def satz_k(kvar):
    """Hängt der Nutzen der Form erkennbar von K ab?"""
    d = kvar.sort_values("K")["differenz"]
    if d.is_monotonic_increasing and d.iloc[0] < d.iloc[-1]:
        text = ("Je grösser K, desto kleiner fällt der gemessene Beitrag der Form aus. Das passt zur Überlegung, dass "
                "ein schnelles Elo die jüngsten Resultate schon selbst enthält.")
    else:
        text = "Ein einheitlicher Zusammenhang zwischen K und dem Beitrag der Form ist nicht zu erkennen."
    if ((kvar["unten"] <= 0) & (kvar["oben"] >= 0)).all():
        text += " Alle Intervalle enthalten die Null, gesichert ist das nicht."
    return text + " Diese Varianten dienen der Einordnung und ändern die Entscheidung nicht."


def satz_corona(z):
    """Haben die Modelle die Heimsiege in dieser Gruppe überschätzt?"""
    text = (f"In der Saison {z.gruppe} sagte Elo im Mittel {pro(z.prognose_heim_elo, 1)} Heimsiege voraus, tatsächlich "
            f"waren es {pro(z.anteil_heim, 1)}. Elo + Form lag bei {pro(z.prognose_heim_elo_form, 1)}.")
    if min(z.prognose_heim_elo, z.prognose_heim_elo_form) > z.anteil_heim:
        text += " Beide Modelle haben den Heimvorteil in dieser Saison also überschätzt."
    elif max(z.prognose_heim_elo, z.prognose_heim_elo_form) < z.anteil_heim:
        text += " Beide Modelle haben den Heimvorteil in dieser Saison also unterschätzt."
    return text


def satz_reihenfolge(protokoll):
    """Was die gespeicherten Zeitpunkte über die Reihenfolge aussagen."""
    fest, test = protokoll["festgelegt_am"], protokoll["zuerst_ausgewertet_am"]
    text = f"Die Festlegung dieses Laufs trägt den Zeitpunkt {fest}, der Abschlusstest {test}. "
    # Ältere Protokolle sind nur auf die Minute genau.
    genau = min(len(fest), len(test)) - len(" UTC")
    if fest[:genau] < test[:genau]:
        text += "Die Festlegung ist also älter als der Test."
    elif fest[:genau] == test[:genau]:
        text += "Beide Einträge sind gleich und belegen die Reihenfolge nicht."
    else:
        text += "**Achtung:** Die Festlegung ist jünger als der Test."
    return text


def satz_fruehere_laeufe(protokoll, abweichung):
    """Offenlegen, dass die Testsaisons schon früher ausgewertet wurden."""
    laeufe = protokoll["fruehere_testlaeufe"]
    if not laeufe:
        return "Die Testsaisons wurden in diesem Lauf zum ersten Mal ausgewertet."
    e = laeufe[0]
    text = (f"**Dieser Lauf ist eine Wiederholung.** Die Testsaisons wurden erstmals am {e['zuerst_ausgewertet_am']} "
            f"ausgewertet. Die damalige Festlegung trägt den Zeitpunkt {e['festgelegt_am']}. ")
    if e["festgelegt_am"] == e["zuerst_ausgewertet_am"]:
        text += "Beide Einträge sind nur auf die Minute genau und belegen die Reihenfolge allein nicht. "
    text += f"Der erste Lauf liegt unverändert in [`archiv/{e['ordner']}`](archiv/{e['ordner']}). "
    if abweichung is None:
        return text + "Seine Tabellen sind anders aufgebaut und lassen sich nicht direkt vergleichen."
    if abweichung < 1e-8:
        return text + ("Rangliste, Kennzahlen, Differenzen und Intervalle stimmen mit ihm überein. Die grösste "
                       "Abweichung liegt unter 0,00000001.")
    return text + f"**Die Zahlen weichen von ihm ab**, höchstens um {komma(8)(abweichung)}."


def abweichung_vom_ersten_lauf(protokoll):
    """Grösste Abweichung aller Zahlen in den Ergebnistabellen; None, wenn nicht vergleichbar."""
    if not protokoll["fruehere_testlaeufe"]:
        return None
    alt = plan.ARCHIV / protokoll["fruehere_testlaeufe"][0]["ordner"] / "ergebnisse"
    groesste = 0.0
    for name in (nachweis.RANGLISTE, "2_kennzahlen.csv", "2_differenzen.csv", "2_corona.csv", "2_k_varianten.csv",
                 "3_kennzahlen.csv", "3_differenzen.csv"):
        a, b = csv(name, alt), csv(name)
        if a.shape != b.shape or list(a.columns) != list(b.columns):
            return None
        zahlen = a.select_dtypes("number").columns
        if not a.drop(columns=zahlen).equals(b.drop(columns=zahlen)):
            return None
        groesste = max(groesste, (a[zahlen] - b[zahlen]).abs().to_numpy().max())
    return float(groesste)


# --- Tabellen ------------------------------------------------------------------------------

def saisontabelle(k, d):
    zeilen = []
    for z in auswahl(d, FORM, ELO).itertuples():
        w = k[k["gruppe"] == z.gruppe].set_index("modell")["log_loss"]
        name = f"**{z.gruppe}**" if z.gruppe == k["gruppe"].iloc[-1] else z.gruppe
        zeilen.append([name, ganz(z.spiele), z3(w[LIGA]), z4(w[ELO]), z4(w[FORM]), d4(z.differenz), intervall(z)])
    return tabelle(["Saison", "Spiele", "Liga-Häufigkeiten", "Elo", "Elo + Form", "Unterschied",
                    "95-%-Intervall"], zeilen)


def kennzahltabelle(k):
    k = k[k["gruppe"] == k["gruppe"].iloc[-1]].set_index("modell")
    return tabelle(["Modell", "Log Loss", "Brier Score", "Trefferquote", "Mittlere Chance für den echten Ausgang"],
                   [[m, z4(k.log_loss[m]), z4(k.brier[m]), pro(k.trefferquote[m], 1), pro(exp(-k.log_loss[m]), 1)]
                    for m in (GLEICH, LIGA, ELO, FORM)])


def referenztabelle(d):
    """Abstand beider Modelle zu den einfachen Referenzen."""
    gesamt = d["gruppe"].iloc[-1]
    zeilen = []
    for m in (ELO, FORM):
        for ref in (LIGA, GLEICH):
            z = next(auswahl(d[d["gruppe"] == gesamt], m, ref).itertuples())
            zeilen.append([f"{m} gegen {ref}", d4(z.differenz), intervall(z)])
    return tabelle(["Vergleich", "Unterschied", "95-%-Intervall"], zeilen)


def konfusion(k, modell):
    k = k[k["modell"] == modell]
    return tabelle(["Tatsächlich", *(f"Tipp {a}" for a in plan.AUSGAENGE)],
                   [[z["tatsaechlich"], *(ganz(round(z[a])) for a in plan.AUSGAENGE)] for _, z in k.iterrows()])


def erstelle():
    protokoll = nachweis.geprueftes_protokoll()
    wahl, fest = nachweis.gepruefte_wahl(), nachweis.gepruefte_festlegung()
    gitter = csv(nachweis.RANGLISTE)
    k2, d2, kal2 = csv("2_kennzahlen.csv"), csv("2_differenzen.csv"), csv("2_kalibrierung.csv")
    corona, kvar = csv("2_corona.csv"), csv("2_k_varianten.csv")
    k3, d3, kal3 = csv("3_kennzahlen.csv"), csv("3_differenzen.csv"), csv("3_kalibrierung.csv")
    konf2, konf3 = csv("2_konfusionsmatrix.csv"), csv("3_konfusionsmatrix.csv")

    v, t = f"Modellvergleich {phase(plan.SAISONS_VERGLEICH)}", f"Abschlusstest {phase(plan.SAISONS_TEST)}"
    grafiken.parameter(gitter, wahl)
    grafiken.modelle({v: k2[k2["gruppe"] == k2["gruppe"].iloc[-1]], t: k3[k3["gruppe"] == k3["gruppe"].iloc[-1]]})
    grafiken.differenzen({v: auswahl(d2, FORM, ELO), t: auswahl(d3, FORM, ELO)})
    grafiken.kalibrierung({"Modellvergleich": kal2, "Abschlusstest": kal3}, ELO, MINDESTENS)

    h2 = auswahl(d2, FORM, ELO).iloc[-1]
    h3 = auswahl(d3, FORM, ELO).iloc[-1]
    ges2 = k2[k2["gruppe"] == k2["gruppe"].iloc[-1]].set_index("modell")
    ges3 = k3[k3["gruppe"] == k3["gruppe"].iloc[-1]].set_index("modell")
    live = fest["modell_fuer_live"]
    bisher = wahl["bisherige_einstellung"]
    saisons = [plan.saisonname(s) for s in plan.SAISONS_PARAMETERWAHL]

    def gitterzeile(z):
        return [int(z["rang"]), int(z["H"]), int(z["K"]), pro(z["r"]), komma(5)(z["log_loss"]), *(z3(z[s]) for s in saisons)]

    bz = gitter[gitter["rang"] == bisher["rang"]].iloc[0]
    rand = ""
    if wahl["am_rand_des_suchbereichs"]:
        rand = ("\n\n**Am Rand des Suchbereichs:** " + ", ".join(wahl["am_rand_des_suchbereichs"]) + ". "
                "Wie im Plan vorgesehen, ist das hier gekennzeichnet."
                + (" Bei r = 100 % nimmt jedes verbleibende Team sein Rating unverändert in die neue Saison mit."
                   if "r" in wahl["am_rand_des_suchbereichs"] and wahl["r"] == 1 else ""))

    namen = {"ohne form": "Punkte aus den letzten 5 Spielen", "ohne tordifferenz": "Tordifferenz aus den letzten 10 Spielen",
             "ohne ortsform": "Heim- und Auswärtsform"}
    gesamt2 = d2[d2["gruppe"] == d2["gruppe"].iloc[-1]]
    einzeln = [next(auswahl(gesamt2, FORM, n).itertuples()) for n in namen]
    # Vergleich 2020/21: vorhergesagte und tatsächliche Heimsiege
    geister = corona[corona["gruppe"] == "2020/21"].iloc[0]
    remis_tipps = sum(k[k["modell"] == ELO]["Unentschieden"].sum() for k in (konf2, konf3))
    p2, p3 = csv("2_prognosen.csv"), csv("3_prognosen.csv")
    # Tippen die Liga-Häufigkeiten in jedem Spiel auf Heimsieg?
    liga = pd.concat([p2, p3])[[f"{LIGA}: {a}" for a in ("heim", "remis", "gast")]]
    immer_heim = ", also immer Heimsieg," if (liga.idxmax(axis=1) == f"{LIGA}: heim").all() else ""
    r2, r3 = (auswahl(d, ELO, LIGA).iloc[-1] for d in (d2, d3))
    heim_prognose, heim_echt = p3["Elo: heim"].mean(), (p3["ausgang"] == "Heimsieg").mean()
    bloecke = [(b, auswahl(d2, FORM, ELO, b).iloc[-1], auswahl(d3, FORM, ELO, b).iloc[-1]) for b in sorted(plan.alle_blocklaengen())]

    text = f"""# Ergebnisse der historischen Studie

Diese Datei wird vom Code erzeugt (`python studie.py bericht`). Die Methodik steht im [README](README.md).

## Kurz gesagt

**Die Frage:** Bringen Form, Tordifferenz und Heim- bzw. Auswärtsform zusätzlich zur Elo-Stärke etwas?

**Die Antwort:** {satz_antwort(h2, h3)} Mit den drei Merkmalen verändert sich der Log Loss im Modellvergleich um {d4(h2.differenz)} (95-%-Intervall {intervall(h2)}) und im Abschlusstest um {d4(h3.differenz)} ({intervall(h3)}). Kleiner ist besser. Nach der vorab festgelegten Regel wählen wir **{live}**.

- **{satz_referenz(r2, r3)}** Im Abschlusstest erreicht es {z3(ges3.log_loss[ELO])}, die Liga-Häufigkeiten kommen auf {z3(ges3.log_loss[LIGA])} und reines Raten auf {z3(ges3.log_loss[GLEICH])}.
- **Der wahrscheinlichste Ausgang trat im Abschlusstest in {pro(ges3.trefferquote[ELO], 1)} der Spiele ein**, im Modellvergleich in {pro(ges2.trefferquote[ELO], 1)}. Der Tipp nach Liga-Häufigkeiten{immer_heim} lag bei {pro(ges3.trefferquote[LIGA], 1)} und {pro(ges2.trefferquote[LIGA], 1)}.

![Log Loss der vier Modelle in beiden Phasen](ergebnisse/grafiken/modelle.png)

## 1. Elo einstellen ({phase(plan.SAISONS_PARAMETERWAHL)})

Von {ganz(len(gitter))} Kombinationen hatte diese den kleinsten Fehler auf {ganz(wahl["spiele"])} Spielen:

| Einstellung | Gewählt | Bisher | Bedeutung |
|---|---:|---:|---|
| Heimbonus H | **{wahl["H"]}** | {bisher["H"]} | Vorsprung, den das Heimteam in der Elo-Erwartung erhält |
| Anpassungsfaktor K | **{wahl["K"]}** | {bisher["K"]} | Wie stark ein einzelnes Ergebnis das Rating verändert |
| Ratingübernahme r | **{pro(wahl["r"])}** | {pro(bisher["r"])} | Wie viel Abstand zum Ligamittel in die neue Saison mitgeht |

![Bester Log Loss für jeden Wert von H, K und r](ergebnisse/grafiken/parameterwahl.png)

Die Kurven zeigen für jeden Wert den besten Fehler, der mit ihm noch erreichbar war. Je flacher eine Kurve um den gewählten Punkt verläuft, desto weniger kommt es auf den genauen Wert an.

{tabelle(["Rang", "H", "K", "r", "Log Loss", *saisons], [gitterzeile(z) for _, z in gitter.head(5).iterrows()] + [gitterzeile(bz)])}

Die letzte Zeile ist die bisherige Einstellung.{rand}

**Wie genau ist der Heimbonus bestimmt?** {satz_heimbonus(gitter)}

## 2. Hilft die Form? ({phase(plan.SAISONS_VERGLEICH)})

Ein negativer Unterschied spricht für Elo + Form, ein positiver für Elo allein.

{saisontabelle(k2, d2)}

{urteil(h2)} **Entscheidung: {live}.** Die Regel dazu lautet: {fest["regel"]}

![Unterschied zwischen beiden Modellen mit Unsicherheit](ergebnisse/grafiken/differenz.png)

Der Punkt ist der gemessene Unterschied. Der Balken zeigt, wie stark er schwankt, wenn man zufällig andere Spielwochen zieht. Berührt der Balken die gestrichelte Null-Linie, ist die Richtung offen.

### Alle Kennzahlen

{kennzahltabelle(k2)}

Die letzte Spalte übersetzt den Log Loss: So viel Prozent hat das Modell dem tatsächlichen Ausgang im (geometrischen) Mittel gegeben.

{referenztabelle(d2)}

### Was trägt jedes Merkmal einzeln bei?

Wir vergleichen das volle Modell mit einer Variante, der genau ein Merkmal fehlt. Ein negativer Wert heisst, dass das Merkmal hilft.

{tabelle(["Merkmal", "Unterschied", "95-%-Intervall"], [[namen[z.vergleich], d4(z.differenz), intervall(z)] for z in einzeln])}

### Wie wichtig ist die Wahl von K?

{tabelle(["K", "Elo", "Elo + Form", "Unterschied", "95-%-Intervall"], [[f"{z.K} (gewählt)" if z.ausgewaehlt else z.K, z4(z.log_loss_elo), z4(z.log_loss_elo_form), d4(z.differenz), intervall(z)] for z in kvar.itertuples()])}

{satz_k(kvar)}

### Corona-Saisons

{tabelle(["Gruppe", "Spiele", "Heim / Remis / Gast", "Elo", "Elo + Form", "Unterschied", "95-%-Intervall"],
         [[z.gruppe, ganz(z.spiele), f"{pro(z.anteil_heim)} / {pro(z.anteil_remis)} / {pro(z.anteil_gast)}", z4(z.log_loss_elo), z4(z.log_loss_elo_form), d4(z.differenz), intervall(z)] for z in corona.itertuples()])}

{satz_corona(geister)}

## 3. Abschlusstest ({phase(plan.SAISONS_TEST)})

Der Abschlusstest startet nur mit einer gespeicherten und unveränderten Festlegung von Einstellungen, Modellen und Regel. Vor jeder Saison lernten die Regressionen planmässig neu.

{satz_fruehere_laeufe(protokoll, abweichung_vom_ersten_lauf(protokoll))}

{satz_reihenfolge(protokoll)} Zeitpunkte vom eigenen Rechner sind kein Beweis nach aussen. Dafür müsste die Festlegung vor dem Test veröffentlicht werden.

{saisontabelle(k3, d3)}

{urteil(h3)}

{kennzahltabelle(k3)}

{referenztabelle(d3)}

## 4. Wie gut sind die Wahrscheinlichkeiten?

![Vorhergesagte und tatsächliche Häufigkeiten für Elo](ergebnisse/grafiken/kalibrierung.png)

Die Grafik zeigt das Elo-Modell. Punkte auf der gestrichelten Linie bedeuten: Was mit 60 % vorhergesagt wurde, trat auch in 60 % der Fälle ein. Punkte darunter heissen, dass das Modell den Ausgang überschätzt hat. Grössere Punkte stehen für mehr Spiele. Gruppen mit weniger als {MINDESTENS} Spielen sind nur in den CSV-Dateien enthalten.

Im Abschlusstest sagte Elo im Mittel {pro(heim_prognose, 1)} Heimsiege voraus, tatsächlich waren es {pro(heim_echt, 1)}.

**Welche Tipps lagen richtig?** Elo im Abschlusstest, Anzahl Spiele:

{konfusion(konf3, ELO)}

{"Ein Unentschieden war für Elo in keinem einzigen Spiel der beiden Phasen der wahrscheinlichste Ausgang." if remis_tipps == 0 else f"Ein Unentschieden war für Elo in {ganz(round(remis_tipps))} Spielen der wahrscheinlichste Ausgang."} Deshalb sind die Wahrscheinlichkeiten aussagekräftiger als der einzelne Tipp.

## 5. Grenzen

- Die Studie prüft genau diese drei Merkmale zusätzlich zu diesem Elo-Rating. Über die Bedeutung von Form im Fussball allgemein sagt sie nichts aus.
- Die Intervalle beschreiben die Streuung der vorliegenden Spiele. Die Unsicherheit eines komplett neuen Trainings ist darin nicht enthalten.
- Mit anderen Blocklängen ändert sich das Bild so:

{tabelle(["Wochen pro Block", "Modellvergleich", "Abschlusstest"], [[b, intervall(x), intervall(y)] for b, x, y in bloecke])}

- Die beiden Testsaisons sind jetzt bekannt. Spätere Vergleiche auf diesen Spielen, etwa mit XGBoost, sind nur noch explorativ. Ein neuer unabhängiger Test braucht neue Spiele.

## 6. Dateien

| Datei im Ordner `ergebnisse` | Inhalt |
|---|---|
| `1_parameterwahl_alle.csv` | Alle {ganz(len(gitter))} Kombinationen mit Rang und Saisonwerten |
| `1_parameterwahl.json` | Gewählte Einstellungen mit Kennung |
| `2_festlegung.json` | Entscheidung vor dem Abschlusstest, mit Zeitpunkt und Kennung |
| `3_testprotokoll.json` | Zu welcher Festlegung der Test gehört, wann er lief und welche früheren Testläufe archiviert sind |
| `2_prognosen.csv`, `3_prognosen.csv` | Alle Einzelprognosen in voller Genauigkeit |
| `2_*.csv`, `3_*.csv` | Kennzahlen, Differenzen, Kalibrierung und Konfusionsmatrizen |
"""
    plan.BERICHT.write_text(text, encoding="utf-8")
    print("ERGEBNISSE.md und Grafiken erstellt.")
