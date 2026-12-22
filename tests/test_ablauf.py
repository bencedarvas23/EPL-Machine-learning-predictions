"""Tests für Nachweis, Export und Bericht. Aufruf: python -m pytest

Der ganze Ablauf läuft hier verkleinert in einem eigenen Ordner: wenige Kombinationen,
wenige Bootstrap-Ziehungen, und statt der Testsaisons wird 2023/24 verwendet.
"""
import json
import shutil
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

import studie
from epl import bericht, bewertung, nachweis, plan
from epl.daten import lade_spiele, pruefe


def verkleinere(mp, ordner):
    for name, wert in {"ERGEBNISSE": ordner / "ergebnisse", "ARCHIV": ordner / "archiv",
                       "BERICHT": ordner / "ERGEBNISSE.md", "WERTE_H": [60, 95], "WERTE_K": [15, 20],
                       "WERTE_R": [0.75, 1.0], "WIEDERHOLUNGEN": 100, "SAISONS_TEST": [2023],
                       "SAISONS_VERGLEICH": [2019, 2020, 2021, 2022]}.items():
        mp.setattr(plan, name, wert)


@pytest.fixture(scope="module")
def fertiger_lauf(tmp_path_factory):
    ordner = tmp_path_factory.mktemp("lauf")
    with pytest.MonkeyPatch.context() as mp:
        verkleinere(mp, ordner)
        for schritt in ("parameterwahl", "vergleich", "test", "bericht"):
            studie.SCHRITTE[schritt]()
    return ordner


@pytest.fixture
def lauf(fertiger_lauf, tmp_path, monkeypatch):
    """Eine frische Kopie des fertigen Laufs, die der Test verändern darf."""
    shutil.copytree(fertiger_lauf, tmp_path, dirs_exist_ok=True)
    verkleinere(monkeypatch, tmp_path)
    return tmp_path


def aendere(name, **werte):
    datei = plan.ERGEBNISSE / name
    datei.write_text(json.dumps(json.loads(datei.read_text(encoding="utf-8")) | werte), encoding="utf-8")


def lies(name):
    return json.loads((plan.ERGEBNISSE / name).read_text(encoding="utf-8"))


# --- Gespeicherte Entscheidungen --------------------------------------------------------

def test_geaenderte_parameterwahl_faellt_auf(lauf):
    aendere(nachweis.WAHL, H=90)
    for schritt in (studie.vergleich, studie.test, studie.bericht):
        with pytest.raises(SystemExit, match="nachträglich verändert"):
            schritt()


def test_wahl_muss_auf_rang_eins_stehen(lauf):
    """Auch mit passender Kennung muss die Wahl zur Rangliste passen."""
    wahl = lies(nachweis.WAHL)
    anderer = 60 if wahl["H"] == 95 else 95
    aendere(nachweis.WAHL, H=anderer, kennung=nachweis.kennung(wahl | {"H": anderer}))
    with pytest.raises(SystemExit, match="Rang 1"):
        studie.vergleich()


def test_geaenderte_rangliste_faellt_auf(lauf):
    datei = plan.ERGEBNISSE / nachweis.RANGLISTE
    datei.write_text(datei.read_text(encoding="utf-8").replace("95", "90", 1), encoding="utf-8")
    with pytest.raises(SystemExit, match=nachweis.RANGLISTE):
        studie.vergleich()


@pytest.mark.parametrize("aenderung", [
    {"H": 90}, {"K": 30}, {"r": 0.5}, {"modell_fuer_live": "anderes"}, {"intervall": [-0.01, -0.001]},
    {"regel": "immer Elo + Form"}, {"blocklaenge": 5}])
def test_geaenderte_festlegung_faellt_auf(lauf, aenderung):
    aendere(nachweis.FESTLEGUNG, **aenderung)
    for schritt in (studie.test, studie.bericht):
        with pytest.raises(SystemExit, match="nachträglich verändert"):
            schritt()


def test_veralteter_stand_faellt_auf(lauf, monkeypatch):
    (plan.ERGEBNISSE / nachweis.PROTOKOLL).unlink()
    monkeypatch.setattr(nachweis, "stand", lambda bis_saison=None: "neue Methode")
    with pytest.raises(SystemExit, match="seit der Parameterwahl geändert"):
        studie.vergleich()


def test_protokoll_gehoert_zur_festlegung(lauf):
    aendere(nachweis.FESTLEGUNG, festgelegt_am="2030-01-01 00:00:00 UTC")
    with pytest.raises(SystemExit, match="anderen Festlegung"):
        studie.bericht()


def test_wiederholung_behaelt_zeitpunkte(lauf, monkeypatch):
    vorher = lies(nachweis.FESTLEGUNG), lies(nachweis.PROTOKOLL)
    monkeypatch.setattr(nachweis, "jetzt", lambda: "2030-01-01 00:00:00 UTC")
    studie.vergleich()
    studie.test()
    assert (lies(nachweis.FESTLEGUNG), lies(nachweis.PROTOKOLL)) == vorher
    assert not plan.ARCHIV.exists()


def test_neue_festlegung_bewahrt_alten_testlauf(lauf, monkeypatch):
    vorher = {d.name: d.read_bytes() for d in plan.ERGEBNISSE.glob("*.*")}
    alt = lies(nachweis.PROTOKOLL)
    monkeypatch.setattr(nachweis, "jetzt", lambda: "2030-01-01 00:00:00 UTC")
    monkeypatch.setattr(plan, "STARTWERT", 43)
    studie.vergleich()
    assert not (plan.ERGEBNISSE / nachweis.PROTOKOLL).exists()      # neuer Lauf, noch kein Test
    studie.test()
    neu = lies(nachweis.PROTOKOLL)
    assert neu["festgelegt_am"] == neu["zuerst_ausgewertet_am"] == "2030-01-01 00:00:00 UTC"
    archiv, = plan.ARCHIV.iterdir()
    assert {d.name: d.read_bytes() for d in (archiv / "ergebnisse").glob("*.*")} == vorher
    assert neu["fruehere_testlaeufe"] == [{
        "ordner": archiv.name, "festgelegt_am": alt["festgelegt_am"],
        "zuerst_ausgewertet_am": alt["zuerst_ausgewertet_am"]}]
    studie.bericht()
    assert "Dieser Lauf ist eine Wiederholung" in plan.BERICHT.read_text(encoding="utf-8")


def test_neue_methode_bewahrt_alten_testlauf(lauf, monkeypatch):
    monkeypatch.setattr(nachweis, "stand", lambda bis_saison=None: "neue Methode")
    studie.parameterwahl()
    assert len(list(plan.ARCHIV.iterdir())) == 1
    assert not (plan.ERGEBNISSE / nachweis.FESTLEGUNG).exists()


def test_archiv_ist_unveraendert():
    """Die echten archivierten Testläufe im Projekt stimmen mit ihren Prüfsummen überein."""
    for summen in plan.ARCHIV.glob("*/SHA256SUMS"):
        for zeile in summen.read_text(encoding="utf-8").splitlines():
            wert, name = zeile.split("  ", 1)
            assert nachweis.sha256(summen.parent / name) == wert, name


# --- Export und Blocklänge ----------------------------------------------------------------

def test_export_ist_exakt(lauf):
    """Aus den CSV-Prognosen müssen dieselben Kennzahlen und Gruppen herauskommen."""
    for nummer in (2, 3):
        p = bericht.csv(f"{nummer}_prognosen.csv")
        k, kal = bericht.csv(f"{nummer}_kennzahlen.csv"), bericht.csv(f"{nummer}_kalibrierung.csv")
        k = k[k["gruppe"] == k["gruppe"].iloc[-1]].set_index("modell")
        y = p["ausgang"].map(plan.AUSGAENGE.index).to_numpy()
        for modell in ("Liga-Häufigkeiten", "Elo", "Elo + Form"):
            P = p[[f"{modell}: {a}" for a in ("heim", "remis", "gast")]].to_numpy()
            assert np.allclose(P.sum(axis=1), 1, rtol=0, atol=1e-14)
            assert bewertung.log_loss(P, y) == k.loc[modell, "log_loss"]
            assert bewertung.brier(P, y) == k.loc[modell, "brier"]
            if modell != "Liga-Häufigkeiten":
                alt = kal[kal["modell"] == modell].drop(columns="modell").reset_index(drop=True)
                pd.testing.assert_frame_equal(bewertung.kalibrierung(P, y), alt, check_exact=True, check_dtype=False)


def test_andere_hauptblocklaenge(lauf, monkeypatch):
    monkeypatch.setattr(plan, "BLOCKLAENGE", 4)
    for schritt in (studie.vergleich, studie.test, studie.bericht):
        schritt()
    assert set(bericht.csv("2_corona.csv")["blocklaenge"]) == {4}
    assert set(bericht.csv("2_k_varianten.csv")["blocklaenge"]) == {4}
    assert set(bericht.csv("2_differenzen.csv")["blocklaenge"]) == {2, 4, 5}
    assert lies(nachweis.FESTLEGUNG)["blocklaenge"] == 4


# --- Datenprüfung --------------------------------------------------------------------------

@pytest.mark.parametrize("tore", [(1, -1), (2.5, 1), (float("inf"), 0)])
def test_unmoegliche_tore(tore):
    s = lade_spiele(2001)
    s["kuerzel"] = s["ausgang"].map({0: "H", 1: "D", 2: "A"})
    pruefe(s)
    s = s.astype({"tore_heim": float, "tore_gast": float})
    s.loc[s.index[s["ausgang"] == 0][0], ["tore_heim", "tore_gast"]] = tore
    with pytest.raises(ValueError, match="ganze Zahlen"):
        pruefe(s)


# --- Sätze im Bericht ------------------------------------------------------------------------

def intervall(unten, oben):
    return SimpleNamespace(unten=unten, oben=oben)


def test_saetze_folgen_den_zahlen():
    offen, besser, schlechter = intervall(-1, 1), intervall(-2, -1), intervall(1, 2)
    assert "nicht nachweisbar" in bericht.satz_antwort(offen, offen)
    assert "verbessern" in bericht.satz_antwort(besser, besser)
    assert "verschlechtern" in bericht.satz_antwort(schlechter, schlechter)
    assert "nicht einig" in bericht.satz_antwort(offen, besser)
    assert "ist in beiden Phasen verlässlich besser" in bericht.satz_referenz(besser, besser)
    assert "ist nicht in beiden Phasen" in bericht.satz_referenz(besser, offen)

    def corona(p, echt):
        return bericht.satz_corona(SimpleNamespace(
            gruppe="2020/21", prognose_heim_elo=p, prognose_heim_elo_form=p, anteil_heim=echt))
    assert "überschätzt" in corona(0.5, 0.4) and "unterschätzt" in corona(0.4, 0.5)
    assert "schätzt." not in corona(0.4, 0.4)

    def k(*d):
        return bericht.satz_k(pd.DataFrame({"K": [10, 20, 30], "differenz": d, "unten": -1.0, "oben": 1.0}))
    assert "Je grösser K" in k(-0.3, -0.2, 0.1) and "nicht zu erkennen" in k(-0.3, 0.2, 0.1)


@pytest.mark.parametrize("fest, test, erwartet", [
    ("2026-01-01 10:00:00 UTC", "2026-01-01 10:00:05 UTC", "älter als der Test"),
    ("2026-01-01 10:00:00 UTC", "2026-01-01 10:00:00 UTC", "belegen die Reihenfolge nicht"),
    ("2026-01-01 10:00:09 UTC", "2026-01-01 10:00:00 UTC", "Achtung"),
    ("2026-01-01 10:00:00.100 UTC", "2026-01-01 10:00:00.900 UTC", "älter als der Test"),
    ("2026-01-01 10:00 UTC", "2026-01-01 10:00:07.000 UTC", "belegen die Reihenfolge nicht")])
def test_satz_zur_reihenfolge(fest, test, erwartet):
    assert erwartet in bericht.satz_reihenfolge({"festgelegt_am": fest, "zuerst_ausgewertet_am": test})
