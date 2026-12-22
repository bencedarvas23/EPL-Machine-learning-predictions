"""Daten für die Website zusammenstellen. Gezeichnet wird im Browser (website/app.js)."""
import json

import pandas as pd

from . import auswertung, rating, regeln, tipps

SPIELDAUER = pd.Timedelta(hours=4)        # so lange gilt ein begonnenes Spiel noch als laufend


def _zeit(t):
    return None if pd.isna(t) else f"{t.tz_convert('UTC'):%Y-%m-%dT%H:%M:%SZ}"


def _tore(s):
    return [int(s.tore_heim), int(s.tore_gast)] if s.beendet else None


def naechste_runde(spiele, jetzt, modell, start):
    """Der laufende oder nächste Zeitraum: Live-Tipps, Vorschau oder verpasste Frist."""
    offen = spiele[~spiele["beendet"] & (spiele["anpfiff"] > jetzt - SPIELDAUER)]
    if offen.empty:
        return None
    tag = tipps.stichtag(offen["anpfiff"].min())
    runde = tipps.im_zeitraum(spiele, tag)
    verzeichnis = auswertung.lies_verzeichnis().set_index("stichtag")
    name, release = f"{tag:%Y-%m-%d}", None
    if name in verzeichnis.index:
        art, release = "live", verzeichnis.loc[name]
        liste = pd.read_csv(regeln.TIPPS / name / "tipps.csv", float_precision="round_trip")
    else:
        art = "vorschau" if jetzt <= tipps.frist(runde) else "verpasst"
        liste = tipps.berechne(spiele, tag, modell, start)[0] if art == "vorschau" else pd.DataFrame(columns=["heim", "gast"])
    werte = {(z.heim, z.gast): z for z in liste.itertuples()}
    zeilen = []
    for s in runde.itertuples():
        z = werte.get((s.heim, s.gast))
        zeilen.append({"anpfiff": _zeit(s.anpfiff), "heim": s.heim, "gast": s.gast, "tore": _tore(s),
                       "differenz": round(z.differenz, 1) if z else None,
                       "p": [round(getattr(z, p), 6) for p in tipps.AUSGAENGE] if z else None})
    return {"art": art, "stichtag": name, "ab": _zeit(tag + regeln.VEROEFFENTLICHUNG_AB),
            "frist": _zeit(tipps.frist(runde)), "spiele": zeilen,
            "release": None if release is None else {"adresse": release["adresse"], "zeit": release["veroeffentlicht_am"]},
            "vermerk": liste["vermerk"].iloc[0] if art == "live" else None}


def spaetere_spiele(spiele, runde):
    if runde is None:
        return []
    ab = regeln.zeitraum_ende(pd.Timestamp(runde["stichtag"], tz=regeln.LONDON))
    spaeter = spiele[~spiele["beendet"] & ((spiele["anpfiff"] >= ab) | spiele["anpfiff"].isna())]
    return [{"anpfiff": _zeit(s.anpfiff), "heim": s.heim, "gast": s.gast} for s in spaeter.itertuples()]


def rangliste(spiele, modell, start):
    """Aktuelle Ratings nach allen beendeten Spielen und ihr Verlauf seit Saisonbeginn."""
    gespielt = spiele[spiele["beendet"]]
    ratings, tage, verlauf = start, [None], [start]
    for _, zeitraum in gespielt.groupby(gespielt["anpfiff"].map(tipps.stichtag), sort=True):
        ratings = rating.nachfuehren(ratings, zeitraum, modell["H"], modell["K"])
        tage.append(f"{zeitraum['anpfiff'].max():%Y-%m-%d}")
        verlauf.append(ratings)
    ende = pd.Timestamp.max.tz_localize("UTC")
    teams = [{"team": z.team, "rating": round(z.rating, 4), "aenderung": round(z.seit_saisonstart, 4), "spiele": z.spiele,
              "verlauf": [round(float(v[z.team]), 4) for v in verlauf]}
             for z in tipps.rangliste(ratings, start, spiele, ende).itertuples()]
    return {"tage": tage, "teams": teams}


def bilanz(spiele, modell, jetzt):
    b = auswertung.bilanz(spiele, modell, jetzt)
    if b is None:
        return None
    liste = [{"anpfiff": _zeit(z.anpfiff), "heim": z.heim, "gast": z.gast, "p": [round(getattr(z, p), 6) for p in tipps.AUSGAENGE],
              "tore": _tore(z), "status": z.status, "vermerk": z.vermerk, "adresse": z.adresse}
             for z in b["tipps"].itertuples()]
    fehlt = [{"anpfiff": _zeit(z.anpfiff), "heim": z.heim, "gast": z.gast, "grund": z.grund} for z in b["ohne_tipp"].itertuples()]
    kalibrierung = None if b["kalibrierung"] is None else b["kalibrierung"].to_dict("records")
    return {**{k: b[k] for k in ("vorlaeufig", "gesamt", "ohne_unvollstaendige")},
            "kalibrierung": kalibrierung, "tipps": liste, "ohne_tipp": fehlt}


def schreibe(spiele, modell, start, jetzt, warnung=None):
    """Schreibt website/daten.json und meldet, ob sich etwas geändert hat."""
    runde = naechste_runde(spiele, jetzt, modell, start)
    letztes = spiele.loc[spiele["beendet"], "anpfiff"].max()
    daten = {"warnung": warnung, "letztes_spiel": _zeit(letztes), "saison": modell["saison"],
             "modell": {k: modell[k] for k in ("version", "H", "K", "mittelwert", "streuung", "grundwerte", "gewichte",
                                               "liga_haeufigkeiten")},
             "runde": runde, "spaeter": spaetere_spiele(spiele, runde),
             "rangliste": rangliste(spiele, modell, start), "bilanz": bilanz(spiele, modell, jetzt)}
    datei = regeln.WURZEL / "website" / "daten.json"
    alt = json.loads(datei.read_text(encoding="utf-8")) if datei.exists() else {}
    if {k: v for k, v in alt.items() if k != "erstellt"} == json.loads(json.dumps(daten)):
        return False
    daten["erstellt"] = _zeit(jetzt)
    datei.parent.mkdir(exist_ok=True)
    datei.write_text(json.dumps(daten, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return True
