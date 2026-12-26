"""Kontrolltests für die Live-Prognosen. Aufruf: python -m pytest

Die Saison 2025/26 dient hier als «laufende» Saison. Ihre Ergebnisse sind bekannt, und
die Studie hat ihre Wahrscheinlichkeiten bereits gespeichert.
"""
import json

import numpy as np
import pandas as pd
import pytest

import tippliste
from epl import plan
from epl.daten import lade_spiele
from live import anzeige, modell as m, quelle, rating, regeln, tipps

P = tipps.AUSGAENGE


@pytest.fixture(scope="module")
def historie():
    return lade_spiele()


@pytest.fixture(scope="module")
def saison(historie):
    s = historie[historie["saison"] == 2025]
    return pd.DataFrame({
        "spiel": [f"s{i}" for i in range(len(s))],
        "anpfiff": (s["datum"] + pd.Timedelta(hours=15)).dt.tz_localize(regeln.LONDON).to_numpy(),
        "heim": s["heim"].to_numpy(), "gast": s["gast"].to_numpy(),
        "tore_heim": s["tore_heim"].to_numpy(float), "tore_gast": s["tore_gast"].to_numpy(float),
        "beendet": True}).assign(anpfiff=lambda d: pd.to_datetime(d["anpfiff"], utc=True).dt.tz_convert(regeln.LONDON))


@pytest.fixture(scope="module")
def damals(historie, saison):
    """Modell und Startratings, wie sie vor der Saison 2025/26 gewesen wären."""
    bisher = historie[historie["saison"] < 2025]
    modell = m.trainiere(bisher, 95, 15, 1.0)
    return modell, rating.saisonstart(bisher, saison["heim"], 95, 15, 1.0)


def london(text):
    return pd.Timestamp(text, tz=regeln.LONDON)


# --- Kontrolltest A: dieselben Zahlen wie in der Studie ----------------------------------

def test_a_gleich_wie_die_studie(saison, damals):
    stichtage = sorted({tipps.stichtag(t) for t in saison["anpfiff"]})
    alle = pd.concat([tipps.berechne(saison, tag, *damals)[0] for tag in stichtage])
    studie = pd.read_csv(plan.WURZEL / "ergebnisse" / "3_prognosen.csv", float_precision="round_trip")
    beide = alle.merge(studie[studie["saison"] == 2025], on=["heim", "gast"], validate="one_to_one")
    assert len(beide) == 380
    spalten = ["Elo: heim", "Elo: remis", "Elo: gast"]
    assert np.abs(beide[P].to_numpy() - beide[spalten].to_numpy()).max() < 1e-8


def test_gespeichertes_modell_laesst_sich_nachrechnen(historie):
    modell = m.lade()
    neu = m.trainiere(historie, modell["H"], modell["K"], modell["r"])
    assert neu["training"] == modell["training"] == {"von": "2001/02", "spiele": 9500, "bis": "2025/26"}
    x = np.linspace(-400, 400, 81)
    assert np.abs(m.wahrscheinlichkeiten(neu, x) - m.wahrscheinlichkeiten(modell, x)).max() < 1e-8


def test_beispiele_aus_dem_readme(historie):
    modell = m.lade()
    werte = (100 * m.wahrscheinlichkeiten(modell, [-200, -100, 0, 100, 200])).round(1).tolist()
    assert werte == [[20.9, 25.4, 53.7], [32.3, 27.5, 40.2], [45.5, 27.0, 27.4], [58.6, 24.3, 17.1], [69.9, 20.3, 9.9]]
    start = rating.saisonstart(historie, regeln.VEREINE.values(), 95, 15, 1.0)
    assert {round(float(start[t]), 1) for t in regeln.AUFSTEIGER} == {1362.6}
    assert round(float(start["Arsenal"]), 1) == 1702.6 and len(start) == 20


# --- Kontrolltest B: kein Blick in die Zukunft --------------------------------------------

@pytest.mark.parametrize("tag", ["2025-12-26", "2025-12-30", "2026-04-10"])
def test_b_spaetere_ergebnisse_aendern_nichts(saison, damals, tag):
    tag = london(tag)
    vorher = tipps.berechne(saison, tag, *damals)[0]
    assert len(vorher)
    spaeter = saison.copy()
    ab = spaeter["anpfiff"] >= tag
    spaeter.loc[ab, ["tore_heim", "tore_gast"]] = [9.0, 0.0]
    pd.testing.assert_frame_equal(vorher, tipps.berechne(spaeter, tag, *damals)[0])
    # Gegenprobe: Ein früheres Ergebnis muss sich auswirken.
    frueher = saison.copy()
    frueher.loc[~ab, ["tore_heim", "tore_gast"]] = [9.0, 0.0]
    assert np.abs(tipps.berechne(frueher, tag, *damals)[0][P].to_numpy() - vorher[P].to_numpy()).max() > 0.01


def test_stichtage_gelten_in_london():
    # 23:30 UTC am Donnerstag ist im Sommer schon Freitag in London, im Winter nicht.
    assert tipps.stichtag(pd.Timestamp("2026-08-27 23:30", tz="UTC")) == london("2026-08-28")
    assert tipps.stichtag(pd.Timestamp("2026-12-24 23:30", tz="UTC")) == london("2026-12-22")
    assert regeln.zeitraum_ende(london("2026-10-23")) == london("2026-10-27")      # mit Zeitumstellung
    assert regeln.zeitraum_ende(london("2026-12-22")) == london("2026-12-25")


# --- Datenprüfung -------------------------------------------------------------------------

@pytest.fixture(scope="module")
def roh_vorlage():
    """Ein erfundener Spielplan im Format der Quelle. Die ersten 10 Spiele sind beendet."""
    nummern, zeilen = list(regeln.VEREINE), []
    for runde in range(38):
        dreh = nummern[1:][runde % 19:] + nummern[1:][:runde % 19]
        reihe = [nummern[0]] + dreh
        for i in range(10):
            paar = (reihe[i], reihe[19 - i])
            heim, gast = paar if runde < 19 else paar[::-1]
            tag = pd.Timestamp("2026-08-22") + pd.Timedelta(days=7 * runde)
            fertig = runde == 0
            zeilen.append([f"{heim}-{gast}", f"{tag:%Y-%m-%d}T14:00:00", heim, gast,
                           2.0 if fertig else np.nan, 1.0 if fertig else np.nan, fertig])
    return pd.DataFrame(zeilen, columns=quelle.SPALTEN)


@pytest.fixture
def roh(roh_vorlage):
    return roh_vorlage.copy()


KEINE = pd.DataFrame(columns=["heim", "gast", "tore_heim", "tore_gast", "grund", "beleg"])


def test_quelle_wird_uebersetzt(roh):
    doppelt = pd.concat([roh, roh])                       # Spielplan und Ergebnisse sind gleich
    spiele = quelle.bereite_auf(doppelt, KEINE)
    assert len(spiele) == 380 and spiele["beendet"].sum() == 10
    assert spiele["anpfiff"].iloc[0] == london("2026-08-22 15:00")                 # 14:00 UTC im Sommer
    assert set(spiele["heim"]) == set(regeln.VEREINE.values())


def fehler_unbekannter_verein(r): r.loc[5, "home_team"] = 999
def fehler_halbes_tor(r): r.loc[0, "home_score"] = 1.5
def fehler_negatives_tor(r): r.loc[0, "away_score"] = -1
def fehler_tor_fehlt(r): r.loc[0, "home_score"] = np.nan
def fehler_spiel_fehlt(r): r.drop(index=7, inplace=True)
def fehler_falsche_saison(r): r.loc[379, "kickoff_time"] = "2027-08-30T14:00:00"
def fehler_zweimal_am_tag(r): r.loc[10:19, "kickoff_time"] = "2026-08-22T18:00:00"
def fehler_beendet_unklar(r): r["finished"] = r["finished"].astype(object); r.loc[3, "finished"] = "vielleicht"


@pytest.mark.parametrize("stoere", [v for k, v in list(globals().items()) if k.startswith("fehler_")])
def test_fehler_stoppen_das_programm(roh, stoere):
    stoere(roh)
    with pytest.raises(quelle.DatenFehler, match="Datenprüfung"):
        quelle.bereite_auf(roh, KEINE)


def test_widerspruch_zwischen_den_dateien(roh):
    anders = roh.copy()
    anders.loc[0, "home_score"] = 3.0
    with pytest.raises(quelle.DatenFehler, match="Widersprüchlich"):
        quelle.bereite_auf(pd.concat([roh, anders]), KEINE)


def test_zwischenstaende_laufender_spiele_stoeren_nicht(roh):
    laufend = roh.copy()
    laufend.loc[12, ["home_score", "away_score"]] = [1.0, 0.0]          # nur eine Datei kennt den Zwischenstand
    spiele = quelle.bereite_auf(pd.concat([roh, laufend]), KEINE)
    assert len(spiele) == 380 and spiele.loc[~spiele["beendet"], ["tore_heim", "tore_gast"]].isna().all(axis=None)


def test_kurzer_ausfall_der_quelle(monkeypatch):
    fehler = quelle.urllib.error.HTTPError("https://example.org", 503, "Backend.max_conn reached", None, None)
    antworten, pausen = [fehler] * 5 + [quelle.io.BytesIO(b"daten")], []

    def oeffne(adresse, timeout):
        antwort = antworten.pop(0)
        if isinstance(antwort, Exception):
            raise antwort
        return antwort
    monkeypatch.setattr(quelle.urllib.request, "urlopen", oeffne)
    monkeypatch.setattr(quelle.time, "sleep", pausen.append)
    assert quelle._lade("https://example.org") == b"daten" and sum(pausen) == 62
    antworten[:] = [fehler] * 6
    with pytest.raises(quelle.DatenFehler, match="nicht erreichbar"):
        quelle._lade("https://example.org")


def test_beendet_vor_anpfiff(roh):
    with pytest.raises(quelle.DatenFehler, match="noch nicht begonnen"):
        quelle.pruefe_zeit(quelle.bereite_auf(roh, KEINE), london("2026-08-22 12:00"))


def test_vergleich_mit_dem_letzten_stand(roh):
    alt = quelle.bereite_auf(roh, KEINE)
    neu = alt.copy()
    neu.loc[neu.index[0], "tore_heim"] = 5.0
    assert quelle.vergleiche(alt, alt) == []
    assert "jetzt 5:1" in quelle.vergleiche(alt, neu)[0]
    neu.loc[neu.index[0], "beendet"] = False
    with pytest.raises(quelle.DatenFehler, match="fehlen jetzt"):
        quelle.vergleiche(alt, neu)


def test_korrektur_braucht_beleg(roh):
    erstes = quelle.bereite_auf(roh, KEINE).iloc[0]
    zeile = dict(heim=erstes["heim"], gast=erstes["gast"], tore_heim=0, tore_gast=0, grund="Tippfehler", beleg="Link")
    neu = quelle.bereite_auf(roh, pd.DataFrame([zeile])).set_index(["heim", "gast"])
    assert neu.loc[(erstes["heim"], erstes["gast"]), "tore_heim"] == 0
    with pytest.raises(quelle.DatenFehler, match="Beleg"):
        quelle.bereite_auf(roh, pd.DataFrame([zeile | {"beleg": np.nan}]))


# --- Ablauf an einem Stichtag -------------------------------------------------------------

@pytest.fixture
def ablauf(roh, tmp_path, monkeypatch):
    """Programm mit erfundenem Spielplan. Runde 2: Samstag, 29. August 2026, 15:00 Uhr London."""
    monkeypatch.setattr(regeln, "TIPPS", tmp_path / "tipps")
    monkeypatch.setattr(regeln, "VORSCHAU", tmp_path / "vorschau")
    zustand = {"roh": roh}
    monkeypatch.setattr(quelle, "hole", lambda: quelle.bereite_auf(zustand["roh"], KEINE))
    return zustand


def test_zeitfenster(ablauf):
    with pytest.raises(SystemExit, match="ab 09:00"):
        tippliste.live(london("2026-08-28 08:59"))
    with pytest.raises(SystemExit, match="Frist"):
        tippliste.live(london("2026-08-29 14:01"))
    assert not regeln.TIPPS.exists()
    tippliste.live(london("2026-08-29 14:00"))
    assert (regeln.TIPPS / "2026-08-28" / "tipps.csv").exists()


def test_dateien_und_schutz_vor_ueberschreiben(ablauf):
    tippliste.live(london("2026-08-28 09:00"))
    ordner = regeln.TIPPS / "2026-08-28"
    assert {d.name for d in ordner.iterdir()} == {"tipps.csv", "spieldaten.csv", "rangliste.csv", "angaben.json", "TIPPS.md"}
    liste, angaben = pd.read_csv(ordner / "tipps.csv"), json.loads((ordner / "angaben.json").read_text(encoding="utf-8"))
    assert len(liste) == 10 and (liste["vermerk"] == "vollständig").all()
    assert np.allclose(liste[P].sum(axis=1), 1, atol=1e-12)
    assert angaben["frist"] == "2026-08-29T13:00:00Z" and angaben["berechnet_am"] == "2026-08-28T08:00:00Z"
    # Die gespeicherten Spieldaten genügen, um die Tipps nachzurechnen.
    modell = m.lade()
    start = rating.saisonstart(lade_spiele(), regeln.VEREINE.values(), 95, 15, 1.0)
    nochmals = tipps.berechne(tipps.lies_spieldaten(ordner / "spieldaten.csv"), london("2026-08-28"), modell, start)[0]
    assert np.abs(nochmals[P].to_numpy() - liste[P].to_numpy()).max() < 1e-12
    inhalt = (ordner / "tipps.csv").read_bytes()
    with pytest.raises(SystemExit, match="bleiben unverändert"):
        tippliste.live(london("2026-08-28 10:00"))
    assert (ordner / "tipps.csv").read_bytes() == inhalt


def test_fehlendes_ergebnis(ablauf):
    ablauf["roh"].loc[0, ["home_score", "away_score", "finished"]] = [np.nan, np.nan, False]
    with pytest.raises(SystemExit, match="Es fehlen Ergebnisse"):
        tippliste.live(london("2026-08-28 09:00"))
    assert not regeln.TIPPS.exists()
    tippliste.live(london("2026-08-29 13:30"), unvollstaendig=True)
    ordner = regeln.TIPPS / "2026-08-28"
    assert (pd.read_csv(ordner / "tipps.csv")["vermerk"] == "unvollständig").all()
    assert "Unvollständig" in (ordner / "TIPPS.md").read_text(encoding="utf-8")


def test_verschobenes_spiel(ablauf):
    ablauf["roh"].loc[10, "kickoff_time"] = "2026-09-01T19:00:00"      # Samstag -> Dienstag
    ablauf["roh"].loc[11, "kickoff_time"] = np.nan                       # noch ohne neuen Termin
    tippliste.live(london("2026-08-28 09:00"))
    liste = pd.read_csv(regeln.TIPPS / "2026-08-28" / "tipps.csv")
    assert len(liste) == 8 and not set(liste["spiel"]) & set(ablauf["roh"].loc[[10, 11], "match_id"])


def test_zeitraum_ohne_spiele(ablauf):
    tippliste.live(london("2026-08-25 09:00"))
    assert not regeln.TIPPS.exists()


def test_vorschau_ist_kein_live_tipp(ablauf):
    tippliste.vorschau(london("2026-08-26 12:00"))
    text = (regeln.VORSCHAU / "VORSCHAU.md").read_text(encoding="utf-8")
    assert "kein Live-Tipp" in text and not regeln.TIPPS.exists()


def test_veraendertes_modell_faellt_auf(tmp_path, monkeypatch):
    inhalt = json.loads(m.datei().read_text(encoding="utf-8"))
    monkeypatch.setattr(regeln, "MODELLE", tmp_path)
    inhalt["gewichte"][0] += 0.01
    m.datei().write_text(json.dumps(inhalt), encoding="utf-8")
    with pytest.raises(SystemExit, match="nachträglich verändert"):
        m.lade()
    with pytest.raises(SystemExit, match="nicht überschrieben"):
        m.lege_fest(None)


def test_zahlen_auf_deutsch():
    assert [anzeige.zahl(1702.6, 1), anzeige.zahl(-0.3, 0, True), anzeige.zahl(-12, 0, True), anzeige.zahl(5, 0, True)] \
        == ["1’702,6", "0", "−12", "+5"]
