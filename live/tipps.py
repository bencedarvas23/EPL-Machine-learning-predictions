"""Tipps für einen Stichtag berechnen und speichern (Abschnitte 4 und 5)."""
import hashlib
import json
import shutil

import numpy as np
import pandas as pd

from epl import daten

from . import anzeige, modell as m, rating, regeln

AUSGAENGE = ["p_heim", "p_remis", "p_gast"]


def stichtag(zeitpunkt):
    """Beginn des Zeitraums, in den ein Zeitpunkt fällt (Dienstag oder Freitag, 00:00 Uhr London)."""
    tag = zeitpunkt.tz_convert(regeln.LONDON).tz_localize(None).normalize()
    return daten.stichtag(pd.Series([tag])).iloc[0].tz_localize(regeln.LONDON)


def im_zeitraum(spiele, tag):
    return spiele[(spiele["anpfiff"] >= tag) & (spiele["anpfiff"] < regeln.zeitraum_ende(tag))]


def frist(spiele):
    """Späteste Veröffentlichung für alle Spiele eines Zeitraums."""
    return spiele["anpfiff"].min() - regeln.FRIST_VOR_ANPFIFF


def berechne(spiele, tag, modell, start):
    """Tipps und Ratings für den Zeitraum ab `tag`.

    Verwendet werden nur Spiele mit Anpfiff vor dem Stichtag. Spätere Ergebnisse
    bleiben ausgeschlossen, auch wenn sie schon vorliegen.
    """
    vorher = spiele[spiele["anpfiff"] < tag]
    fehlend = [f"{z.heim} gegen {z.gast}" for z in vorher[~vorher["beendet"]].itertuples()]
    ratings = rating.nachfuehren(start, vorher[vorher["beendet"]], modell["H"], modell["K"])

    tipps = im_zeitraum(spiele, tag)[["spiel", "anpfiff", "heim", "gast"]].reset_index(drop=True)
    tipps["rating_heim"] = tipps["heim"].map(ratings).astype(float)
    tipps["rating_gast"] = tipps["gast"].map(ratings).astype(float)
    tipps["differenz"] = tipps["rating_heim"] - tipps["rating_gast"]
    tipps[AUSGAENGE] = m.wahrscheinlichkeiten(modell, tipps["differenz"])
    P = tipps[AUSGAENGE].to_numpy()
    if not (np.isfinite(P).all() and (P > 0).all() and np.allclose(P.sum(axis=1), 1, atol=1e-12)):
        raise SystemExit("Die Wahrscheinlichkeiten sind ungültig.")
    return tipps, ratings, fehlend


def rangliste(ratings, start, spiele, tag):
    """Elo-Rangliste am Stichtag."""
    gespielt = spiele[spiele["beendet"] & (spiele["anpfiff"] < tag)]
    anzahl = pd.concat([gespielt["heim"], gespielt["gast"]]).value_counts()
    tabelle = pd.DataFrame({"team": list(ratings), "rating": [float(v) for v in ratings.values()]})
    tabelle["seit_saisonstart"] = tabelle["rating"] - tabelle["team"].map(start).astype(float)
    tabelle["spiele"] = tabelle["team"].map(anzahl).fillna(0).astype(int)
    tabelle = tabelle.sort_values(["rating", "team"], ascending=[False, True]).reset_index(drop=True)
    tabelle.insert(0, "rang", tabelle.index + 1)
    return tabelle


def als_csv(tabelle):
    """CSV mit voller Genauigkeit und überall gleichen Zeilenenden. Zeiten in UTC."""
    tabelle = tabelle.copy()
    if "anpfiff" in tabelle:
        tabelle["anpfiff"] = tabelle["anpfiff"].dt.tz_convert("UTC").dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    for spalte in ("tore_heim", "tore_gast"):
        if spalte in tabelle:
            tabelle[spalte] = tabelle[spalte].astype("Int64")
    return tabelle.to_csv(index=False, lineterminator="\n").encode()


def lies_spieldaten(datei):
    spiele = pd.read_csv(datei)
    spiele["anpfiff"] = pd.to_datetime(spiele["anpfiff"], utc=True).dt.tz_convert(regeln.LONDON)
    return spiele


def letzter_datenstand():
    dateien = sorted(regeln.TIPPS.glob("*/spieldaten.csv"))
    return lies_spieldaten(dateien[-1]) if dateien else None


def programm_pruefsumme():
    h = hashlib.sha256()
    for datei in sorted([*(regeln.WURZEL / "live").glob("*.py"), regeln.WURZEL / "tippliste.py"]):
        h.update(datei.name.encode() + datei.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def speichere(spiele, tag, modell, start, jetzt, hinweise):
    """Schreibt die Dateien eines Stichtags. Ein bestehender Ordner wird nie verändert."""
    ordner = regeln.TIPPS / f"{tag:%Y-%m-%d}"
    if ordner.exists():
        raise SystemExit(f"Für den {tag:%d.%m.%Y} gibt es bereits Tipps. Sie bleiben unverändert.")
    tipps, ratings, fehlend = berechne(spiele, tag, modell, start)
    vermerk = "unvollständig" if fehlend else "vollständig"
    spieldaten = als_csv(spiele)
    pruefsumme = hashlib.sha256(spieldaten).hexdigest()
    berechnet = f"{jetzt.tz_convert('UTC'):%Y-%m-%dT%H:%M:%SZ}"
    letzte = frist(im_zeitraum(spiele, tag))

    voll = tipps.assign(modellversion=modell["version"], kennung_festlegung=modell["kennung_festlegung"],
                        pruefsumme_spieldaten=pruefsumme, vermerk=vermerk)
    voll.insert(1, "saison", modell["saison"])
    voll.insert(2, "stichtag", f"{tag:%Y-%m-%d}")
    voll.insert(3, "berechnet_am", berechnet)
    tabelle = rangliste(ratings, start, spiele, tag)
    angaben = {
        "stichtag": f"{tag.isoformat()} ({regeln.LONDON})", "berechnet_am": berechnet,
        "frist": f"{letzte.tz_convert('UTC'):%Y-%m-%dT%H:%M:%SZ}", "spiele": len(tipps),
        "vermerk": vermerk, "fehlende_ergebnisse": fehlend, "geaenderte_ergebnisse": hinweise,
        "korrekturen": pd.read_csv(regeln.KORREKTUREN).to_dict("records"),
        "modellversion": modell["version"], "kennung_modell": modell["kennung"],
        "kennung_festlegung": modell["kennung_festlegung"], "programm_sha256": programm_pruefsumme(),
        "tipps_sha256": hashlib.sha256(als_csv(voll)).hexdigest(), "spieldaten_sha256": pruefsumme,
        "quelle": "https://github.com/olbauday/FPL-Core-Insights"}

    # Zuerst vollständig in einen Zwischenordner, damit nie ein halber Stichtag entsteht.
    regeln.TIPPS.mkdir(exist_ok=True)
    entwurf = regeln.TIPPS / f".entwurf-{ordner.name}"
    shutil.rmtree(entwurf, ignore_errors=True)
    entwurf.mkdir()
    (entwurf / "tipps.csv").write_bytes(als_csv(voll))
    (entwurf / "spieldaten.csv").write_bytes(spieldaten)
    (entwurf / "rangliste.csv").write_bytes(als_csv(tabelle))
    (entwurf / "angaben.json").write_text(json.dumps(angaben, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (entwurf / "TIPPS.md").write_text(anzeige.seite(tipps, tabelle, tag, letzte, jetzt, modell, fehlend), encoding="utf-8")
    entwurf.rename(ordner)
    return ordner, tipps


def speichere_vorschau(spiele, tag, modell, start, jetzt):
    """Vorschau für den nächsten Zeitraum. Sie ist kein Live-Tipp und wird jedes Mal ersetzt."""
    tipps, ratings, fehlend = berechne(spiele, tag, modell, start)
    tabelle = rangliste(ratings, start, spiele, tag)
    regeln.VORSCHAU.mkdir(exist_ok=True)
    (regeln.VORSCHAU / "vorschau.csv").write_bytes(als_csv(tipps))
    (regeln.VORSCHAU / "rangliste.csv").write_bytes(als_csv(tabelle))
    (regeln.VORSCHAU / "VORSCHAU.md").write_text(
        anzeige.seite(tipps, tabelle, tag, frist(im_zeitraum(spiele, tag)), jetzt, modell, fehlend, vorschau=True),
        encoding="utf-8")
    return tipps, tabelle, fehlend
