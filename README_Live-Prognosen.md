# Live-Prognosen für die Premier League

Dieses Dokument beschreibt, wie aus dem Modell der historischen Studie Tipps für kommende Spiele werden. Das Modell selbst, die Wahl seiner Parameter und der Test auf vergangenen Saisons stehen im [README der Studie](README.md) und in den [Ergebnissen](ERGEBNISSE.md).

> **Stand 22. Dezember 2026.** Programm, [Website](https://bence.darvas.ch/epl/) und automatischer Ablauf sind fertig ([Abschnitt 10](#abschnitt-10)). Es gibt noch keinen Live-Tipp. Die Regeln gelten, sobald sie zusammen mit der Modellversion veröffentlicht sind. Das geschieht vor dem ersten Tipp.

Ein Live-Tipp besteht aus drei Wahrscheinlichkeiten für Heimsieg, Unentschieden und Auswärtssieg. Er zählt nur, wenn er nachweislich mindestens eine Stunde vor dem ersten Anpfiff seines Zeitraums veröffentlicht wurde.

## Ablauf in sieben Schritten

1. **Daten holen.** Spielplan und Ergebnisse der laufenden Saison werden geladen und geprüft. ([Abschnitt 3](#abschnitt-3))
2. **Informationsstand einfrieren.** Es zählen nur Spiele, die vor Dienstag oder Freitag, 00:00 Uhr Londoner Zeit, beendet waren. ([Abschnitt 4](#abschnitt-4))
3. **Teamstärken nachführen.** Die Elo-Ratings werden vom Saisonbeginn bis zum Stichtag Spiel für Spiel neu berechnet. ([Abschnitt 2](#abschnitt-2))
4. **Wahrscheinlichkeiten berechnen.** Das fest trainierte Modell übersetzt die Ratingdifferenz in drei Wahrscheinlichkeiten. ([Abschnitt 1](#abschnitt-1))
5. **Veröffentlichen.** Die Tipps erscheinen spätestens eine Stunde vor dem ersten Anpfiff öffentlich auf GitHub. ([Abschnitt 6](#abschnitt-6))
6. **Nichts mehr ändern.** Ein veröffentlichter Tipp bleibt stehen, auch wenn sich später ein Fehler zeigt. ([Abschnitt 5](#abschnitt-5))
7. **Auswerten.** Nach dem Spiel kommt das Ergebnis dazu. Das Gesamturteil folgt nach Saisonende. ([Abschnitt 7](#abschnitt-7))

<a id="abschnitt-1" name="abschnitt-1"></a>

## 1. Welches Modell tippt?

Live läuft das Elo-Modell, das in der Studie vor dem Abschlusstest gewählt wurde. Die zusätzlichen Formmerkmale brachten dort keinen nachweisbaren Nutzen und bleiben deshalb weg.

| Einstellung | Wert für 2026/27 |
|---|---|
| Heimbonus $H$ | 95 Elo-Punkte |
| Anpassungsfaktor $K$ | 15 |
| Ratingübernahme $r$ | 100 % |
| Training der Regression | Saisons 2001/02 bis 2025/26, zusammen 9’500 Spiele |
| Modellversion | `elo-2026-27-v1` |

Die Regression wird einmal vor dem ersten Live-Tipp trainiert und bleibt bis zum Saisonende gleich. Ergebnisse der laufenden Saison verändern nur die Ratings. So war es auch im historischen Test.

### Die Formeln

Eingabe ist die Ratingdifferenz der beiden Teams am Stichtag.

$$
x = R_{\text{Heim}} - R_{\text{Gast}}
$$

Aus ihr entstehen drei Werte. Das Unentschieden dient als Bezugspunkt und hat immer den Wert null.

$$
z_{\text{Heim}} = 0{,}5216 + 0{,}3583 \cdot \frac{x}{100}
$$

$$
z_{\text{Remis}} = 0
$$

$$
z_{\text{Gast}} = 0{,}0140 - 0{,}3672 \cdot \frac{x}{100}
$$

Die Softmax-Funktion macht daraus Wahrscheinlichkeiten, die zusammen 1 ergeben.

$$
P_k = \frac{e^{z_k}}{e^{z_{\text{Heim}}} + e^{z_{\text{Remis}}} + e^{z_{\text{Gast}}}}
$$

Die vier Zahlen hat das Modell aus den Trainingsspielen gelernt. Hier sind sie auf vier Stellen gerundet, das Programm rechnet mit voller Genauigkeit. Der Heimvorteil steckt bereits im Grundwert 0,5216. Der Heimbonus $H$ kommt deshalb nur beim Nachführen der Ratings vor.

### Rechenbeispiel mit zwei erfundenen Teams

Team A hat 1’580 Punkte und spielt zu Hause gegen Team B mit 1’480 Punkten. Die Differenz beträgt $x = 100$.

| Ausgang | $z$ | $e^z$ | geteilt durch die Summe 4,114 |
|---|:---:|:---:|:---:|
| Heimsieg | 0,880 | 2,411 | **58,6 %** |
| Unentschieden | 0 | 1,000 | **24,3 %** |
| Auswärtssieg | −0,353 | 0,703 | **17,1 %** |

So reagiert das Modell auf andere Differenzen:

| Ratingdifferenz $x$ | Heimsieg | Unentschieden | Auswärtssieg |
|---:|:---:|:---:|:---:|
| −200 | 20,9 % | 25,4 % | 53,7 % |
| −100 | 32,3 % | 27,5 % | 40,2 % |
| 0 | 45,5 % | 27,0 % | 27,4 % |
| 100 | 58,6 % | 24,3 % | 17,1 % |
| 200 | 69,9 % | 20,3 % | 9,9 % |

Durch das Runden ergibt eine Zeile nicht immer genau 100 %. Das Unentschieden ist in keiner Zeile der wahrscheinlichste Ausgang. Wer nur den Favoriten abliest, bekommt von diesem Modell also nie ein Unentschieden getippt. Die Information dazu steckt in der Wahrscheinlichkeit.

### Wann ändert sich das Modell?

| Anlass | Folge |
|---|---|
| Neue Saison | Die Regression wird mit der abgeschlossenen Saison neu trainiert. $H$, $K$ und $r$ bleiben gleich. Die Version heisst dann `elo-2027-28-v1`. |
| Programmfehler | Die Korrektur erhält eine neue Version, zum Beispiel `elo-2026-27-v2`, und gilt ab dem nächsten Stichtag. Frühere Tipps bleiben unverändert. |
| Bessere Idee, etwa XGBoost | Sie braucht zuerst eine eigene Studie. Während der Saison wird das Modell nicht ausgetauscht. |

<a id="abschnitt-2" name="abschnitt-2"></a>

## 2. Wie kommen die Ratings bis heute?

### A. Start in die Saison 2026/27

- **17 verbleibende Teams.** Sie behalten ihr Schlussrating aus 2025/26, weil $r$ bei 100 % liegt.
- **3 Aufsteiger.** Coventry, Hull und Ipswich starten beim mittleren Schlussrating der drei Absteiger. Frühere Premier-League-Jahre eines Aufsteigers zählen dabei nicht.

Die Absteiger West Ham, Wolves und Burnley beendeten die Saison mit 1’437,7, 1’364,1 und 1’286,1 Punkten.

$$
R_{\text{Aufsteiger}} = \frac{1437{,}7 + 1364{,}1 + 1286{,}1}{3} = 1362{,}6
$$

### B. Spiele der laufenden Saison

Jedes beendete Spiel verändert die Ratings beider Teams nach derselben Regel wie in der Studie.

$$
E = \frac{1}{1 + 10^{-(x + H)/400}}
$$

$$
R_{\text{neu}} = R_{\text{alt}} + K \cdot (S - E)
$$

$S$ ist 1 für einen Heimsieg, 0,5 für ein Unentschieden und 0 für einen Auswärtssieg. Die zweite Formel gilt für das Heimteam. Das Gastteam verändert sich um denselben Betrag in die andere Richtung.

Im Beispiel von oben beträgt die Erwartung für Team A rund $E = 0{,}754$.

| Ergebnis | Team A | Team B |
|---|:---:|:---:|
| Heimsieg | +3,7 | −3,7 |
| Unentschieden | −3,8 | +3,8 |
| Auswärtssieg | −11,3 | +11,3 |

### C. Regeln für das Nachführen

- **Jedes Mal von vorn.** Bei jedem Lauf werden alle Ratings ab Saisonbeginn neu berechnet. So kann sich kein alter Rechenfehler unbemerkt fortsetzen, und eine korrigierte Quelle wirkt sofort.
- **Tatsächliche Reihenfolge.** Es zählt, wann ein Spiel stattfand. Die Nummer der Spielrunde spielt keine Rolle.
- **Spiele vor dem Live-Start.** Bis zum 22. Dezember 2026 sind 160 Partien gespielt. Sie führen die Ratings nach, zählen aber nie als Live-Tipps. Nachträglich berechnete Tipps werden nicht mit den veröffentlichten vermischt.
- **Nur Premier League.** Pokal, Europacup und Testspiele fliessen nicht ein.

<a id="abschnitt-3" name="abschnitt-3"></a>

## 3. Woher kommen die Daten?

Spielplan und Ergebnisse 2026/27 stammen aus [FPL-Core-Insights](https://github.com/olbauday/FPL-Core-Insights). Laut Beschreibung wird die Sammlung täglich um 07:30 und 17:30 Uhr UTC aktualisiert. Die Ratings aus dieser Quelle verwenden wir nicht, wir rechnen sie selbst. Die Trainingsdaten sind dieselben wie in der [Studie](daten/QUELLE.md).

- **Zeiten.** Die Quelle speichert Anstosszeiten in UTC. Für die Zuordnung zu Dienstag oder Freitag rechnen wir sie in Londoner Zeit um, einschliesslich Sommerzeit.
- **Vereinsnamen.** Die Quelle nennt Vereine mit Nummern. Eine feste Liste ordnet jeder Nummer den Namen aus den Trainingsdaten zu, zum Beispiel «Spurs» zu «Tottenham». Eine unbekannte Nummer stoppt den Lauf. Geraten wird nicht.

### Prüfungen vor jeder Veröffentlichung

- 20 bekannte Vereine und 380 verschiedene Paarungen
- Tore nur als ganze Zahlen ab null
- Jedes Spiel mit Termin vor dem Stichtag ist beendet oder hat einen neuen Termin
- Kein beendetes Spiel aus dem letzten Lauf ist verschwunden, geänderte Ergebnisse werden gemeldet
- Drei gültige Wahrscheinlichkeiten pro Spiel, die zusammen 1 ergeben

### Wenn etwas fehlt oder nicht stimmt

| Fall | Vorgehen |
|---|---|
| Ein Ergebnis ist noch nicht eingetragen | Später am selben Tag erneut versuchen. Fehlt es in den letzten drei Stunden vor Ablauf der Frist aus Abschnitt 4 immer noch, erscheinen die Tipps ohne dieses Ergebnis und mit dem Vermerk «unvollständig». Sie zählen in der Auswertung mit. |
| Eine andere Prüfung schlägt fehl | Es erscheint kein Tipp, bis die Ursache geklärt ist. Gelingt das nicht innerhalb der Frist, stehen die Spiele im Bericht als «ohne Tipp». |
| Ein Ergebnis in der Quelle ist falsch | Die Korrektur wird mit Begründung und Beleg notiert. Sie verändert künftige Ratings, aber keinen gespeicherten Tipp. |

<a id="abschnitt-4" name="abschnitt-4"></a>

## 4. Wann wird getippt?

Die Stichtage sind dieselben wie im historischen Test. Massgebend ist die Ortszeit in London.

| Stichtag | Tipps für Spiele von | Berücksichtigte Ergebnisse |
|---|---|---|
| Dienstag, 00:00 Uhr | Dienstag bis Donnerstag | Bis einschliesslich Montag |
| Freitag, 00:00 Uhr | Freitag bis Montag | Bis einschliesslich Donnerstag |

Der Stichtag legt fest, **was das Modell wissen darf**. Berechnet und veröffentlicht wird erst einige Stunden später, denn die Quelle trägt ein Spiel vom Montagabend erst am Dienstagmorgen ein.

| Zeitpunkt in London | Was geschieht |
|---|---|
| 00:00 Uhr | Der Informationsstand steht fest. |
| Ab 09:00 Uhr | Daten laden, prüfen, berechnen und veröffentlichen. Bei fehlenden Ergebnissen später wiederholen. |
| Spätestens 1 Stunde vor dem ersten Anpfiff des Zeitraums | Die Tipps sind veröffentlicht. Danach endet die Frist. |

Die Frist gilt **für alle Spiele des Zeitraums gemeinsam**. Wird sie verpasst, gibt es für diesen Zeitraum keine Live-Tipps, auch nicht für Spiele am Sonntag oder Montag.

Der spätere Rechenzeitpunkt bringt dem Modell keinen Vorteil. Spiele mit Anpfiff nach dem Stichtag bleiben auch dann ausgeschlossen, wenn ihr Ergebnis schon vorliegt.

### Verschobene Spiele

| Fall | Vorgehen |
|---|---|
| Neuer Termin im selben Zeitraum | Der Tipp bleibt gültig. |
| Neuer Termin in einem späteren Zeitraum | Der alte Tipp bleibt gespeichert und wird als «verschoben» markiert. Zum neuen Termin gibt es einen neuen Tipp. |
| Abgebrochenes Spiel | Wird es neu angesetzt, gilt es als verschoben. Sonst zählt das offizielle Ergebnis. |
| Vorgezogenes Spiel | Es erhält einen Tipp, wenn der neue Termin vor der Veröffentlichung bekannt ist. Rutscht es in einen Zeitraum, dessen Tipps schon veröffentlicht sind, steht es als «ohne Tipp» im Bericht. |

Jede Partie wird höchstens einmal gewertet. Es zählt der erste Tipp, der für den tatsächlichen Zeitraum veröffentlicht wurde.

<a id="abschnitt-5" name="abschnitt-5"></a>

## 5. Was wird gespeichert?

Pro Stichtag entsteht ein Ordner, zum Beispiel `tipps/2026-12-25`.

| Datei | Inhalt |
|---|---|
| `tipps.csv` | Die Tippdatei mit einer Zeile pro Spiel |
| `spieldaten.csv` | Alle 380 Spiele der Saison, so wie sie bei der Berechnung vorlagen |
| `rangliste.csv` | Elo-Rangliste am Stichtag |
| `angaben.json` | Frist, fehlende oder geänderte Ergebnisse und alle Prüfsummen |
| `TIPPS.md` | Tipps und Rangliste zum Lesen |

Daneben führt `tipps/veroeffentlichungen.csv` Buch über alle Releases und den Zeitpunkt, den GitHub dafür angibt.

Die Tippdatei enthält für jedes Spiel:

| Angabe | Zweck |
|---|---|
| Spielkennung, Saison, Heim- und Gastteam | Die Partie eindeutig wiederfinden |
| Stichtag und Zeitpunkt der Berechnung | Zeigen, welcher Informationsstand galt |
| Geplanter Anpfiff | Prüfen, ob der Tipp rechtzeitig kam |
| Beide Ratings und ihre Differenz | Den Tipp nachrechnen können |
| Drei Wahrscheinlichkeiten in voller Genauigkeit | Grundlage der Auswertung |
| Modellversion und Kennung der Festlegung | Den Tipp dem richtigen Modell zuordnen |
| Prüfsumme der verwendeten Daten | Nachweisen, mit welchem Datenstand gerechnet wurde |
| Prüfsumme der Quotendatei, sobald Quoten gespeichert werden | Zeigen, dass die Quoten zum selben Zeitpunkt vorlagen ([Abschnitt 8](#abschnitt-8)) |
| Vermerk | Zum Beispiel «vollständig» oder «unvollständig» |

Mit den gespeicherten Spieldaten lässt sich jeder Tipp auch dann nachrechnen, wenn sich die Quelle später ändert.

Tipps und Ergebnisse liegen in getrennten Dateien. Die Tippdatei wird nach der Veröffentlichung nie mehr angefasst. Auch von Hand wird nichts angepasst, etwa wegen einer Verletzung oder eines Bauchgefühls.

<a id="abschnitt-6" name="abschnitt-6"></a>

## 6. Wie lässt sich zeigen, dass der Tipp zuerst da war?

In der historischen Studie belegen nur eigene Zeitangaben, dass die Modellwahl vor dem Test feststand. Von aussen lässt sich das nicht überprüfen. Bei den Live-Tipps soll es besser sein.

Ein gewöhnlicher Commit auf GitHub reicht dafür nicht, denn sein [Datum lässt sich frei setzen](https://learn.microsoft.com/en-us/azure/devops/repos/git/git-dates?view=azure-devops). Wir veröffentlichen die Dateien eines Stichtags deshalb als **unveränderliches Release**.

- **Der Inhalt ist geschützt.** Bei einem [unveränderlichen Release](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases) können angehängte Dateien weder ersetzt noch gelöscht werden. Titel und Beschreibung bleiben änderbar. Darum zählen nur die angehängten Dateien.
- **Der Zeitpunkt kommt von GitHub.** Massgebend ist das Feld `published_at`. Die [Dokumentation der Schnittstelle](https://docs.github.com/en/rest/releases/releases) nennt keine Möglichkeit, es selbst festzulegen. Das Feld `created_at` verwenden wir nicht, weil es nur das Datum des Commits zeigt.
- **Lücken fallen auf.** Ein ganzes Release lässt sich weiterhin löschen, sein Name aber nicht wiederverwenden. Die Releases sind fortlaufend nummeriert, und der Bericht führt jeden Stichtag auf.
- **Jeder kann nachprüfen.** Der Befehl `gh release verify-asset` zeigt, ob eine heruntergeladene Datei [genau der veröffentlichten entspricht](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/verify-release-integrity).

Für den Nachweis gilt dieselbe Frist wie in Abschnitt 4. Alle Tipps eines Zeitraums sind rechtzeitig, wenn folgende Bedingung erfüllt ist:

$$
t_{\text{veröffentlicht}} \leq t_{\text{erster Anpfiff}} - 1 \text{ Stunde}
$$

Massgebend ist der tatsächliche Anpfiff des ersten Spiels im Zeitraum.

Dieser Nachweis stützt sich auf GitHub als unabhängige Stelle. Wer auch davon unabhängig sein möchte, kann die Prüfsumme der Datei zusätzlich mit [OpenTimestamps](https://opentimestamps.org/) in der Bitcoin-Blockchain verankern. Für die erste Version ist das nicht vorgesehen.

<a id="abschnitt-7" name="abschnitt-7"></a>

## 7. Wie gut waren die Tipps?

Die Live-Tipps erhalten einen eigenen Bericht. Ihre Zahlen werden nicht mit dem historischen Test zusammengerechnet.

### Drei Vergleiche

| Vergleich | Frage | Rolle |
|---|---|---|
| Gleichverteilung | Ist das Modell besser als blindes Raten? | Untergrenze |
| Liga-Häufigkeiten | Ist es besser als eine einfache Faustregel? | **Hauptfrage** |
| Buchmacherquoten | Wie nahe kommt es an die Erwartung des Marktes? | Zusatzfrage |

### Hauptfrage

**Sind die Tipps des Elo-Modells besser als feste Durchschnittswerte?** Als Vergleich dienen die Häufigkeiten aus den Trainingssaisons. Sie bleiben die ganze Saison gleich: 45,6 % Heimsiege, 24,7 % Unentschieden und 29,7 % Auswärtssiege.

Gemessen wird mit dem Log Loss. Für jedes Spiel zählt die Wahrscheinlichkeit, die der tatsächliche Ausgang erhalten hatte.

$$
\ell_i = -\ln(P_{i,\text{echt}})
$$

Der Vergleich ist die mittlere Differenz über alle $N$ gewerteten Spiele. Ein negativer Wert spricht für das Elo-Modell.

$$
\Delta = \frac{1}{N} \sum_{i=1}^{N} \left( \ell_{i,\text{Elo}} - \ell_{i,\text{Liga}} \right)
$$

Für das Beispiel aus Abschnitt 1 sieht das so aus:

| Tatsächliches Ergebnis | Fehler Elo | Fehler Liga-Häufigkeiten | Differenz |
|---|:---:|:---:|:---:|
| Heimsieg | 0,534 | 0,786 | −0,252 |
| Unentschieden | 1,414 | 1,397 | +0,017 |
| Auswärtssieg | 1,767 | 1,214 | +0,554 |

Gewinnt der Favorit, lohnt sich der Tipp. Bei einer Überraschung ist der Verlust grösser. Ob sich das Modell insgesamt lohnt, zeigt erst der Durchschnitt über viele Spiele.

### Was der Bericht zeigt

- Log Loss, Differenz zu den Liga-Häufigkeiten und ihr 95-%-Intervall nach dem Verfahren aus [Abschnitt 8 der Studie](README.md#abschnitt-8)
- Vergleich mit der Gleichverteilung von je einem Drittel
- Vergleich mit dem Wettmarkt, sobald Quoten vorliegen ([Abschnitt 8](#abschnitt-8))
- Brier Score, Trefferquote und Kalibrierung
- Anzahl gewerteter Spiele sowie alle Spiele ohne Tipp, mit Grund
- Zusätzlich das Ergebnis ohne die als «unvollständig» markierten Tipps

Ausgewertet wird **einmal nach Saisonende**, geplant nach dem letzten Spieltag am 30. Mai 2027. Zwischenstände dürfen gezeigt werden, tragen aber den Hinweis «vorläufig» und führen zu keiner Änderung am Modell.

### Wie viel verrät eine einzige Saison?

Nicht sehr viel. Beginnen die Live-Tipps am Freitag, 25. Dezember 2026, kommen höchstens 220 Spiele zusammen. Jede verpasste Spielrunde kostet zehn weitere.

Für eine grobe Überschlagsrechnung nehmen wir an, dass die Spiele voneinander unabhängig sind. Bei einer Trefferquote $p$ um 50 % beträgt die Unsicherheit

$$
\pm 1{,}96 \cdot \sqrt{\frac{p \cdot (1 - p)}{N}}
$$

| Gewertete Spiele $N$ | Unsicherheit der Trefferquote | Unsicherheit der Log-Loss-Differenz |
|---:|:---:|:---:|
| 10 | ±31 Prozentpunkte | ±0,27 |
| 50 | ±14 Prozentpunkte | ±0,12 |
| 100 | ±10 Prozentpunkte | ±0,09 |
| 220 | ±7 Prozentpunkte | ±0,06 |
| 380 | ±5 Prozentpunkte | ±0,04 |

Die letzte Spalte beruht auf der Streuung in den sieben Studiensaisons 2019/20 bis 2025/26. Im Abschlusstest betrug der Vorsprung des Elo-Modells 0,067. Bei 220 Spielen ist die Unsicherheit mit rund 0,06 fast gleich gross. Selbst wenn das Modell so gut bleibt wie im Test, würde das Intervall nach dieser Überschlagsrechnung in rund vier von zehn Fällen die Null enthalten. Dann bliebe die Hauptfrage in dieser Saison offen.

Ein gutes oder schlechtes Wochenende sagt fast nichts. Aussagekräftig wird der Vergleich erst über mehrere Saisons. Jede Saison wird einzeln berichtet, danach auch alle zusammen.

<a id="abschnitt-8" name="abschnitt-8"></a>

## 8. Vergleich mit dem Wettmarkt

Buchmacherquoten sind der strengste der drei Vergleiche. In sie fliessen auch Verletzungen, Aufstellungen und Transfers ein, die unser Modell nicht kennt. Wir erwarten deshalb, dass der Markt besser abschneidet. Interessant ist, wie gross der Abstand ist.

Quoten von heute lassen sich später nur schwer zum genau gleichen Zeitpunkt beschaffen. Darum sollen sie **ab dem ersten Live-Tipp mitgespeichert** werden, auch wenn die Auswertung erst nach Saisonende folgt.

### A. Von der Quote zur Wahrscheinlichkeit

Der Kehrwert einer Quote $o$ ist noch keine faire Wahrscheinlichkeit, denn die drei Kehrwerte ergeben zusammen mehr als 1. Der Überschuss ist die Marge des Buchmachers. Wir teilen deshalb durch die Summe.

$$
q_k = \frac{1/o_k}{1/o_{\text{Heim}} + 1/o_{\text{Remis}} + 1/o_{\text{Gast}}}
$$

| Ausgang | Quote (Beispiel) | Kehrwert | geteilt durch die Summe 1,036 |
|---|:---:|:---:|:---:|
| Heimsieg | 2,00 | 0,500 | **48,3 %** |
| Unentschieden | 3,50 | 0,286 | **27,6 %** |
| Auswärtssieg | 4,00 | 0,250 | **24,1 %** |

Das rechnen wir für jeden Buchmacher einzeln und bilden danach den Mittelwert. Nötig sind mindestens fünf Anbieter mit allen drei Quoten.

### B. Regeln für einen fairen Vergleich

- **Gleicher Zeitpunkt.** Die Quoten werden im selben Lauf wie die Tipps abgerufen, unmittelbar vor der Veröffentlichung. Der Markt kennt dann einige Stunden mehr Nachrichten als unser Modell, das um 00:00 Uhr stehen bleibt. Dieser kleine Vorteil liegt beim Markt.
- **Kein Einfluss auf den Tipp.** Die Quoten gehen nicht ins Modell ein.
- **Gleiche Spiele.** Fehlen Quoten, erscheint der Tipp trotzdem. Das Spiel fehlt dann nur im Marktvergleich.
- **Kein Nachfüllen.** Quoten aus anderen Quellen oder von einem späteren Zeitpunkt werden nicht ergänzt.

$$
\Delta_{\text{Markt}} = \frac{1}{N} \sum_{i=1}^{N} \left( \ell_{i,\text{Elo}} - \ell_{i,\text{Markt}} \right)
$$

Ein positiver Wert bedeutet, dass der Markt besser war. Auch ein negativer Wert wäre noch kein Beleg für Gewinne mit Wetten, denn dort müsste das Modell zusätzlich die Marge schlagen.

### C. Woher kommen die Quoten?

Geprüft am 22. Dezember 2026:

| Quelle | Kosten | Eignung |
|---|---|---|
| [The Odds API](https://the-odds-api.com/) | Gratis bis 500 Einheiten pro Monat, Konto nötig | **Vorgesehen.** Die [Bedingungen](https://the-odds-api.com/terms-and-conditions.html) erlauben, Quoten unbefristet zu speichern und daraus berechnete Werte zu zeigen. Die Rohdaten dürfen nicht als eigene Datensammlung weitergegeben werden. |
| [Football-Data.co.uk](https://football-data.co.uk/data.php) | Gratis | Nicht vorgesehen. Die Daten sind für Privatpersonen gedacht, und die Seite schränkt automatisierte Abrufe ein. Die [Quoten fürs Wochenende](https://football-data.co.uk/matches.php) werden zudem erst am Freitagnachmittag erfasst. |
| [API-Football](https://www.api-football.com/terms) | Gratis mit Einschränkungen, Konto nötig | Nicht vorgesehen. Der Anbieter erteilt ausdrücklich keine Lizenz zur Veröffentlichung. |
| [Odds-API.io](https://odds-api.io/terms) | Keine neuen Gratiskonten | Nicht vorgesehen. |

Ein Abruf für einen Markt und eine Region kostet bei The Odds API [eine Einheit](https://the-odds-api.com/liveapi/guides/v4/). Bei zwei Stichtagen pro Woche reicht das Gratisangebot also bei Weitem. Vergangene Quoten sind darin nicht enthalten. Was wir nicht selbst speichern, fehlt später.

Aus den Bedingungen folgt, was öffentlich wird:

| Inhalt | Öffentlich? |
|---|---|
| Rohquoten der einzelnen Buchmacher | Nein. Sie bleiben in einer privaten Ablage. |
| Prüfsumme der Quotendatei | Ja, sie steht im selben Release wie die Tipps. |
| Gemittelte Marktwahrscheinlichkeiten und Auswertung | Ja, im Live-Bericht und auf der Website. |

**Stand:** Das Konto besteht noch nicht, und ein Testabruf steht aus. Beginnen die Tipps früher, startet der Marktvergleich mit dem ersten Stichtag, an dem Quoten gespeichert sind.

<a id="abschnitt-9" name="abschnitt-9"></a>

## 9. Grenzen

- **Das Modell kennt nur Ergebnisse.** Verletzungen, Sperren, Transfers, Trainerwechsel und Müdigkeit sieht es erst, wenn sie sich in Resultaten zeigen.
- **Aufsteiger sind unsicherer.** Ihr Startwert ist ein Durchschnitt und keine Messung. Er passt sich erst mit den Spielen an.
- **Der Heimvorteil kann zu hoch sein.** Im Abschlusstest sagte das Modell im Mittel 45,8 % Heimsiege voraus, tatsächlich waren es 41,7 %. Der Live-Bericht prüft, ob sich das wiederholt. Bis zum Saisonende wird nichts nachjustiert.
- **Die Datenquelle ist ein privates Projekt.** Fällt sie aus, erscheinen keine neuen Tipps, bis eine geprüfte Ersatzquelle vorliegt.
- **Keine Wettempfehlung.** Die Quoten dienen nur als Vergleichsmassstab.

<a id="abschnitt-10" name="abschnitt-10"></a>

## 10. Umsetzung

### Stufe 1: Tippliste

Ein Programm erledigt die Schritte 1 bis 4 und schreibt die Dateien aus Abschnitt 5. Es wird von Hand gestartet.

```
python tippliste.py vorschau
python tippliste.py
```

Der erste Befehl zeigt den nächsten Zeitraum schon vor dem Stichtag. Diese **Vorschau** ist kein Live-Tipp und wird nicht ausgewertet. Der zweite Befehl schreibt die Live-Tipps. Er läuft nur zwischen 09:00 Uhr am Stichtag und dem Ende der Frist und überschreibt nie einen bestehenden Tipp.

| Datei | Aufgabe |
|---|---|
| `tippliste.py` | Startet den Ablauf |
| `live/regeln.py` | Zeitplan, Datenquelle und Vereinsnamen |
| `live/quelle.py` | Laden und Prüfen (Abschnitt 3) |
| `live/rating.py` | Ratings nachführen (Abschnitt 2) |
| `live/modell.py`, `live/modelle/` | Fest trainiertes Modell (Abschnitt 1) |
| `live/tipps.py`, `live/anzeige.py` | Berechnen, speichern und anzeigen (Abschnitte 4 und 5) |
| `live/korrekturen.csv` | Belegte Korrekturen an falschen Ergebnissen, zurzeit leer |
| `tests/test_live.py` | Kontrolltests |

- [x] Programm für die Tippliste schreiben, getrennt vom Code der Studie
- [x] Kontrolltest A bestehen: Das Programm rechnet wie die Studie
- [x] Kontrolltest B bestehen: Ein geändertes Ergebnis nach dem Stichtag verändert keinen Tipp
- [x] Öffentliches GitHub-Projekt anlegen und unveränderliche Releases einschalten
- [ ] Konto bei The Odds API anlegen, Testabruf machen und Quoten privat speichern
- [ ] Diese Regeln und die Modellversion `elo-2026-27-v1` veröffentlichen
- [ ] Ersten Live-Tipp veröffentlichen

**Kontrolltest A im Detail.** Das Live-Programm berechnet die 380 Spiele der Saison 2025/26 mit dem damaligen Training, also mit den Saisons 2001/02 bis 2024/25. Die Wahrscheinlichkeiten müssen auf acht Nachkommastellen mit den Spalten «Elo» in [`ergebnisse/3_prognosen.csv`](ergebnisse/3_prognosen.csv) übereinstimmen. Diese Datei enthält die ungerundeten Werte. Die gleichnamige Datei im Ordner `archiv` stammt vom ersten Testlauf, ist auf vier Stellen gerundet und eignet sich dafür nicht.

### Stufe 2: Website

| Bereich | Inhalt |
|---|---|
| Kommende Spiele | Veröffentlichte Tipps des laufenden Zeitraums. Vor dem Stichtag steht dort eine Vorschau, die als solche gekennzeichnet ist. |
| Elo-Rangliste | Teamstärken aller 20 Vereine nach den letzten beendeten Spielen und ihre Entwicklung seit Saisonbeginn |
| Live-Bilanz | Alle Live-Tipps mit Ergebnis, die drei Vergleiche und die Spiele ohne Tipp |

Alles steht auf einer Seite, auf [Deutsch](https://bence.darvas.ch/epl/) und [Englisch](https://bence.darvas.ch/epl/en.html). Die Uhrzeiten auf der Website sind Schweizer Zeit. Die Methodik steht in diesem Dokument und im [README der Studie](README.md).

**Automatischer Ablauf.** GitHub startet das Programm nach Zeitplan. Niemand muss dafür einen Computer laufen lassen.

| Wann (London) | Was geschieht |
|---|---|
| Dienstag und Freitag ab 09:00 Uhr | Tipps für den neuen Zeitraum berechnen, veröffentlichen und auf der Website zeigen |
| Täglich nach den Aktualisierungen der Quelle | Neue Ergebnisse, Elo-Rangliste und Live-Bilanz nachführen |

- **Mehrere Startzeiten.** Geplante Läufe können bei GitHub [verspätet beginnen oder ausfallen](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows). Deshalb startet Cloudflare das Programm von 08:05 bis 19:35 Uhr UTC zweimal pro Stunde. Als Reserve ist es bei GitHub im gleichen Zeitraum viermal pro Stunde eingeplant. Es prüft selbst, ob etwas zu tun ist. Besteht für den Zeitraum schon ein Release, tippt es nicht noch einmal.
- **Warnung statt Tipp.** Fehlt ein Ergebnis oder schlägt eine Prüfung fehl, steht eine Warnung im Protokoll des Laufs und in `website/daten.json`. Die Website zeigt weiter den letzten geprüften Stand. Der nächste Lauf versucht es erneut. Fehlt in den letzten drei Stunden vor Ablauf der Frist nur noch ein Ergebnis, gilt die Regel aus [Abschnitt 3](#abschnitt-3).
- **Regeln vor dem ersten Tipp.** Vor der ersten Runde veröffentlicht das Programm diese Regeln und das Modell als eigenes Release, danach die Tipps.
- **Website bei Cloudflare.** Nach jedem Lauf und nach jeder Änderung an der Website baut GitHub alle Seiten neu und lädt sie zu Cloudflare hoch. Der Nachweis der Tipps bleibt in den Releases auf GitHub.
- **Sicher bei Abbruch.** Massgebend ist immer das Release. Bricht ein Lauf nach der Veröffentlichung ab, holt der nächste die Dateien von dort zurück und berechnet nichts neu.

| Datei | Aufgabe |
|---|---|
| `automatik.py` | Führt den ganzen Ablauf einmal aus |
| `.github/workflows/live.yml` | Zeitplan auf GitHub |
| `live/veroeffentlichen.py` | Releases anlegen und abgleichen (Abschnitt 6) |
| `live/auswertung.py` | Tipps auswerten (Abschnitt 7) |
| `live/website.py`, `website/` | Daten für die Website und die Seite EPL Forecast |
| `portfolio/` | Startseite und Projekte unter [bence.darvas.ch](https://bence.darvas.ch/) |
| `kurse.py` | Holt nach Börsenschluss die Kurse für die Seite zu Novo Nordisk im Portfolio |
| `website_bauen.py` | Baut aus `portfolio/` und `website/` die ganze Website und prüft sie |
| `website_pruefen.py` | Vergleicht die veröffentlichte Website mit der gebauten |
| `wrangler.jsonc`, `cloudflare/` | Einstellungen und kleines Programm für Cloudflare, wo die Website liegt |
| `stand/spieldaten.csv` | Letzter geprüfter Stand der Spieldaten |
| `tests/test_automatik.py` | Tests für den Ablauf mit einem nachgebauten GitHub |
| `tests/test_website_bauen.py` | Tests für den Bau der Website |

- [x] Website bauen und den Ablauf automatisieren
- [ ] Nach Saisonende den Live-Bericht veröffentlichen

## 11. Begriffe

| Begriff | Bedeutung |
|---|---|
| Stichtag | Dienstag oder Freitag, 00:00 Uhr in London. Danach beginnende Spiele kennt das Modell nicht. |
| Informationsstand | Alle Ergebnisse, die am Stichtag vorlagen |
| Live-Tipp | Innerhalb der Frist veröffentlichte Wahrscheinlichkeiten |
| Vorschau | Berechnung vor dem Stichtag oder ohne Veröffentlichung. Sie zählt nicht als Live-Tipp. |
| Rückwirkender Tipp | Nachträglich berechnete Wahrscheinlichkeiten. Sie zählen nicht als Live-Tipp. |
| Modellversion | Name für eine feste Kombination aus Parametern, Gewichten und Programm |
| Prüfsumme | Kurzer Fingerabdruck einer Datei. Ändert sich die Datei, ändert sich auch die Prüfsumme. |
| Marge | Aufschlag des Buchmachers. Wegen ihr ergeben die Kehrwerte der drei Quoten zusammen mehr als 1. |
| Release | Veröffentlichte Ausgabe eines GitHub-Projekts mit angehängten Dateien |

Weitere Begriffe erklärt das [README der Studie](README.md#abschnitt-13).
