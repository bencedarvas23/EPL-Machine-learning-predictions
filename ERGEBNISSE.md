# Ergebnisse der historischen Studie

Diese Datei wird vom Code erzeugt (`python studie.py bericht`). Die Methodik steht im [README](README.md).

## Kurz gesagt

**Die Frage:** Bringen Form, Tordifferenz und Heim- bzw. Auswärtsform zusätzlich zur Elo-Stärke etwas?

**Die Antwort:** Ein verlässlicher Vorteil ist nicht nachweisbar. Beide Intervalle enthalten die Null. Mit den drei Merkmalen verändert sich der Log Loss im Modellvergleich um −0,0010 (95-%-Intervall −0,0036 bis +0,0017) und im Abschlusstest um −0,0009 (−0,0049 bis +0,0031). Kleiner ist besser. Nach der vorab festgelegten Regel wählen wir **Elo**.

- **Elo allein ist in beiden Phasen verlässlich besser als die Liga-Häufigkeiten.** Im Abschlusstest erreicht es 1,017, die Liga-Häufigkeiten kommen auf 1,083 und reines Raten auf 1,099.
- **Der wahrscheinlichste Ausgang trat im Abschlusstest in 49,9 % der Spiele ein**, im Modellvergleich in 53,9 %. Der Tipp nach Liga-Häufigkeiten, also immer Heimsieg, lag bei 41,7 % und 44,1 %.

![Log Loss der vier Modelle in beiden Phasen](ergebnisse/grafiken/modelle.png)

## 1. Elo einstellen (2014/15 bis 2018/19)

Von 1’250 Kombinationen hatte diese den kleinsten Fehler auf 1’900 Spielen:

| Einstellung | Gewählt | Bisher | Bedeutung |
|---|---:|---:|---|
| Heimbonus H | **95** | 60 | Vorsprung, den das Heimteam in der Elo-Erwartung erhält |
| Anpassungsfaktor K | **15** | 20 | Wie stark ein einzelnes Ergebnis das Rating verändert |
| Ratingübernahme r | **100 %** | 75 % | Wie viel Abstand zum Ligamittel in die neue Saison mitgeht |

![Bester Log Loss für jeden Wert von H, K und r](ergebnisse/grafiken/parameterwahl.png)

Die Kurven zeigen für jeden Wert den besten Fehler, der mit ihm noch erreichbar war. Je flacher eine Kurve um den gewählten Punkt verläuft, desto weniger kommt es auf den genauen Wert an.

| Rang | H | K | r | Log Loss | 2014/15 | 2015/16 | 2016/17 | 2017/18 | 2018/19 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 95 | 15 | 100 % | 0,96874 | 0,990 | 1,054 | 0,924 | 0,965 | 0,910 |
| 2 | 90 | 15 | 100 % | 0,96874 | 0,990 | 1,054 | 0,924 | 0,965 | 0,910 |
| 3 | 100 | 15 | 100 % | 0,96874 | 0,990 | 1,054 | 0,924 | 0,965 | 0,910 |
| 4 | 85 | 15 | 100 % | 0,96874 | 0,990 | 1,053 | 0,924 | 0,965 | 0,910 |
| 5 | 105 | 15 | 100 % | 0,96874 | 0,990 | 1,054 | 0,924 | 0,965 | 0,910 |
| 171 | 60 | 20 | 75 % | 0,97139 | 0,993 | 1,042 | 0,937 | 0,970 | 0,916 |

Die letzte Zeile ist die bisherige Einstellung.

**Am Rand des Suchbereichs:** r. Wie im Plan vorgesehen, ist das hier gekennzeichnet. Bei r = 100 % nimmt jedes verbleibende Team sein Rating unverändert in die neue Saison mit.

**Wie genau ist der Heimbonus bestimmt?** Rang 1 und Rang 2 trennen nur 0,00000016 im Log Loss. Mit passendem K und r liegen alle Heimboni von 10 bis 120 höchstens 0,0001 hinter dem besten Wert. H = 95 ist also der beste getestete Wert, aber kein auf fünf Punkte genau gemessener Heimvorteil. Das ist plausibel, weil die Regression einen allgemeinen Heimvorteil ohnehin selbst lernt.

## 2. Hilft die Form? (2019/20 bis 2023/24)

Ein negativer Unterschied spricht für Elo + Form, ein positiver für Elo allein.

| Saison | Spiele | Liga-Häufigkeiten | Elo | Elo + Form | Unterschied | 95-%-Intervall |
|---|---:|---:|---:|---:|---:|---:|
| 2019/20 | 380 | 1,065 | 0,9805 | 0,9768 | −0,0038 | −0,0091 bis +0,0010 |
| 2020/21 | 380 | 1,098 | 1,0498 | 1,0496 | −0,0002 | −0,0057 bis +0,0051 |
| 2021/22 | 380 | 1,074 | 0,9551 | 0,9534 | −0,0017 | −0,0093 bis +0,0058 |
| 2022/23 | 380 | 1,049 | 0,9873 | 0,9863 | −0,0010 | −0,0063 bis +0,0039 |
| 2023/24 | 380 | 1,057 | 0,9291 | 0,9310 | +0,0019 | −0,0045 bis +0,0087 |
| **Alle fünf Saisons** | 1’900 | 1,069 | 0,9804 | 0,9794 | −0,0010 | −0,0036 bis +0,0017 |

Das Intervall enthält die Null. Die Daten lassen offen, ob die Form hilft oder schadet. **Entscheidung: Elo.** Die Regel dazu lautet: Elo + Form nur, wenn das 95-%-Intervall vollständig unter null liegt, sonst Elo.

![Unterschied zwischen beiden Modellen mit Unsicherheit](ergebnisse/grafiken/differenz.png)

Der Punkt ist der gemessene Unterschied. Der Balken zeigt, wie stark er schwankt, wenn man zufällig andere Spielwochen zieht. Berührt der Balken die gestrichelte Null-Linie, ist die Richtung offen.

### Alle Kennzahlen

| Modell | Log Loss | Brier Score | Trefferquote | Mittlere Chance für den echten Ausgang |
|---|---:|---:|---:|---:|
| Gleichverteilung | 1,0986 | 0,6667 | 33,3 % | 33,3 % |
| Liga-Häufigkeiten | 1,0685 | 0,6467 | 44,1 % | 34,4 % |
| Elo | 0,9804 | 0,5806 | 53,9 % | 37,5 % |
| Elo + Form | 0,9794 | 0,5800 | 54,2 % | 37,6 % |

Die letzte Spalte übersetzt den Log Loss: So viel Prozent hat das Modell dem tatsächlichen Ausgang im (geometrischen) Mittel gegeben.

| Vergleich | Unterschied | 95-%-Intervall |
|---|---:|---:|
| Elo gegen Liga-Häufigkeiten | −0,0882 | −0,1053 bis −0,0712 |
| Elo gegen Gleichverteilung | −0,1182 | −0,1378 bis −0,0988 |
| Elo + Form gegen Liga-Häufigkeiten | −0,0891 | −0,1067 bis −0,0716 |
| Elo + Form gegen Gleichverteilung | −0,1192 | −0,1393 bis −0,0991 |

### Was trägt jedes Merkmal einzeln bei?

Wir vergleichen das volle Modell mit einer Variante, der genau ein Merkmal fehlt. Ein negativer Wert heisst, dass das Merkmal hilft.

| Merkmal | Unterschied | 95-%-Intervall |
|---|---:|---:|
| Punkte aus den letzten 5 Spielen | +0,0003 | −0,0008 bis +0,0015 |
| Tordifferenz aus den letzten 10 Spielen | −0,0011 | −0,0037 bis +0,0014 |
| Heim- und Auswärtsform | +0,0004 | −0,0007 bis +0,0014 |

### Wie wichtig ist die Wahl von K?

| K | Elo | Elo + Form | Unterschied | 95-%-Intervall |
|---|---:|---:|---:|---:|
| 10 | 0,9835 | 0,9808 | −0,0027 | −0,0061 bis +0,0007 |
| 15 (gewählt) | 0,9804 | 0,9794 | −0,0010 | −0,0036 bis +0,0017 |
| 20 | 0,9793 | 0,9791 | −0,0002 | −0,0026 bis +0,0022 |
| 30 | 0,9795 | 0,9798 | +0,0002 | −0,0023 bis +0,0028 |

Je grösser K, desto kleiner fällt der gemessene Beitrag der Form aus. Das passt zur Überlegung, dass ein schnelles Elo die jüngsten Resultate schon selbst enthält. Alle Intervalle enthalten die Null, gesichert ist das nicht. Diese Varianten dienen der Einordnung und ändern die Entscheidung nicht.

### Corona-Saisons

| Gruppe | Spiele | Heim / Remis / Gast | Elo | Elo + Form | Unterschied | 95-%-Intervall |
|---|---:|---:|---:|---:|---:|---:|
| 2019/20 vor der Pause | 288 | 45 % / 25 % / 30 % | 0,9950 | 0,9896 | −0,0054 | −0,0122 bis +0,0008 |
| 2019/20 nach der Pause | 92 | 47 % / 22 % / 32 % | 0,9352 | 0,9364 | +0,0012 | −0,0027 bis +0,0064 |
| 2020/21 | 380 | 38 % / 22 % / 40 % | 1,0498 | 1,0496 | −0,0002 | −0,0057 bis +0,0051 |
| 2021/22 bis 2023/24 | 1’140 | 46 % / 23 % / 32 % | 0,9572 | 0,9569 | −0,0003 | −0,0040 bis +0,0035 |

In der Saison 2020/21 sagte Elo im Mittel 46,5 % Heimsiege voraus, tatsächlich waren es 37,9 %. Elo + Form lag bei 47,5 %. Beide Modelle haben den Heimvorteil in dieser Saison also überschätzt.

## 3. Abschlusstest (2024/25 und 2025/26)

Der Abschlusstest startet nur mit einer gespeicherten und unveränderten Festlegung von Einstellungen, Modellen und Regel. Vor jeder Saison lernten die Regressionen planmässig neu.

**Dieser Lauf ist eine Wiederholung.** Die Testsaisons wurden erstmals am 2026-12-22 16:47 UTC ausgewertet. Die damalige Festlegung trägt den Zeitpunkt 2026-12-22 16:47 UTC. Beide Einträge sind nur auf die Minute genau und belegen die Reihenfolge allein nicht. Der erste Lauf liegt unverändert in [`archiv/2026-12-22_1647_40e5eeb9`](archiv/2026-12-22_1647_40e5eeb9). Rangliste, Kennzahlen, Differenzen und Intervalle stimmen mit ihm überein. Die grösste Abweichung liegt unter 0,00000001.

Die Festlegung dieses Laufs trägt den Zeitpunkt 2026-12-22 17:06:31.557 UTC, der Abschlusstest 2026-12-22 17:06:32.231 UTC. Die Festlegung ist also älter als der Test. Zeitpunkte vom eigenen Rechner sind kein Beweis nach aussen. Dafür müsste die Festlegung vor dem Test veröffentlicht werden.

| Saison | Spiele | Liga-Häufigkeiten | Elo | Elo + Form | Unterschied | 95-%-Intervall |
|---|---:|---:|---:|---:|---:|---:|
| 2024/25 | 380 | 1,085 | 0,9945 | 0,9950 | +0,0005 | −0,0054 bis +0,0063 |
| 2025/26 | 380 | 1,082 | 1,0391 | 1,0367 | −0,0023 | −0,0075 bis +0,0032 |
| **Beide Testsaisons** | 760 | 1,083 | 1,0168 | 1,0159 | −0,0009 | −0,0049 bis +0,0031 |

Das Intervall enthält die Null. Die Daten lassen offen, ob die Form hilft oder schadet.

| Modell | Log Loss | Brier Score | Trefferquote | Mittlere Chance für den echten Ausgang |
|---|---:|---:|---:|---:|
| Gleichverteilung | 1,0986 | 0,6667 | 33,3 % | 33,3 % |
| Liga-Häufigkeiten | 1,0834 | 0,6567 | 41,7 % | 33,8 % |
| Elo | 1,0168 | 0,6111 | 49,9 % | 36,2 % |
| Elo + Form | 1,0159 | 0,6104 | 48,8 % | 36,2 % |

| Vergleich | Unterschied | 95-%-Intervall |
|---|---:|---:|
| Elo gegen Liga-Häufigkeiten | −0,0666 | −0,0950 bis −0,0365 |
| Elo gegen Gleichverteilung | −0,0818 | −0,1145 bis −0,0473 |
| Elo + Form gegen Liga-Häufigkeiten | −0,0675 | −0,0944 bis −0,0389 |
| Elo + Form gegen Gleichverteilung | −0,0828 | −0,1144 bis −0,0496 |

## 4. Wie gut sind die Wahrscheinlichkeiten?

![Vorhergesagte und tatsächliche Häufigkeiten für Elo](ergebnisse/grafiken/kalibrierung.png)

Die Grafik zeigt das Elo-Modell. Punkte auf der gestrichelten Linie bedeuten: Was mit 60 % vorhergesagt wurde, trat auch in 60 % der Fälle ein. Punkte darunter heissen, dass das Modell den Ausgang überschätzt hat. Grössere Punkte stehen für mehr Spiele. Gruppen mit weniger als 20 Spielen sind nur in den CSV-Dateien enthalten.

Im Abschlusstest sagte Elo im Mittel 45,8 % Heimsiege voraus, tatsächlich waren es 41,7 %.

**Welche Tipps lagen richtig?** Elo im Abschlusstest, Anzahl Spiele:

| Tatsächlich | Tipp Heimsieg | Tipp Unentschieden | Tipp Auswärtssieg |
|---|---:|---:|---:|
| Heimsieg | 258 | 0 | 59 |
| Unentschieden | 130 | 0 | 67 |
| Auswärtssieg | 125 | 0 | 121 |

Ein Unentschieden war für Elo in keinem einzigen Spiel der beiden Phasen der wahrscheinlichste Ausgang. Deshalb sind die Wahrscheinlichkeiten aussagekräftiger als der einzelne Tipp.

## 5. Grenzen

- Die Studie prüft genau diese drei Merkmale zusätzlich zu diesem Elo-Rating. Über die Bedeutung von Form im Fussball allgemein sagt sie nichts aus.
- Die Intervalle beschreiben die Streuung der vorliegenden Spiele. Die Unsicherheit eines komplett neuen Trainings ist darin nicht enthalten.
- Mit anderen Blocklängen ändert sich das Bild so:

| Wochen pro Block | Modellvergleich | Abschlusstest |
|---|---:|---:|
| 2 | −0,0038 bis +0,0019 | −0,0048 bis +0,0029 |
| 3 | −0,0036 bis +0,0017 | −0,0049 bis +0,0031 |
| 5 | −0,0036 bis +0,0018 | −0,0048 bis +0,0031 |

- Die beiden Testsaisons sind jetzt bekannt. Spätere Vergleiche auf diesen Spielen, etwa mit XGBoost, sind nur noch explorativ. Ein neuer unabhängiger Test braucht neue Spiele.

## 6. Dateien

| Datei im Ordner `ergebnisse` | Inhalt |
|---|---|
| `1_parameterwahl_alle.csv` | Alle 1’250 Kombinationen mit Rang und Saisonwerten |
| `1_parameterwahl.json` | Gewählte Einstellungen mit Kennung |
| `2_festlegung.json` | Entscheidung vor dem Abschlusstest, mit Zeitpunkt und Kennung |
| `3_testprotokoll.json` | Zu welcher Festlegung der Test gehört, wann er lief und welche früheren Testläufe archiviert sind |
| `2_prognosen.csv`, `3_prognosen.csv` | Alle Einzelprognosen in voller Genauigkeit |
| `2_*.csv`, `3_*.csv` | Kennzahlen, Differenzen, Kalibrierung und Konfusionsmatrizen |
