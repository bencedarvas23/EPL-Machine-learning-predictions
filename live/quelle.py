"""Spielplan und Ergebnisse der laufenden Saison laden und prüfen (Abschnitt 3)."""
import io
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from . import regeln

SPALTEN = ["match_id", "kickoff_time", "home_team", "away_team", "home_score", "away_score", "finished"]


class DatenFehler(SystemExit):
    """Beendet das Programm mit einer verständlichen Meldung. Es entsteht kein Tipp."""


def _verlange(bedingung, meldung):
    if not bedingung:
        raise DatenFehler(f"Datenprüfung fehlgeschlagen: {meldung}")


def _lade(adresse, versuche=6):
    """Lädt eine Datei. Kurze Ausfälle der Quelle überbrückt das Programm bis zu einer Minute."""
    for versuch in range(versuche):
        try:
            with urllib.request.urlopen(adresse, timeout=30) as antwort:
                return antwort.read()
        except (urllib.error.URLError, TimeoutError) as fehler:
            if versuch == versuche - 1:
                raise DatenFehler(f"Die Datenquelle ist nicht erreichbar: {adresse} ({fehler})")
            time.sleep(2 ** (versuch + 1))


def hole():
    """Lädt alle Spielrunden und liefert die geprüfte Tabelle der Saison."""
    adressen = [f"{regeln.QUELLE}/By%20Tournament/{urllib.parse.quote('Premier League')}/GW{runde}/{datei}.csv"
                for runde in regeln.SPIELRUNDEN for datei in ("fixtures", "matches")]
    with ThreadPoolExecutor(8) as helfer:
        tabellen = [pd.read_csv(io.BytesIO(inhalt), usecols=SPALTEN) for inhalt in helfer.map(_lade, adressen)]
    return bereite_auf(pd.concat(tabellen, ignore_index=True))


def bereite_auf(roh, korrekturen=None):
    """Bringt die Rohdaten in unsere Form und prüft sie.

    Spielplan und Ergebnisdateien enthalten dieselben Spiele. Sagen sie nicht
    dasselbe, bricht das Programm ab.
    """
    roh = roh[SPALTEN].copy()
    wahrheit = roh["finished"].astype(str).str.lower()
    _verlange(wahrheit.isin(["true", "false"]).all(), "Unklar, ob ein Spiel beendet ist.")
    # Zwischenstände laufender Spiele interessieren nicht und können je nach Datei verschieden sein.
    roh["finished"] = wahrheit == "true"
    roh.loc[~roh["finished"], ["home_score", "away_score"]] = float("nan")
    roh = roh.drop_duplicates()
    doppelt = roh.loc[roh["match_id"].duplicated(), "match_id"].unique()
    _verlange(len(doppelt) == 0, f"Widersprüchliche Angaben zu {', '.join(map(str, doppelt))}.")
    for spalte in ("home_team", "away_team"):
        unbekannt = set(roh[spalte]) - set(regeln.VEREINE)
        _verlange(not unbekannt, f"Unbekannte Vereinsnummer {sorted(unbekannt, key=str)}.")

    spiele = pd.DataFrame({
        "spiel": roh["match_id"],
        "anpfiff": pd.to_datetime(roh["kickoff_time"], utc=True, format="ISO8601").dt.tz_convert(regeln.LONDON),
        "heim": roh["home_team"].map(regeln.VEREINE),
        "gast": roh["away_team"].map(regeln.VEREINE),
        "tore_heim": roh["home_score"], "tore_gast": roh["away_score"],
        "beendet": roh["finished"]})
    korrigiere(spiele, pd.read_csv(regeln.KORREKTUREN) if korrekturen is None else korrekturen)
    pruefe(spiele)
    return spiele.sort_values(["anpfiff", "heim"], kind="stable").reset_index(drop=True)


def korrigiere(spiele, korrekturen):
    """Trägt belegte Korrekturen aus live/korrekturen.csv ein."""
    for k in korrekturen.itertuples():
        treffer = (spiele["heim"] == k.heim) & (spiele["gast"] == k.gast)
        _verlange(treffer.sum() == 1, f"Die Korrektur {k.heim} gegen {k.gast} passt zu keinem Spiel.")
        _verlange(isinstance(k.grund, str) and isinstance(k.beleg, str),
                  f"Der Korrektur {k.heim} gegen {k.gast} fehlt Grund oder Beleg.")
        spiele.loc[treffer, ["tore_heim", "tore_gast"]] = [k.tore_heim, k.tore_gast]
        spiele.loc[treffer, "beendet"] = True


def pruefe(spiele):
    _verlange(set(spiele["heim"]) == set(spiele["gast"]) == set(regeln.VEREINE.values()),
              "Es sind nicht genau die 20 bekannten Vereine.")
    _verlange((spiele["heim"] != spiele["gast"]).all(), "Ein Team spielt gegen sich selbst.")
    _verlange(len(spiele) == 380 and not spiele.duplicated(["heim", "gast"]).any(),
              f"{len(spiele)} Spiele statt 380 verschiedener Paarungen.")
    gespielt = spiele[spiele["beendet"]]
    for spalte in ("tore_heim", "tore_gast"):
        tore = pd.to_numeric(gespielt[spalte], errors="coerce")
        _verlange((tore.notna() & (tore >= 0) & (tore % 1 == 0)).all(), "Tore müssen ganze Zahlen ab 0 sein.")
    _verlange(gespielt["anpfiff"].notna().all(), "Ein beendetes Spiel hat keinen Termin.")
    anfang, ende = (pd.Timestamp(jahr, 8, 1, tz=regeln.LONDON) for jahr in (regeln.SAISON, regeln.SAISON + 1))
    termine = spiele["anpfiff"].dropna()
    _verlange(((termine >= anfang) & (termine < ende)).all(), "Ein Termin liegt ausserhalb der Saison.")
    # Pro Tag höchstens ein Spiel je Team, sonst wäre die Reihenfolge unklar.
    tage = pd.concat([pd.DataFrame({"tag": spiele["anpfiff"].dt.date, "team": spiele[ort]})
                      for ort in ("heim", "gast")]).dropna()
    _verlange(not tage.duplicated().any(), "Ein Team spielt zweimal am selben Tag.")


def pruefe_zeit(spiele, jetzt):
    frueh = spiele[spiele["beendet"] & (spiele["anpfiff"] > jetzt)]
    _verlange(frueh.empty, "Ein Spiel gilt als beendet, obwohl es noch nicht begonnen hat.")


def vergleiche(vorher, jetzt):
    """Unterschiede zum letzten veröffentlichten Datenstand.

    Verschwundene Ergebnisse stoppen das Programm, geänderte werden gemeldet.
    """
    paar = ["heim", "gast"]
    alt = vorher[vorher["beendet"]].merge(jetzt, on=paar, how="left", suffixes=("_alt", ""))
    weg = alt[alt["beendet"].isna() | (alt["beendet"] == False)]                        # noqa: E712
    _verlange(weg.empty, "Beendete Spiele fehlen jetzt: "
              + ", ".join(f"{z.heim} gegen {z.gast}" for z in weg.itertuples()))
    anders = alt[(alt["tore_heim"] != alt["tore_heim_alt"]) | (alt["tore_gast"] != alt["tore_gast_alt"])]
    return [f"{z.heim} gegen {z.gast}: vorher {z.tore_heim_alt:.0f}:{z.tore_gast_alt:.0f}, "
            f"jetzt {z.tore_heim:.0f}:{z.tore_gast:.0f}" for z in anders.itertuples()]
