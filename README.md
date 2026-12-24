# Premier-League-Spiele vorhersagen

**Wie viel bringen Form, Tordifferenz und Heim- bzw. Auswärtsform zusätzlich zur Elo-Stärke?**

Das Projekt schätzt vor jedem Spiel die Wahrscheinlichkeit für Heimsieg, Unentschieden und Auswärtssieg. Zwei Modelle treten auf denselben Spielen gegeneinander an. Eines kennt nur die Spielstärke der Teams. Das andere kennt zusätzlich ihre jüngsten Ergebnisse.

**[Zur Website mit den Tipps für die nächsten Spiele](https://bence.darvas.ch/epl/)**

Weiter zu den [Regeln der Live-Prognosen](README_Live-Prognosen.md) und den [Ergebnissen der Studie](ERGEBNISSE.md). Eine kurze Zusammenfassung ist das [Paper](website/EPL_Forecast_Paper.pdf) (PDF, Englisch).

> **Versuchsplan v4 · 22. Dezember 2026**  
> Die historische Studie ist gerechnet. Die Resultate stehen in [ERGEBNISSE.md](ERGEBNISSE.md). Nach einer Codeprüfung wurde der Code verbessert, die Zahlen sind gleich geblieben.  
> Der Plan in diesem README stand vorher fest und ist unverändert. Seine Zahlenbeispiele veranschaulichen die Methode.

### Umsetzung

Das Projekt ist mit Python, Pandas und Scikit-learn umgesetzt. XGBoost folgt später als Vergleich ([Abschnitt 10](#abschnitt-10)). Python-Kenntnisse brauchst du zum Lesen nicht.

### Der Versuchsplan auf einen Blick

| Zeitraum | Aufgabe | Was wird entschieden? |
|---|---|---|
| 2000/01 bis 2013/14 | Ratings aufbauen und die erste Regression trainieren | Ausgangslage für die Prognosen |
| 2014/15 bis 2018/19 | Elo-Parameter mit historischen Prognosen auswählen | Heimbonus, Anpassungsfaktor und Ratingübernahme |
| 2019/20 bis 2023/24 | Elo und Elo + Form auf denselben Spielen vergleichen | Bringen die drei zusätzlichen Merkmale einen messbaren Vorteil? |
| 2024/25 und 2025/26 | Beide Modelle abschliessend prüfen | Wie gut hält der Befund auf weiteren Spielen? |

**Warum diese Reihenfolge?** Reagiert Elo zu langsam auf neue Ergebnisse, kann die Form allein deshalb nützlich erscheinen. Wir stimmen das reine Elo-Modell zuerst auf älteren Saisons ab. Dann verwenden beide Modelle dieselben Ratings. So lässt sich der zusätzliche Nutzen der Form beurteilen.

## Die Methodik Schritt für Schritt

Dieser Teil erklärt das ganze Vorgehen in einfacher Sprache. Die genauen Regeln und Formeln stehen in den verlinkten Abschnitten.

**Die Frage:** Wenn wir schon wissen, wie stark zwei Teams sind, hilft es dann noch, ihre aktuelle Form zu kennen? Dafür vergleichen wir ein Modell nur mit Teamstärke und eines mit Teamstärke und Form.

**Schritt 1: Daten holen.** Wir laden alle Premier-League-Spiele seit 2000 mit Datum, Teams und Toren. Dann prüfen wir, ob jede Saison 380 Spiele hat und die Teamnamen einheitlich sind. ([Abschnitt 11](#abschnitt-11))

**Schritt 2: Stichtage festlegen.** Zweimal pro Woche, am Dienstag und am Freitag um Mitternacht, wird eingefroren, was bekannt ist. Der Tipp für Sonntag darf das Ergebnis vom Samstag nicht kennen, sonst würden wir schummeln. ([Abschnitt 2](#abschnitt-2))

**Schritt 3: Teamstärke berechnen (Elo).** In der ersten Saison startet jedes Team mit 1’500 Punkten. Wer gewinnt, bekommt Punkte vom Gegner, bei einer Überraschung mehr. Drei Einstellungen sind offen. ([Abschnitt 3](#abschnitt-3))

- **H:** Wie viel ist der Heimvorteil wert?
- **K:** Wie schnell reagiert die Stärke auf neue Ergebnisse?
- **r:** Wie viel Stärke nimmt ein Team in die neue Saison mit?

**Schritt 4: Aus Stärke werden Wahrscheinlichkeiten.** Die logistische Regression lernt aus alten Spielen, wie oft es bei welchem Stärkeunterschied Heimsieg, Unentschieden oder Auswärtssieg gab. Heraus kommt zum Beispiel 55 %, 25 % und 20 %. ([Abschnitt 5](#abschnitt-5))

**Schritt 5: Fehler messen (Log Loss).** Je mehr Prozent das Modell dem echten Ergebnis gegeben hat, desto kleiner ist der Fehler. Wer sich sicher ist und falsch liegt, wird hart bestraft. ([Abschnitt 6](#abschnitt-6))

**Schritt 6: Elo einstellen (2014/15 bis 2018/19).** Wir probieren 1’250 Kombinationen von H, K und r aus und nehmen die mit dem kleinsten Fehler. Danach bleiben sie fest. ([Abschnitt 7](#abschnitt-7))

**Schritt 7: Die beiden Modelle vergleichen (2019/20 bis 2023/24).** Modell A kennt nur Elo. Modell B kennt zusätzlich die folgenden drei Merkmale. Vor jeder Saison lernen beide neu aus allen früheren Saisons ab 2001/02. ([Abschnitte 4](#abschnitt-4) und [7](#abschnitt-7))

- Punkte aus den letzten fünf Spielen
- Tordifferenz aus den letzten zehn Spielen
- Heimform des einen und Auswärtsform des anderen Teams

**Schritt 8: Den Zufall berücksichtigen.** Wir ziehen 10’000-mal zufällig Gruppen von Spielwochen und schauen, wie stark der Unterschied schwankt. Nur wenn B dabei klar vorne bleibt, wählen wir B. Sonst bleiben wir beim einfacheren Modell A. ([Abschnitt 8](#abschnitt-8))

**Schritt 9: Abschlusstest (2024/25 und 2025/26).** Die Prognosen für diese Saisons werten wir erst aus, wenn alle Entscheidungen feststehen. Sie zeigen, ob das Ergebnis auch auf weiteren Spielen hält. ([Abschnitt 7](#abschnitt-7))

**Schritt 10: Live gehen.** Eine Web-App zeigt Tipps für kommende Spiele. Wie im historischen Test wird der Informationsstand dienstags und freitags um 00:00 Uhr Londoner Zeit eingefroren, jeweils für alle Spiele bis zum nächsten Stichtag. Berechnet und veröffentlicht werden die Prognosen am selben Morgen ab 09:00 Uhr, weil die Datenquelle die Ergebnisse vom Vorabend erst dann enthält. Damit gelten für sie dieselben Bedingungen, und man sieht später ehrlich, wie gut sie waren. Alle Regeln dazu stehen im [README der Live-Prognosen](README_Live-Prognosen.md). ([Abschnitte 2](#abschnitt-2) und [12](#abschnitt-12))

## Inhalt

1. [Der erste Modellvergleich](#abschnitt-1)
2. [Was vor dem Spiel bekannt ist](#abschnitt-2)
3. [Teamstärke mit Elo](#abschnitt-3)
4. [Die drei zusätzlichen Merkmale](#abschnitt-4)
5. [Logistische Regression](#abschnitt-5)
6. [Lernen mit dem Log Loss](#abschnitt-6)
7. [Parameterwahl und Modellvergleich](#abschnitt-7)
8. [Unsicherheit im Modellvergleich](#abschnitt-8)
9. [Ergebnisse lesen](#abschnitt-9)
10. [Spätere Erweiterungen](#abschnitt-10)
11. [Daten und Quellen](#abschnitt-11)
12. [Umsetzung](#abschnitt-12)
13. [Begriffe](#abschnitt-13)

<a id="abschnitt-1" name="abschnitt-1"></a>

## 1. Der erste Modellvergleich

Für jedes Spiel schätzen wir drei Wahrscheinlichkeiten. Zusammen ergeben sie 1.

$$
P_{\text{Heim}} + P_{\text{Unentschieden}} + P_{\text{Gast}} = 1
$$

Ein möglicher Tipp wäre **55 % Heimsieg, 25 % Unentschieden und 20 % Auswärtssieg**.

| Modell | Welche Information erhält es? | Welche Frage beantwortet es? |
|---|---|---|
| Gleichverteilung | Für jeden Ausgang genau ein Drittel | Was erreicht reines Raten? |
| Liga-Häufigkeiten | Anteile der drei Ausgänge im jeweiligen Trainingszeitraum | Wie weit kommen wir mit dem durchschnittlichen Heimvorteil? |
| **Elo** | Multinomiale logistische Regression mit der Elo-Differenz | Was verrät die relative Teamstärke? |
| **Elo + Form** | Dieselbe Regression mit der Elo-Differenz und den drei Merkmalen aus Abschnitt 4 | Was bringen die jüngsten Resultate zusätzlich? |

Der Hauptvergleich ist **Elo + Form gegen Elo**. Beide erhalten dieselben Trainingsspiele und dieselben Elo-Ratings. Sie unterscheiden sich nur in den drei zusätzlichen Merkmalen. Unter den beiden einfachen Referenzen hat die Gleichverteilung immer einen Log Loss von rund 1,099. Die Liga-Häufigkeiten werden vor jeder neuen Saison aus den Trainingsspielen neu geschätzt.

<a id="abschnitt-2" name="abschnitt-2"></a>

## 2. Was vor dem Spiel bekannt ist

Für alle Saisons verwenden wir **zwei feste Prognosezeitpunkte pro Woche**. Dafür genügt das tatsächliche Spieldatum. Die [bei DataHub dokumentierten Saisondateien](https://datahub.io/football/english-premier-league) führen das Feld `Date`. Eine offizielle Spieltagsnummer brauchen wir für die Zuordnung nicht.

| Spiele im Zeitraum | Prognosezeitpunkt in London | Letzte berücksichtigte Ergebnisse |
|---|---|---|
| Dienstag bis Donnerstag | Dienstag, 00:00 Uhr | Bis einschliesslich Montag |
| Freitag bis Montag | Freitag, 00:00 Uhr | Bis einschliesslich Donnerstag |

Es gilt die Ortszeit in London (`Europe/London`) einschliesslich Sommerzeit. Für alle Spiele eines Zeitraums verwenden wir denselben Informationsstand. Es zählen ausschliesslich Partien, die vor dem Stichtag beendet waren. Ist historisch nur das Datum bekannt, behandeln wir die Ergebnisse des Vortags als abgeschlossen.

**Ein Beispiel aus einer englischen Woche**  
Spielt ein Team am Donnerstag und am Sonntag, darf das Donnerstagsergebnis in die Sonntagsprognose einfliessen. Spielt es am Freitag und am Montag, werden beide Tipps bereits am Freitag um Mitternacht festgehalten. Der Freitagsausgang kann den Montagstipp daher nicht mehr verändern.

- **Mehrere Spiele desselben Teams.** Wir speichern zuerst sämtliche Prognosen des Zeitraums. Für den nächsten Stichtag schreiben wir die Ratings und Formwerte anschliessend in der tatsächlichen Spielreihenfolge fort. Dabei baut jedes Elo-Update auf dem vorherigen auf.
- **Nachholspiele.** Ausschlaggebend ist das neue Spieldatum. Eine verschobene Partie erhält für den neuen Zeitraum eine neue Prognose. Der frühere Tipp bleibt als verschoben markiert. Gewertet wird die Partie genau einmal.
- **Leere Zeiträume.** Ohne Spiele gibt es keine Prognose und keine Änderung der Ratings.
- **Training.** Auch für jede historische Trainingszeile rekonstruieren wir den Informationsstand zu Beginn ihres Zeitraums. Mittelwerte und Standardabweichungen zur Skalierung bestimmen wir ausschliesslich aus den jeweiligen Trainingszeilen.

**Kontrolltest vor der Auswertung**  
Wir ändern probeweise das Ergebnis eines Freitagsspiels. Alle früheren Prognosen und alle Tipps bis einschliesslich Montag müssen gleich bleiben. Erst ab Dienstag darf sich die Änderung auswirken.

<a id="abschnitt-3" name="abschnitt-3"></a>

## 3. Teamstärke mit Elo

Jedes Team hat eine Punktzahl $R$ für seine Stärke. Wir verwenden die logistische Variante des Elo-Systems. Vor einem Spiel vergleichen wir die Ratings. Danach aktualisieren wir sie anhand des tatsächlichen Ergebnisses.

### A. Vorsprung berechnen

$$
d = (R_{\text{Heim}} + H) - R_{\text{Gast}}
$$

Der Heimbonus $H$ gibt an, wie viele Elo-Punkte wir dem Heimteam beim Berechnen der Erwartung vorübergehend gutschreiben. Der ausgewählte Wert ergibt sich aus dem Vergleich in Abschnitt 7.

Bei zwei gleich starken Teams beträgt die Erwartung $E$ für das Heimteam ohne Bonus 0,50. Ein beispielhafter Bonus von 60 Punkten erhöht sie auf rund 0,59.

### B. Erwartung berechnen

$$
E = \frac{1}{1 + 10^{-d/400}}
$$

| Vorsprung $d$ | Verhältnis Heim : Gast | Erwartung $E$ |
|---:|:---:|:---:|
| 0 | 1 : 1 | 0,50 |
| 60 | 1,4 : 1 | 0,59 |
| 160 | 2,5 : 1 | 0,72 |
| 400 | 10 : 1 | 0,91 |

$E$ ist keine reine Siegwahrscheinlichkeit, denn ein Unentschieden zählt darin als halber Sieg. Die drei Ausgänge trennt erst das Modell in Abschnitt 5.

### C. Nach dem Spiel anpassen

$$
R_{\text{neu}} = R_{\text{alt}} + K \cdot (S - E)
$$

Der Anpassungsfaktor $K$ bestimmt, wie stark ein einzelnes Ergebnis das Rating verändert. Für $S$ setzen wir bei einem Sieg 1 ein, bei einem Unentschieden 0,5 und bei einer Niederlage 0. Das Gastteam verliert genau so viele Punkte, wie das Heimteam gewinnt, und umgekehrt.

### Rechenbeispiel

Das Heimteam hat 1’600 Punkte, das Gastteam 1’500. Nur für diese Beispielrechnung verwenden wir $H = 60$ und $K = 20$.

Der Vorsprung beträgt $d = (1600 + 60) - 1500 = 160$. Daraus folgt $E \approx 0{,}72$.

| Ergebnis | $S$ | Änderung für das Heimteam |
|---|:---:|:---:|
| Heimsieg | 1 | +5,7 |
| Unentschieden | 0,5 | −4,3 |
| Auswärtssieg | 0 | −14,3 |

Ein erwarteter Sieg bringt wenig, eine überraschende Niederlage kostet viel.

### Woher kommt die Formel?

Bei 400 Punkten Vorsprung nehmen wir ein Verhältnis der Erwartungen von 10 zu 1 an.

$$
\frac{E}{1 - E} = 10^{d/400}
$$

Das lösen wir nach $E$ auf.

Wir multiplizieren beide Seiten mit $(1 - E)$.

$$
E = 10^{d/400} \cdot (1 - E)
$$

Dann fassen wir alle Terme mit $E$ auf einer Seite zusammen.

$$
E \cdot \left(1 + 10^{d/400}\right) = 10^{d/400}
$$

Wir teilen durch die Klammer.

$$
E = \frac{10^{d/400}}{1 + 10^{d/400}}
$$

Zum Schluss teilen wir Zähler und Nenner durch $10^{d/400}$.

$$
E = \frac{1}{1 + 10^{-d/400}}
$$

### Wie stark hängt das Ergebnis von K ab?

Elo berücksichtigt bereits die jüngsten Resultate. Bei einem kleinen $K$ reagiert das Rating langsam. Dann könnte ein separates Formmerkmal besonders hilfreich erscheinen. Bei einem grossen $K$ verändert jedes neue Ergebnis die Einschätzung der Teamstärke stärker.

| Anpassungsfaktor | Reaktion auf das Ergebnis | Elo-Änderung bei einer Heimniederlage im Beispiel |
|---|---|---|
| $K = 10$ | Langsamere Anpassung | −7,2 Punkte |
| $K = 20$ | Mittlere der drei Beispielvarianten | −14,3 Punkte |
| $K = 30$ | Schnellere Anpassung | −21,5 Punkte |

Die Tabelle hält den Heimbonus im Beispiel bei 60 Punkten und verwendet die ungerundete Erwartung. So ist nur der Einfluss von $K$ sichtbar. Für die spätere Auswahl variieren wir alle drei Parameter gemeinsam.

### Start und Saisonwechsel

| Zeitpunkt | Berechnung |
|---|---|
| Saison 2000/01 | Alle Teams starten bei 1’500. Die Saison baut die ersten Ratings und Formwerte auf. |
| Verbleibende Teams | Der Übernahmefaktor $r$ bestimmt, welcher Anteil des Abstands zum Ligamittel erhalten bleibt. |
| Aufsteiger | Sie starten beim mittleren Schlussrating der drei Absteiger aus der Vorsaison. |

Für ein verbleibendes Team mit Schlussrating $R_{\text{alt}}$ und dem mittleren Schlussrating aller Teams der abgelaufenen Saison $\bar R$ gilt

$$
R_{\text{Start}} = \bar R + r \cdot (R_{\text{alt}} - \bar R).
$$

Bei einem Ligamittel von 1’500 und einem Schlussrating von 1’700 ergeben sich für $r = 0$ genau 1’500 Punkte, für $r = 0{,}75$ genau 1’650 und für $r = 1$ wieder 1’700. Die Regel für Aufsteiger gilt unabhängig von $r$.

Die anfänglichen 1’500 Punkte bestimmen den gemeinsamen Ausgangswert. Die Basis 10 und der Abstand 400 legen die Elo-Skala fest. Diese Konventionen bleiben in allen Durchläufen gleich.

<a id="abschnitt-4" name="abschnitt-4"></a>

## 4. Die drei zusätzlichen Merkmale

Alle Werte werden als **Heimteam minus Gastteam** berechnet. Die Eingabe des Elo-Modells ist die reine Ratingdifferenz vor dem Spiel. Die Regression kann auch bei gleicher Elo-Stärke unterschiedliche Wahrscheinlichkeiten für Heim- und Auswärtssieg schätzen. Der Heimbonus aus Abschnitt 3 betrifft die Aktualisierung der Ratings.

| Eingabe | Berechnung je Team |
|---|---|
| Basis · Elo | Letztes verfügbares Rating vor dem Stichtag |
| 1 · Form | Summe der Punkte aus den letzten fünf Premier-League-Spielen. Ein Sieg zählt drei, ein Remis einen und eine Niederlage null Punkte. |
| 2 · Tordifferenz | Erzielte minus kassierte Tore aus den letzten zehn Ligaspielen, geteilt durch zehn |
| 3 · Heim- und Auswärtsform | Punkte pro Spiel aus den letzten fünf Heimspielen des Heimteams bzw. den letzten fünf Auswärtsspielen des Gastteams |

Holt das Heimteam in fünf Ligaspielen elf Punkte und das Gastteam sieben, beträgt die Formdifferenz +4. Für das dritte Merkmal zählen nur die Spiele am jeweiligen Spielort. Dort können dieselben Teams ganz anders abschneiden.

Die Zeitfenster laufen für verbleibende Teams über den Saisonwechsel weiter. Bei Aufsteigern beginnt die Serie neu. Fehlende Spiele werden mit dem passenden Ligamittel der abgeschlossenen Vorsaison ergänzt, bei Merkmal 3 getrennt nach Heim und Auswärts. Wir speichern zusätzlich, wie viele Spiele tatsächlich vorlagen.

Zur Einordnung rechnen wir im Modellvergleich von 2019/20 bis 2023/24 drei weitere Varianten. Aus dem vollständigen Modell entfernen wir jeweils genau eines der drei Merkmale. So zeigt sich, ob etwa die allgemeine Form noch etwas beiträgt, wenn die beiden anderen Kennzahlen bereits vorliegen. Diese Zusatzvergleiche ändern die Leitfrage nicht.

<a id="abschnitt-5" name="abschnitt-5"></a>

## 5. Logistische Regression

### A. Ein Wert pro Ausgang

Für jeden Ausgang $k$ (Heimsieg, Unentschieden oder Gastsieg) berechnet das Modell einen Wert. Dabei steht $x_1$ für die Elo-Differenz. Die Eingaben $x_2$, $x_3$ und $x_4$ entsprechen den drei zusätzlichen Merkmalen in der Reihenfolge aus Abschnitt 4.

$$
z_k = b_k + w_{k1} \cdot x_1 + w_{k2} \cdot x_2 + w_{k3} \cdot x_3 + w_{k4} \cdot x_4
$$

- Die **Gewichte** $w$ sagen, wie stark ein Merkmal für diesen Ausgang zählt.
- Der **Grundwert** $b_k$ gilt, wenn alle standardisierten Merkmale null sind. Das entspricht den durchschnittlichen Differenzen im Training. Damit kann das Modell auch einen allgemeinen Heimvorteil abbilden.

Das Modell lernt die Gewichte und Grundwerte aus alten Spielen. In der reinen Elo-Variante entfallen die letzten drei Terme.

### B. Werte in Wahrscheinlichkeiten umrechnen

Die $z$-Werte können negativ sein. Die Softmax-Funktion wandelt sie in positive Wahrscheinlichkeiten um, die sich zu 1 addieren.

$$
P_k = \frac{e^{z_k}}{e^{z_{\text{Heim}}} + e^{z_{\text{Remis}}} + e^{z_{\text{Gast}}}}
$$

### Rechenbeispiel

Für die Summe und die folgenden Rechenschritte verwenden wir ungerundete Werte.

| Ausgang | $z$ | $e^z$ | geteilt durch die Summe 4,04 |
|---|:---:|:---:|:---:|
| Heimsieg | 0,8 | 2,23 | **55 %** |
| Unentschieden | 0 | 1,00 | **25 %** |
| Auswärtssieg | −0,2 | 0,82 | **20 %** |

### Warum nicht linear?

Eine lineare Regression kann Werte wie −0,3 oder 1,4 liefern. Wir verwenden die multinomiale logistische Regression, weil sie für alle drei Ausgänge zusammen gültige Wahrscheinlichkeiten liefert.

Für beide Modelle standardisieren wir die Eingaben mit den Mittelwerten und Standardabweichungen der Trainingsdaten. Für die erste Version verwenden wir dieselbe L2-Regularisierung mit C = 1. Sie begrenzt sehr grosse Gewichte, wenn etwa Elo und Form ähnliche Informationen liefern.

<a id="abschnitt-6" name="abschnitt-6"></a>

## 6. Lernen mit dem Log Loss

Der Fehler eines einzelnen Spiels hängt von der Wahrscheinlichkeit ab, die das Modell dem **tatsächlichen** Ergebnis gegeben hat.

$$
\text{Fehler} = -\ln(P_{\text{echt}})
$$

Mit den ungerundeten Wahrscheinlichkeiten aus Abschnitt 5 ergeben sich folgende Fehler.

| Tatsächliches Ergebnis | Vorhergesagt | Fehler |
|---|:---:|:---:|
| Heimsieg | 55 % | 0,60 |
| Unentschieden | 25 % | 1,40 |
| Auswärtssieg | 20 % | 1,60 |

Sehr selbstsichere Fehlprognosen fallen stark ins Gewicht. Der Log Loss $L$ ist der Durchschnitt über alle $N$ Spiele.

$$
L = -\frac{1}{N} \sum_{i=1}^{N} \ln(P_{i,\text{echt}})
$$

Beim Training minimieren wir den Log Loss zusammen mit der L2-Strafe für grosse Gewichte. Für den Vergleich auf neuen Spielen berichten wir den mittleren Log Loss ohne diese Strafe.

<a id="abschnitt-7" name="abschnitt-7"></a>

## 7. Parameterwahl und Modellvergleich

### A. Welche Werte stehen zur Auswahl?

Wir prüfen alle Kombinationen der folgenden drei Einstellungen. Dieses Verfahren heisst **Grid Search**. Die Bereiche sind vorab festgelegte Suchgrenzen. Welche Kombination ausgewählt wird, hängt von den Prognosen auf den dafür reservierten Saisons ab.

| Parameter | Kandidaten | Anzahl |
|---|---|---:|
| Heimbonus $H$ | 0 bis 120 Elo-Punkte in Schritten von 5 | 25 |
| Anpassungsfaktor $K$ | 5 bis 50 in Schritten von 5 | 10 |
| Ratingübernahme $r$ | 0 %, 25 %, 50 %, 75 %, 100 % | 5 |

Die 250 Paare aus $H$ und $K$ ergeben mit fünf Übernahmefaktoren **1’250 Kombinationen**. Die bisherige Einstellung mit 60 Punkten, 20 und 75 % ist eine davon. Sie bleibt als Vergleichswert im Bericht.

### B. Wie wird die Kombination ausgewählt?

In dieser Phase erhält die multinomiale logistische Regression als einzige Eingabe die Elo-Differenz. Sie schätzt die Wahrscheinlichkeiten für alle drei Ausgänge. Wir bewerten diese Wahrscheinlichkeiten mit dem Log Loss aus Abschnitt 6. Die Elo-Erwartung $E$ allein würde Sieg und Remis nicht getrennt abbilden.

| Durchlauf | Training der Elo-Regression | Saison für die Parameterwahl |
|---|---|---|
| 1 | 2001/02 bis 2013/14 | 2014/15 |
| 2 | 2001/02 bis 2014/15 | 2015/16 |
| 3 | 2001/02 bis 2015/16 | 2016/17 |
| 4 | 2001/02 bis 2016/17 | 2017/18 |
| 5 | 2001/02 bis 2017/18 | 2018/19 |

1. **Ratings aufbauen.** Für jede Kombination berechnen wir ab 2000/01 die gesamte Elo-Historie in zeitlicher Reihenfolge neu. Die erste Saison liefert nur die Ausgangsdaten. Auch Aufsteiger und Saisonwechsel werden für jede Kombination neu berechnet.
2. **Pro Saison neu trainieren.** Wir schätzen die Regression und die Skalierung ausschliesslich mit den Daten der mittleren Tabellenspalte. Die Gewichte bleiben während der folgenden Saison gleich. Elo wird jeweils zum nächsten Prognosezeitpunkt fortgeschrieben.
3. **Prognosefehler messen.** Für jede Kombination sammeln wir bei vollständigen Daten 1’900 Prognosen aus fünf Saisons. Alle Kandidaten werden auf denselben Partien bewertet. Jedes Spiel geht genau einmal in den Mittelwert ein.
4. **Auswahl festhalten.** Wir wählen die Kombination mit dem niedrigsten ungerundeten mittleren Log Loss. Bei exaktem Gleichstand gewinnt die Kombination mit dem kleineren $K$, danach dem kleineren $H$ und schliesslich dem kleineren $r$. Diese Reihenfolge dient nur der Reproduzierbarkeit.

Für die Auswahl gilt damit

$$
(H^*, K^*, r^*) =
\underset{(H,K,r)\,\in\,\mathcal{G}}{\operatorname{argmin}}
\left[-\frac{1}{N}\sum_{i=1}^{N}\ln p_{i,\text{tatsächlicher Ausgang}}(H,K,r)\right].
$$

Dabei ist $\mathcal{G}$ die Menge der 1’250 Kombinationen und $N$ die Zahl der gemeinsam ausgewerteten Spiele. Eine kleine Differenz zwischen den besten Kombinationen kann Zufall sein. Deshalb zeigen wir die fünf besten Kombinationen, ihre Saisonwerte und die bisherige Einstellung. Liegt ein gewählter Wert am Rand des Suchbereichs, kennzeichnen wir das im Bericht.

**Ab der Saison 2019/20 stehen die drei Einstellungen fest.** Die Ergebnisse der Parametersuche beschreiben, wie die Auswahl zustande kam. Die spätere Prognosequalität beurteilen wir auf den nachfolgenden Saisons.

### C. Bringen die Formmerkmale zusätzliche Information?

Für beide Modelle verwenden wir dieselbe ausgewählte Kombination $(H^*, K^*, r^*)$. Zu Beginn jeder Saison lernen sie ihre Regressionsgewichte erneut. Während der Saison werden nur die Ratings und Formmerkmale nach den Regeln aus Abschnitt 2 aktualisiert.

| Durchlauf | Training der Regression | Vorhergesagte Saison | Zweck |
|---|---|---|---|
| 1 | 2001/02 bis 2018/19 | 2019/20 | Validierung, zusätzlich vor und nach der Pause getrennt |
| 2 | 2001/02 bis 2019/20 | 2020/21 | Validierung, separat ausgewiesen |
| 3 | 2001/02 bis 2020/21 | 2021/22 | Validierung |
| 4 | 2001/02 bis 2021/22 | 2022/23 | Validierung |
| 5 | 2001/02 bis 2022/23 | 2023/24 | Validierung |
| Test A | 2001/02 bis 2023/24 | **2024/25** | Abschlusstest |
| Test B | 2001/02 bis 2024/25 | **2025/26** | Abschlusstest mit planmässigem Neutraining |

Bei vollständigen Daten umfasst der Modellvergleich erneut 1’900 Spiele. Diese Spiele liegen vollständig nach der Parameterwahl. Der Abschlusstest umfasst weitere 760 Spiele. Für Gesamtwerte zählt jedes Spiel gleich viel.

### D. Wie empfindlich ist der Vergleich gegenüber K?

Wir wiederholen den Modellvergleich der fünf Validierungssaisons mit $K = 10$, $K = 20$ und $K = 30$. Der ausgewählte Heimbonus $H^*$ und der Übernahmefaktor $r^*$ bleiben dabei konstant. Wenn $K^*$ bereits einer dieser Werte ist, genügt dieser Durchlauf einmal.

Für jede Variante berechnen wir alle Ratings neu und trainieren beide Regressionen auf denselben Spielen. Wir vergleichen die Richtung und Grösse der Log-Loss-Differenz sowie die Intervalle aus Abschnitt 8. Alle Varianten verwenden dieselben gezogenen Wochen. Für die Modellwahl zählt allein der Vergleich mit $(H^*, K^*, r^*)$.

Auch die Zeitfenster von fünf und zehn Spielen sind Annahmen. Alternative Fenster können wir später separat untersuchen. Für den Hauptvergleich gelten die Definitionen aus Abschnitt 4.

### Was ändert sich in den Corona-Saisons?

Am 17. Juni 2020 nahm die Premier League den Spielbetrieb ohne Publikum wieder auf. Auch 2020/21 fanden die meisten Partien vor leeren Rängen statt. In dieser Saison gab es mehr Auswärts- als Heimsiege. Daraus allein lässt sich der Einfluss der Zuschauer nicht isolieren.

Die fünf Saisons bleiben in der Hauptauswertung. Zusätzlich berichten wir für die folgenden Gruppen jeweils Spielzahl, Heim-, Remis- und Auswärtssieganteil, die beiden Log-Loss-Werte und deren Differenz mit Unsicherheitsintervall.

| Gruppe | Zweck |
|---|---|
| 2019/20 vor der Pause und ab 17. Juni 2020, getrennt | Spielbetrieb mit und ohne Publikum innerhalb derselben Saison vergleichen |
| 2020/21 für sich | Prüfen, ob die Modelle in dieser Spielzeit die Heimsiegchance systematisch überschätzen |
| 2021/22 bis 2023/24 gemeinsam | Prüfen, ob die Richtung des Modellvergleichs auch ohne die ersten beiden Validierungssaisons erhalten bleibt |

Um die Prognosen für 2020/21 zu beurteilen, vergleichen wir die mittlere prognostizierte Heimsiegchance mit dem tatsächlichen Heimsieganteil. Die Trainingshistorie bleibt bei allen Zusatzanalysen unverändert. Damit beantworten wir, wie sich die Auswertung bei anderer Spielauswahl verändert.

### Wann werden die beiden Testsaisons ausgewertet?

Vor Test A dokumentieren wir die bereits gewählte Elo-Kombination, beide Modellvarianten, die Auswertungsregeln und die Entscheidung für den späteren Live-Einsatz. Für Test B trainieren wir die Regressionen mit den Daten bis einschliesslich 2024/25 neu. Die Elo-Parameter bleiben unverändert. Wir öffnen beide Testberichte erst danach und veröffentlichen den Hauptvergleich auch dann, wenn Elo allein gewinnt.

<a id="abschnitt-8" name="abschnitt-8"></a>

## 8. Unsicherheit im Modellvergleich

Ein Spiel liefert für jedes Modell einen Fehler. Wir vergleichen die Fehler **auf derselben Partie**. So hat eine ungewöhnlich schwere Runde für beide Modelle dasselbe Gewicht.

$$
\Delta = \frac{1}{N}\sum_{i=1}^{N}\left(\ell_{i,\text{Elo + Form}}-\ell_{i,\text{Elo}}\right)
$$

Ein negativer Wert spricht für die zusätzlichen Merkmale. Bei allen weiteren Modellvergleichen gilt dieselbe Reihenfolge, also Kandidat minus Vergleichsmodell.

### Ein 95-%-Intervall für jede Differenz im Modellvergleich

Einzelne Spiele sind miteinander verbunden. Dieselben Teams treten erneut an, und die Formwerte zweier aufeinanderfolgender Wochen überschneiden sich. Deshalb ziehen wir beim **gepaarten Block-Bootstrap** ganze Abschnitte des Spielplans.

1. Für die Unsicherheitsrechnung fassen wir jeweils beide Prognosezeiträume zu einer Spielwoche von Dienstag bis Montag zusammen. Wir berücksichtigen Wochen mit mindestens einem Spiel. Die Vorhersagen aller Modelle für dieselbe Partie bleiben zusammen.
2. Wir ziehen mit Zurücklegen Blöcke von drei aufeinanderfolgenden Spielwochen. Jede Woche kann Startwoche sein. Am Ende eines Abschnitts wird am Anfang desselben Abschnitts fortgesetzt. Saisongrenzen und die Unterbrechung 2019/20 werden nie überquert.
3. Pro Abschnitt ziehen wir bis zur ursprünglichen Zahl an Spielwochen und kürzen den letzten Block entsprechend. Dann berechnen wir die mittlere Differenz über alle gezogenen Spiele. Für einen Gesamtvergleich wird jeder Abschnitt separat gezogen. Die Abschnittsmittel werden mit ihren ursprünglichen Spielanteilen gewichtet.
4. Wir wiederholen das 10’000-mal mit Startwert 42 für den Zufallszahlengenerator. Das 2,5- und das 97,5-Prozent-Quantil bilden das Intervall. Mit zwei und fünf Wochen pro Block prüfen wir, ob sich die Schlussfolgerung ändert.

Die Blocklängen sind vorab gewählte Annahmen. In kurzen Abschnitten wie der Phase nach dem Neustart gibt es nur wenige unterschiedliche Wochen. Entsprechend vorsichtig lesen wir die Intervalle. Sie beschreiben die Streuung der vorliegenden Prognosefehler bei fest trainierten Modellen. Die Unsicherheit eines komplett neuen Trainings erfassen sie nicht.

### Entscheidungsregel für 2019/20 bis 2023/24

| 95-%-Intervall für die mittlere Differenz über alle fünf Saisons | Schlussfolgerung und Modellwahl |
|---|---|
| Vollständig unter null | Der Vergleich spricht für Elo + Form. Wir wählen das erweiterte Modell. |
| Enthält null | Die Daten lassen die Richtung offen. Wir behalten das einfachere Elo-Modell. |
| Vollständig über null | Der Vergleich spricht für Elo. Wir behalten das Elo-Modell. |

In einem **fiktiven Beispiel** erreicht Elo 1,012 und Elo + Form 1,006. Die Differenz beträgt −0,006. Bei einem Intervall von −0,015 bis +0,003 bleibt offen, welches Modell verlässlicher ist. Das Intervall belegt auch keine Gleichwertigkeit. Für die Praxis zeigen wir deshalb immer die Grösse des Unterschieds.

Die Entscheidung stützt sich auf die vorab ausgewählte Elo-Kombination und drei Spielwochen pro Bootstrap-Block. Die Varianten mit anderen Werten für $K$, die Einzelmerkmale und die Corona-Teilauswertungen dienen der Einordnung. Die Testsaisons zeigen anschliessend, ob sich der Befund auf neuen Daten wiederholt.

<a id="abschnitt-9" name="abschnitt-9"></a>

## 9. Ergebnisse lesen

Der Bericht trennt die vier Phasen. So ist ersichtlich, welche Ergebnisse bereits für eine Entscheidung verwendet wurden.

| Auswertung | Was der Bericht zeigt |
|---|---|
| Parameterwahl 2014/15 bis 2018/19 | Ausgewählte Werte für $H$, $K$ und $r$, Log Loss je Saison, fünf beste Kombinationen und bisherige Einstellung |
| Modellvergleich 2019/20 bis 2023/24 | Pro Saison und insgesamt die Anzahl Spiele, den Log Loss beider Modelle, die Differenz, ihr 95-%-Intervall und die Modellwahl |
| Abschlusstest 2024/25 und 2025/26 | Dieselben Kennzahlen für beide Modelle, einzeln und zusammen, bei unveränderter Auswahl |
| Live-Prognosen | Nur vorab gespeicherte Tipps mit Zeitstempel und Modellversion |

Für Modellvergleich und Abschlusstest berichten wir zusätzlich den Abstand zu beiden einfachen Referenzen.

| Ergänzende Kennzahl | Was lässt sich daraus lernen? |
|---|---|
| Brier Score | Für jeden Ausgang wird die Abweichung der Wahrscheinlichkeit vom Ergebnis (0 oder 1) quadriert. Die drei Werte werden pro Spiel addiert und dann über alle Spiele gemittelt. Kleinere Werte sind besser. |
| Kalibrierung | Für Heim, Remis und Gast vergleichen wir getrennt die mittlere Prognose mit dem beobachteten Anteil in Zehn-Prozentpunkt-Gruppen. Jede Gruppe erhält eine Spielzahl. |
| Trefferquote | Wie oft war der wahrscheinlichste Ausgang richtig? Bei Gleichstand teilen die gleichauf liegenden Tipps den möglichen Punkt. |
| Konfusionsmatrix | Wie oft wird beispielsweise ein Remis als Heimsieg oder als Auswärtssieg eingeordnet? Bei Gleichstand teilen wir das Gewicht entsprechend auf. |

Wenn ein Modell bei 100 Spielen im Mittel 60 % für einen Heimsieg ausgibt und 48 Heimteams gewinnen, liegt es in dieser Gruppe um 12 Prozentpunkte zu hoch. Eine gute Trefferquote allein würde diese Abweichung nicht zeigen.

<a id="abschnitt-10" name="abschnitt-10"></a>

## 10. Spätere Erweiterungen

Im nächsten Schritt vergleichen wir **XGBoost** mit der erweiterten Regression. Beide erhalten dieselben Eingaben, Spiele und Stichtage. Damit prüfen wir etwa, ob Form besonders viel über den Ausgang verrät, wenn die Teams ähnlich stark sind.

Erst danach ergänzen wir weitere Daten und vergleichen die Ergebnisse mit dem Markt.

- **Expected Goals.** xG und xGA beschreiben die Qualität der eigenen und zugelassenen Torchancen. Wir testen den Durchschnitt der letzten zehn Spiele. Wenn xG erst später verfügbar ist, trainieren und testen wir die Varianten mit und ohne xG auf genau demselben kürzeren Zeitraum.
- **Buchmacherquoten.** Wir verwenden nur Quoten, die am Prognosestichtag bereits vorlagen. Zur proportionalen Bereinigung der Marge teilen wir jeden Kehrwert der Dezimalquote durch die Summe der drei Kehrwerte. Aus 2,00, 3,50 und 4,00 werden für Heim, Remis und Gast rund 48,3 %, 27,6 % und 24,1 %. Markt und Modell werden auf denselben Spielen verglichen.
- **Weitere Daten.** Ruhetage, Verletzungen und Sperren kommen erst infrage, wenn der damalige Informationsstand zuverlässig rekonstruierbar ist.

Sind die Ergebnisse der beiden Testsaisons bereits bekannt, kennzeichnen wir spätere Vergleiche auf diesen Spielen als explorativ. Ein neuer unabhängiger Test braucht weitere, bisher ungenutzte Spiele.

<a id="abschnitt-11" name="abschnitt-11"></a>

## 11. Daten und Quellen

| Quelle | Verwendung |
|---|---|
| [football-datasets](https://github.com/datasets/football-datasets) und [DataHub](https://datahub.io/football/english-premier-league) | Premier-League-Ergebnisse für 2000/01 bis 2025/26 und Beschreibung der Datums- und Ergebnisfelder |
| [FPL-Core-Insights](https://github.com/olbauday/FPL-Core-Insights) | Spielplan und Ergebnisse der laufenden Saison 2026/27. Die Elo-Ratings berechnen wir selbst. |
| Premier League · [Pandemie und Spielbetrieb](https://www.premierleague.com/en/news/1682374) und [Saison 2020/21](https://www.premierleague.com/en/news/2165807) | Neustart, Zuschauerbeschränkungen und Verteilung der Spielausgänge |
| [Wunderlich & Memmert, 2018](https://doi.org/10.1371/journal.pone.0198668) | Beispiel für die Auswahl von Elo-Parametern anhand des Prognosefehlers im Fussball |
| [Hyndman & Athanasopoulos, Zeitreihenvalidierung](https://otexts.com/fpp3/tscv.html) | Prognosen mit einem schrittweise wachsenden Trainingszeitraum |
| [Shalizi, Abschnitt 23.5.2](https://www.stat.cmu.edu/~cshalizi/ADAfaEPoV/ADAfaEPoV.pdf#page=544) | Grundidee und zirkuläre Variante des Block-Bootstraps |

Die Suchgrenzen, die fünf Werte für die Ratingübernahme und die Zeitaufteilung sind Entscheidungen für dieses Projekt. Sie sind keine aus der Literatur übernommenen Optimalwerte.

<a id="abschnitt-12" name="abschnitt-12"></a>

## 12. Umsetzung

- [x] Datenstand sichern. Teamnamen, tatsächliche Spieltermine, Nachholspiele und die erwarteten 380 Partien pro Saison prüfen.
- [x] Jedem Spiel anhand seines Datums den Dienstag oder Freitag zuordnen, an dem sein Prognosezeitraum beginnt. Den Kontrolltest aus Abschnitt 2 durchführen.
- [x] Für 2014/15 bis 2018/19 alle 1’250 Kombinationen mit der reinen Elo-Regression auswerten.
- [x] Die gewählten Werte für $H$, $K$ und $r$ samt Rangliste und Saisonwerten dokumentieren. Die Auswahl vor dem Modellvergleich abschliessen.
- [x] Für 2019/20 bis 2023/24 die beiden einfachen Referenzen, Elo und Elo + Form vergleichen. Für beide Regressionen dieselbe Elo-Historie verwenden.
- [x] Die zusätzlichen Durchläufe mit $K = 10$, $K = 20$ und $K = 30$ getrennt berichten.
- [x] Unsicherheitsintervalle, Corona-Auswertungen und Kalibrierung prüfen. Die Entscheidung für den Live-Einsatz dokumentieren.
- [x] Den festgelegten Vergleich in beiden Testsaisons ausführen und die Ergebnisse gemeinsam veröffentlichen.
- [ ] Die Live-Prognosen nach den [festgelegten Regeln](README_Live-Prognosen.md) veröffentlichen: Informationsstand dienstags und freitags um 00:00 Uhr, Veröffentlichung am selben Morgen ab 09:00 Uhr Londoner Zeit. Für jede Partie Spielkennung, Zeitpunkt, Modellversion und alle drei Wahrscheinlichkeiten speichern. Rückwirkende Berechnungen von live veröffentlichten Tipps trennen.
- [ ] Den Einsatz von KI bei der Entwicklung im GitHub-Projekt dokumentieren und anschliessend die Erweiterungen aus Abschnitt 10 prüfen.

### Code ausführen

Nötig ist Python 3.12 oder neuer. Die Spieldaten liegen im Ordner `daten` bei ([Herkunft](daten/QUELLE.md)).

```
pip install -r requirements.txt
python -m pytest
python studie.py
```

Der zweite Befehl führt die Kontrolltests aus, darunter den Test aus Abschnitt 2. Der dritte rechnet die ganze Studie und schreibt [ERGEBNISSE.md](ERGEBNISSE.md). Das dauert weniger als eine Minute.

| Datei | Aufgabe |
|---|---|
| `studie.py` | Führt Parameterwahl, Modellvergleich, Abschlusstest und Bericht der Reihe nach aus |
| `epl/plan.py` | Alle Festlegungen aus diesem README in Zahlen |
| `epl/daten.py` | Spiele laden, prüfen und den Stichtagen zuordnen (Abschnitt 2) |
| `epl/elo.py` | Teamstärke (Abschnitt 3) |
| `epl/merkmale.py` | Form, Tordifferenz, Heim- und Auswärtsform (Abschnitt 4) |
| `epl/modelle.py` | Regression und einfache Referenzen (Abschnitte 1 und 5) |
| `epl/bewertung.py` | Log Loss und weitere Kennzahlen (Abschnitte 6 und 9) |
| `epl/bootstrap.py` | Unsicherheitsintervalle (Abschnitt 8) |
| `epl/nachweis.py` | Prüft, ob gespeicherte Entscheidungen zu Methode und Daten passen, und archiviert Testläufe |
| `epl/bericht.py`, `epl/grafiken.py` | Bericht und Grafiken |
| `tests/test_methode.py` | Kontrolltests zur Methode |
| `tests/test_ablauf.py` | Tests für Nachweis, Export und Bericht |

Der Code für kommende Spiele liegt getrennt davon in `tippliste.py`, `automatik.py` und den Ordnern `live` und `website`. Er ist im [README der Live-Prognosen](README_Live-Prognosen.md#abschnitt-10) beschrieben.

Parameterwahl und Entscheidung werden mit einer Kennung gespeichert. Sie umfasst die gewählten Werte, das Modell, die Regel, das Intervall sowie den Stand von Methode und Daten. Jeder Schritt bricht ab, wenn eine Angabe geändert wurde oder veraltet ist.

Ein abgeschlossener Testlauf wird nie überschrieben. Ändert sich die Methode oder die Entscheidung, kommt er zuerst in den Ordner `archiv`. Dort liegt auch der erste Testlauf vom 22. Dezember 2026 mit seinem ursprünglichen Code. Kennungen und Zeitpunkte decken Versehen auf, sind aber kein Beweis nach aussen. Dafür müsste eine Festlegung vor dem Test veröffentlicht werden, zum Beispiel als Commit auf GitHub.

Der Code wurde mit KI (Claude) geschrieben.

<a id="abschnitt-13" name="abschnitt-13"></a>

## 13. Begriffe

| Begriff | Bedeutung |
|---|---|
| Elo | Punktzahl für die Spielstärke eines Teams, die nach einem Spiel aktualisiert wird |
| Heimbonus H | Berücksichtigt den Heimvorteil bei der Erwartung, mit der wir die Ratings aktualisieren. |
| Anpassungsfaktor K | Bestimmt, wie stark eine Abweichung vom erwarteten Ergebnis das Elo-Rating verändert. |
| Ratingübernahme r | Anteil des Abstands zum Ligamittel, der beim Saisonwechsel erhalten bleibt |
| Grid Search | Systematischer Vergleich aller Kombinationen vorher definierter Parameterwerte |
| Prognosezeitraum | Spiele mit gemeinsamem Informationsstand, jeweils Dienstag bis Donnerstag oder Freitag bis Montag. |
| Merkmal | Information, die das Modell vor der Partie erhält |
| Gewicht | Gelernte Zahl, die bestimmt, wie ein Merkmal in den Wert für einen Ausgang eingeht |
| Softmax | Funktion, die die drei Werte in Wahrscheinlichkeiten umrechnet |
| Log Loss | Durchschnittlicher Fehler der Wahrscheinlichkeitsprognosen. Kleinere Werte sind besser. |
| Training | Die Modelle lernen ihre Gewichte aus abgeschlossenen Spielen. |
| Parameterwahl | Auf den ersten fünf Prognosesaisons bestimmen wir die Elo-Einstellungen. |
| Validierung | Auf den folgenden fünf Saisons prüfen wir den Zusatznutzen der Form. |
| Abschlusstest | Weitere Saisons prüfen die bereits festgelegte Methode. |
| Block-Bootstrap | Wiederholtes Ziehen ganzer Gruppen von Spielwochen, um die Unsicherheit des Vergleichs zu schätzen |
