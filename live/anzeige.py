"""Tipps und Rangliste als lesbare Seite."""
TAGE = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]


def zahl(x, stellen=0, vorzeichen=False):
    """1702.6 -> 1’702,6"""
    x = round(x, stellen) or 0.0            # aus -0,3 wird 0 und nicht -0
    text = f"{x:{'+' if vorzeichen and x else ''},.{stellen}f}"
    return text.replace(",", "’").replace(".", ",").replace("-", "−")


def zeit(t):
    return f"{TAGE[t.dayofweek]} {t:%d.%m.%Y, %H:%M}"


def tipptabelle(tipps):
    zeilen = ["| Anpfiff (London) | Heim | Gast | Elo-Differenz | Heimsieg | Unentschieden | Auswärtssieg |",
              "|---|---|---|---:|:---:|:---:|:---:|"]
    for s in tipps.itertuples():
        P = [s.p_heim, s.p_remis, s.p_gast]
        werte = [f"**{zahl(100 * p, 1)} %**" if p == max(P) else f"{zahl(100 * p, 1)} %" for p in P]
        zeilen.append(f"| {zeit(s.anpfiff)} | {s.heim} | {s.gast} | {zahl(s.differenz, 0, True)} | " + " | ".join(werte) + " |")
    return "\n".join(zeilen)


def rangtabelle(tabelle):
    zeilen = ["| Rang | Team | Rating | Seit Saisonstart | Spiele |", "|---:|---|---:|---:|---:|"]
    zeilen += [f"| {z.rang} | {z.team} | {zahl(z.rating)} | {zahl(z.seit_saisonstart, 0, True)} | {z.spiele} |"
               for z in tabelle.itertuples()]
    return "\n".join(zeilen)


def seite(tipps, tabelle, tag, frist, jetzt, modell, fehlend, vorschau=False):
    """Text für TIPPS.md oder VORSCHAU.md."""
    teile = [f"# {'Vorschau' if vorschau else 'Live-Tipps'} zum Stichtag {zeit(tag)} Uhr", ""]
    if vorschau:
        teile += ["> **Das ist kein Live-Tipp.** Die Vorschau zählt nicht in der Auswertung und kann sich noch ändern.", ""]
    teile += [f"- Modell: `{modell['version']}`",
              f"- Berechnet: {zeit(jetzt.tz_convert(tag.tz))} Uhr",
              f"- Frist für die Veröffentlichung: {zeit(frist)} Uhr",
              "- Alle Zeiten in London. In jeder Zeile ist der wahrscheinlichste Ausgang fett."]
    if fehlend:
        teile.append(("- Vor dem Stichtag noch offen: " if vorschau else "- **Unvollständig.** Es fehlen: ") + ", ".join(fehlend))
    return "\n".join([*teile, "", "## Wahrscheinlichkeiten", "", tipptabelle(tipps), "",
                      "## Elo-Rangliste", "", rangtabelle(tabelle), "",
                      "Spieldaten: [FPL-Core-Insights](https://github.com/olbauday/FPL-Core-Insights). "
                      "Die Ratings sind selbst berechnet. Keine Wettempfehlung.", ""])
