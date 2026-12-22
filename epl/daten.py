"""Spieldaten laden, prüfen und den Prognosezeiträumen zuordnen."""
import pandas as pd

from . import plan


def lade_spiele(bis_saison=plan.LETZTE_SAISON):
    """Liest alle Saisondateien ab 2000/01 bis einschliesslich `bis_saison`."""
    teile = []
    for jahr in range(plan.ERSTE_SAISON, bis_saison + 1):
        datei = plan.DATEN / f"season-{jahr % 100:02d}{(jahr + 1) % 100:02d}.csv"
        df = pd.read_csv(datei, usecols=["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR"])
        df.insert(0, "saison", jahr)
        teile.append(df)
    spiele = pd.concat(teile, ignore_index=True).rename(columns={
        "Date": "datum", "HomeTeam": "heim", "AwayTeam": "gast",
        "FTHG": "tore_heim", "FTAG": "tore_gast", "FTR": "kuerzel"})
    spiele["datum"] = pd.to_datetime(spiele["datum"], format="%Y-%m-%d")
    pruefe(spiele)
    return ergaenze_zeitraeume(spiele.drop(columns="kuerzel"))


def pruefe(spiele):
    """Bricht mit einer klaren Meldung ab, wenn mit den Daten etwas nicht stimmt."""
    def verlange(bedingung, meldung):
        if not bedingung:
            raise ValueError(f"Datenprüfung fehlgeschlagen: {meldung}")

    verlange(not spiele.isna().any().any(), "Es fehlen Werte.")
    for spalte in ("tore_heim", "tore_gast"):
        tore = spiele[spalte]
        verlange(pd.api.types.is_numeric_dtype(tore) and ((tore >= 0) & (tore % 1 == 0)).all(),
                 "Tore müssen ganze Zahlen ab 0 sein.")
    for jahr, s in spiele.groupby("saison"):
        name = plan.saisonname(jahr)
        verlange(len(s) == 380, f"{name} hat {len(s)} statt 380 Spiele.")
        verlange(s["heim"].nunique() == 20 and set(s["heim"]) == set(s["gast"]),
                 f"{name} hat nicht genau 20 Teams.")
        verlange(not s.duplicated(["heim", "gast"]).any(), f"{name} enthält Paarungen doppelt.")
        verlange((s["heim"] != s["gast"]).all(), f"{name}: Ein Team spielt gegen sich selbst.")
        verlange(s["datum"].min() >= pd.Timestamp(jahr, 8, 1)
                 and s["datum"].max() < pd.Timestamp(jahr + 1, 8, 1),
                 f"{name} enthält Termine ausserhalb der Saison.")
        # Pro Tag höchstens ein Spiel je Team, sonst wäre die Reihenfolge unklar.
        je_team = pd.concat([s[["datum", "heim"]].set_axis(["datum", "team"], axis=1),
                             s[["datum", "gast"]].set_axis(["datum", "team"], axis=1)])
        verlange(not je_team.duplicated().any(), f"{name}: Ein Team spielt zweimal am selben Tag.")
    diff = spiele["tore_heim"] - spiele["tore_gast"]
    erwartet = diff.map(lambda d: "H" if d > 0 else "D" if d == 0 else "A")
    verlange((erwartet == spiele["kuerzel"]).all(), "Ergebnis und Tore passen nicht zusammen.")
    teams = spiele.groupby("saison")["heim"].agg(set)
    for jahr in teams.index[1:]:
        verlange(len(teams[jahr] - teams[jahr - 1]) == 3,
                 f"{plan.saisonname(jahr)} hat nicht genau drei Aufsteiger "
                 "(unterschiedlich geschriebene Teamnamen?).")


def stichtag(datum):
    """Beginn des Prognosezeitraums (00:00 Uhr in London).

    Dienstag bis Donnerstag -> Dienstag, Freitag bis Montag -> Freitag.
    """
    wochentag = datum.dt.dayofweek                       # Montag = 0 ... Sonntag = 6
    seit_dienstag = (wochentag - 1) % 7                  # Dienstag = 0 ... Montag = 6
    zurueck = seit_dienstag.where(seit_dienstag < 3, seit_dienstag - 3)
    return datum - pd.to_timedelta(zurueck, unit="D")


def ergaenze_zeitraeume(spiele):
    """Ordnet jedem Spiel Ausgang, Stichtag, Spielwoche und Abschnitt zu."""
    spiele = spiele.sort_values(["datum", "heim"], kind="stable").reset_index(drop=True)
    diff = spiele["tore_heim"] - spiele["tore_gast"]
    spiele["ausgang"] = diff.map(lambda d: 0 if d > 0 else 1 if d == 0 else 2)
    spiele["stichtag"] = stichtag(spiele["datum"])
    # Spielwoche für den Bootstrap: Dienstag bis Montag
    spiele["woche"] = spiele["datum"] - pd.to_timedelta((spiele["datum"].dt.dayofweek - 1) % 7, unit="D")
    # Abschnitte, über deren Grenzen kein Bootstrap-Block reichen darf
    nach_pause = (spiele["saison"] == 2019) & (spiele["datum"] >= plan.NEUSTART_2020)
    spiele["abschnitt"] = spiele["saison"].map(plan.saisonname) + nach_pause.map(
        {True: " nach der Pause", False: ""})
    return spiele
