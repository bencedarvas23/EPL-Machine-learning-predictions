"""Erstellt ERGEBNISSE.md und die Grafiken aus den gespeicherten Ergebnissen."""
import json
from math import exp

import pandas as pd

from . import grafiken, plan
from .grafiken import komma

ELO, FORM, LIGA, GLEICH = "Elo", "Elo + Form", "Liga-Häufigkeiten", "Gleichverteilung"
MINDESTENS = 20        # kleinere Gruppen zeigt die Kalibrierungsgrafik nicht


def csv(name):
    return pd.read_csv(plan.ERGEBNISSE / name)


def js(name):
    return json.loads((plan.ERGEBNISSE / name).read_text(encoding="utf-8"))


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


def auswahl(d, kandidat, vergleich, block=plan.BLOCKLAENGE):
    return d[(d["kandidat"] == kandidat) & (d["vergleich"] == vergleich) & (d["blocklaenge"] == block)]


def urteil(z):
    """Der Satz zur Entscheidungsregel aus Abschnitt 8."""
    if z.oben < 0:
        return "Das Intervall liegt vollständig unter null. Die Daten sprechen für Elo + Form."
    if z.unten > 0:
        return "Das Intervall liegt vollständig über null. Die Daten sprechen für Elo allein."
    return "Das Intervall enthält die Null. Die Daten lassen offen, ob die Form hilft oder schadet."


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
    gitter, wahl = csv("1_parameterwahl_alle.csv"), js("1_parameterwahl.json")
    k2, d2, kal2 = csv("2_kennzahlen.csv"), csv("2_differenzen.csv"), csv("2_kalibrierung.csv")
    corona, kvar, fest = csv("2_corona.csv"), csv("2_k_varianten.csv"), js("2_festlegung.json")
    k3, d3, kal3 = csv("3_kennzahlen.csv"), csv("3_differenzen.csv"), csv("3_kalibrierung.csv")
    konf2, konf3, protokoll = csv("2_konfusionsmatrix.csv"), csv("3_konfusionsmatrix.csv"), js("3_testprotokoll.json")
    if protokoll["pruefsumme"] != fest["pruefsumme"]:
        raise SystemExit("Der Abschlusstest passt nicht zur Festlegung. Zuerst: python studie.py test")

    v, t = "Modellvergleich 2019/20 bis 2023/24", "Abschlusstest 2024/25 und 2025/26"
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
    beste_h = gitter.groupby("H")["log_loss"].min()
    spanne_h = beste_h.max() - beste_h.min()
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
    p3 = csv("3_prognosen.csv")
    heim_prognose, heim_echt = p3["Elo: heim"].mean(), (p3["ausgang"] == "Heimsieg").mean()
    bloecke = [(b, auswahl(d2, FORM, ELO, b).iloc[-1], auswahl(d3, FORM, ELO, b).iloc[-1]) for b in (2, 3, 5)]

    text = f"""# Ergebnisse der historischen Studie

Diese Datei wird vom Code erzeugt (`python studie.py bericht`). Die Methodik steht im [README](README.md).

## Kurz gesagt

**Die Frage:** Bringen Form, Tordifferenz und Heim- bzw. Auswärtsform zusätzlich zur Elo-Stärke etwas?

**Die Antwort:** {"Im Modellvergleich ja." if h2.oben < 0 else "Ein verlässlicher Vorteil ist nicht nachweisbar."} Mit den drei Merkmalen verändert sich der Log Loss im Modellvergleich um {d4(h2.differenz)} (95-%-Intervall {intervall(h2)}) und im Abschlusstest um {d4(h3.differenz)} ({intervall(h3)}). Kleiner ist besser, aber beide Intervalle {"enthalten die Null" if h2.unten < 0 < h2.oben and h3.unten < 0 < h3.oben else "sind unten eingeordnet"}. Nach der vorab festgelegten Regel wählen wir **{live}**.

- **Elo allein ist deutlich besser als einfache Faustregeln.** Im Abschlusstest erreicht es {z3(ges3.log_loss[ELO])}, die Liga-Häufigkeiten kommen auf {z3(ges3.log_loss[LIGA])} und reines Raten auf {z3(ges3.log_loss[GLEICH])}.
- **Der wahrscheinlichste Ausgang trat im Abschlusstest in {pro(ges3.trefferquote[ELO], 1)} der Spiele ein**, im Modellvergleich in {pro(ges2.trefferquote[ELO], 1)}. Der Tipp nach Liga-Häufigkeiten, also immer Heimsieg, lag bei {pro(ges3.trefferquote[LIGA], 1)} und {pro(ges2.trefferquote[LIGA], 1)}.

![Log Loss der vier Modelle in beiden Phasen](ergebnisse/grafiken/modelle.png)

## 1. Elo einstellen (2014/15 bis 2018/19)

Von {ganz(len(gitter))} Kombinationen hatte diese den kleinsten Fehler auf {ganz(wahl["spiele"])} Spielen:

| Einstellung | Gewählt | Bisher | Bedeutung |
|---|---:|---:|---|
| Heimbonus H | **{wahl["H"]}** | {bisher["H"]} | Vorsprung, den das Heimteam in der Elo-Erwartung erhält |
| Anpassungsfaktor K | **{wahl["K"]}** | {bisher["K"]} | Wie stark ein einzelnes Ergebnis das Rating verändert |
| Ratingübernahme r | **{pro(wahl["r"])}** | {pro(bisher["r"])} | Wie viel Abstand zum Ligamittel in die neue Saison mitgeht |

![Bester Log Loss für jeden Wert von H, K und r](ergebnisse/grafiken/parameterwahl.png)

Die Kurven zeigen für jeden Wert den besten Fehler, der mit ihm noch erreichbar war. Je flacher eine Kurve um den gewählten Punkt verläuft, desto weniger kommt es auf den genauen Wert an. Beim Heimbonus unterscheiden sich der beste und der schlechteste Wert nur um {z4(spanne_h)}. Das ist plausibel, weil die Regression einen allgemeinen Heimvorteil ohnehin selbst lernt.

{tabelle(["Rang", "H", "K", "r", "Log Loss", *saisons], [gitterzeile(z) for _, z in gitter.head(5).iterrows()] + [gitterzeile(bz)])}

Die letzte Zeile ist die bisherige Einstellung. Der Abstand zwischen den besten Kombinationen ist so klein, dass er Zufall sein kann.{rand}

## 2. Hilft die Form? (2019/20 bis 2023/24)

Ein negativer Unterschied spricht für Elo + Form, ein positiver für Elo allein.

{saisontabelle(k2, d2)}

{urteil(h2)} **Entscheidung: {live}.** Sie wurde am {fest["festgelegt_am"]} gespeichert, bevor der Abschlusstest lief.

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

Reagiert Elo langsam (kleines K), bleibt mehr Platz für ein eigenes Formmerkmal. Reagiert Elo schneller, steckt die Form schon im Rating. Diese Varianten dienen der Einordnung und ändern die Entscheidung nicht.

### Corona-Saisons

{tabelle(["Gruppe", "Spiele", "Heim / Remis / Gast", "Elo", "Elo + Form", "Unterschied", "95-%-Intervall"],
         [[z.gruppe, ganz(z.spiele), f"{pro(z.anteil_heim)} / {pro(z.anteil_remis)} / {pro(z.anteil_gast)}", z4(z.log_loss_elo), z4(z.log_loss_elo_form), d4(z.differenz), intervall(z)] for z in corona.itertuples()])}

In der Saison 2020/21 sagte Elo im Mittel {pro(geister.prognose_heim_elo, 1)} Heimsiege voraus, tatsächlich waren es {pro(geister.anteil_heim, 1)}. Elo + Form lag bei {pro(geister.prognose_heim_elo_form, 1)}. Beide Modelle haben den Heimvorteil in dieser Saison also überschätzt.

## 3. Abschlusstest (2024/25 und 2025/26)

Einstellungen, Modelle und Regeln standen vorher fest. Vor jeder Saison lernten die Regressionen planmässig neu.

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

- Die Studie zeigt nicht, dass Form im Fussball unwichtig ist. Sie prüft genau diese drei Merkmale zusätzlich zu diesem Elo-Rating.
- Die Intervalle beschreiben die Streuung der vorliegenden Spiele. Die Unsicherheit eines komplett neuen Trainings ist darin nicht enthalten.
- Mit anderen Blocklängen ändert sich das Bild so:

{tabelle(["Wochen pro Block", "Modellvergleich", "Abschlusstest"], [[b, intervall(x), intervall(y)] for b, x, y in bloecke])}

- Die beiden Testsaisons sind jetzt bekannt. Spätere Vergleiche auf diesen Spielen, etwa mit XGBoost, sind nur noch explorativ. Ein neuer unabhängiger Test braucht neue Spiele.

## 6. Dateien

| Datei im Ordner `ergebnisse` | Inhalt |
|---|---|
| `1_parameterwahl_alle.csv` | Alle {ganz(len(gitter))} Kombinationen mit Rang und Saisonwerten |
| `2_festlegung.json` | Entscheidung vor dem Abschlusstest, mit Zeitpunkt und Prüfsumme |
| `2_prognosen.csv`, `3_prognosen.csv` | Alle Einzelprognosen für Modellvergleich und Abschlusstest |
| `2_*.csv`, `3_*.csv` | Kennzahlen, Differenzen, Kalibrierung und Konfusionsmatrizen |
"""
    (plan.WURZEL / "ERGEBNISSE.md").write_text(text, encoding="utf-8")
    print("ERGEBNISSE.md und Grafiken erstellt.")
