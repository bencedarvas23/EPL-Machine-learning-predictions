"""Kontrolltests. Aufruf: python -m pytest

Die Tests verwenden nur Saisons bis 2023/24, damit sie nichts über die beiden
Testsaisons verraten.
"""
import numpy as np
import pandas as pd
import pytest

from epl import bewertung, modelle, plan
from epl.bootstrap import Ziehungen
from epl.daten import ergaenze_zeitraeume, lade_spiele, stichtag
from epl.elo import elo_differenzen, erwartung, startratings
from epl.merkmale import FORM_MERKMALE, form_merkmale

H, K, R = 60, 20, 0.75


@pytest.fixture(scope="module")
def spiele():
    return lade_spiele(bis_saison=2023)


@pytest.fixture(scope="module")
def merkmale(spiele):
    return form_merkmale(spiele)


# --- Rechenbeispiele aus dem README -------------------------------------------------

def test_elo_beispiele():
    assert erwartung([0, 60, 160, 400]).round(2).tolist() == [0.50, 0.59, 0.72, 0.91]
    E = erwartung(1600 + 60 - 1500)
    assert [round(float(20 * (S - E)), 1) for S in (1, 0.5, 0)] == [5.7, -4.3, -14.3]
    assert [round(float(k * (0 - E)), 1) for k in (10, 20, 30)] == [-7.2, -14.3, -21.5]


def test_saisonwechsel():
    schluss = {"A": np.array([1700.0]), "B": np.array([1300.0]), "C": np.array([1500.0])}
    assert [startratings(schluss, {"A", "B", "Neu"}, np.array([r]))["A"][0]
            for r in (0, 0.75, 1)] == [1500, 1650, 1700]
    # Der Aufsteiger übernimmt das Rating des Absteigers, unabhängig von r.
    assert startratings(schluss, {"A", "C", "Neu"}, np.array([0.0]))["Neu"][0] == 1300


def test_log_loss_beispiel():
    z = np.exp([0.8, 0, -0.2])
    P = np.tile(z / z.sum(), (3, 1))
    assert P[0].round(2).tolist() == [0.55, 0.25, 0.20]
    assert bewertung.fehler_je_spiel(P, np.array([0, 1, 2])).round(2).tolist() == [0.60, 1.40, 1.60]


def test_stichtage():
    tage = pd.Series(pd.date_range("2024-01-02", periods=7))        # Dienstag bis Montag
    assert stichtag(tage).dt.day.tolist() == [2, 2, 2, 5, 5, 5, 5]


# --- Kein Blick in die Zukunft ------------------------------------------------------

@pytest.mark.parametrize("freitag, heim, zweites_spiel", [
    ("2014-12-26", "West Brom", "2014-12-28"),
    ("2016-12-30", "Hull", "2017-01-02"),
    ("2019-12-27", "Wolves", "2019-12-29"),
])
def test_freitagsspiel_aendert_erst_dienstag(spiele, freitag, heim, zweites_spiel):
    """Kontrolltest aus Abschnitt 2, mit der ganzen Kette bis zur Wahrscheinlichkeit.

    Die Beispiele sind bewusst Freitagsspiele, nach denen ein beteiligtes Team
    schon vor dem nächsten Stichtag wieder antritt.
    """
    freitag = pd.Timestamp(freitag)
    dienstag = freitag + pd.Timedelta(days=4)
    saison = freitag.year if freitag.month > 7 else freitag.year - 1
    original = spiele[spiele["saison"] <= saison]

    def tipps(s):
        X = np.column_stack([elo_differenzen(s, H, K, R), form_merkmale(s)[FORM_MERKMALE]])
        return [modelle.prognosen_je_saison(s, eingabe, [saison]) for eingabe in (X[:, 0], X)]

    m = (original["datum"] == freitag) & (original["heim"] == heim)
    assert m.sum() == 1
    beteiligt = {heim, original.loc[m, "gast"].item()}
    geaendert = original.copy()
    neu = (0, 5) if original.loc[m, "ausgang"].item() == 0 else (5, 0)
    geaendert.loc[m, ["tore_heim", "tore_gast"]] = neu
    geaendert = ergaenze_zeitraeume(geaendert)

    ziel = original[original["saison"] == saison]
    zweites = (ziel["datum"] == zweites_spiel) & (ziel["heim"].isin(beteiligt) | ziel["gast"].isin(beteiligt))
    assert zweites.any()
    vorher = (ziel["datum"] < dienstag).to_numpy()
    for alt, anders in zip(tipps(original), tipps(geaendert)):
        assert np.array_equal(alt[vorher], anders[vorher])
        assert not np.allclose(alt[~vorher], anders[~vorher])


def test_abgleich_mit_langsamer_rechnung(spiele, merkmale):
    """Merkmale direkt aus der Definition nachrechnen, mit eigenem, einfachem Code."""
    elo = elo_differenzen(spiele, H, K, R)[:, 0]
    # Elo Spiel für Spiel, Ratings nach jedem Tag gespeichert
    verlauf, rating = [], {}
    for jahr, s in spiele.groupby("saison"):
        teams = set(s["heim"])
        if not rating:
            rating = dict.fromkeys(teams, 1500.0)
        else:
            mittel = sum(rating.values()) / 20
            ab = sum(v for t, v in rating.items() if t not in teams) / 3
            rating = {t: mittel + R * (rating[t] - mittel) if t in rating else ab for t in teams}
        verlauf.append((pd.Timestamp(jahr, 8, 1), dict(rating)))
        for x in s.itertuples():
            e = 1 / (1 + 10 ** (-(rating[x.heim] + H - rating[x.gast]) / 400))
            delta = K * ({0: 1, 1: 0.5, 2: 0}[x.ausgang] - e)
            rating[x.heim] += delta
            rating[x.gast] -= delta
            verlauf.append((x.datum, dict(rating)))

    lang = pd.concat([
        pd.DataFrame({"saison": spiele["saison"], "datum": spiele["datum"], "team": spiele[a], "ort": a,
                      "diff": (spiele["tore_heim"] - spiele["tore_gast"]) * v})
        for a, v in (("heim", 1), ("gast", -1))])
    lang["punkte"] = np.select([lang["diff"] > 0, lang["diff"] == 0], [3, 1], 0)
    teams_je_saison = spiele.groupby("saison")["heim"].agg(set)

    def letzte(team, x, n, spalte, ort=None):
        # Beginn der ununterbrochenen Ligazugehörigkeit suchen
        beginn = x.saison
        while beginn - 1 >= 2000 and team in teams_je_saison[beginn - 1]:
            beginn -= 1
        t = lang[(lang["team"] == team) & (lang["datum"] < x.stichtag) & (lang["saison"] >= beginn)]
        v = lang[lang["saison"] == x.saison - 1]
        if ort:
            t, v = t[t["ort"] == ort], v[v["ort"] == ort]
        werte = t.sort_values("datum")[spalte].tail(n)
        return (werte.sum() + (n - len(werte)) * v[spalte].mean()) / n

    stichprobe = spiele[spiele["saison"] >= 2001].sample(150, random_state=3)
    # dazu gezielt frühe Spiele von Aufsteigern
    frueh = spiele[(spiele["saison"] == 2016)].head(40)
    for x in pd.concat([stichprobe, frueh]).itertuples():
        stand = [r for tag, r in verlauf if tag < x.stichtag and x.heim in r and x.gast in r][-1]
        assert elo[x.Index] == pytest.approx(stand[x.heim] - stand[x.gast], abs=1e-8)
        m = merkmale.loc[x.Index]
        assert m["form"] == pytest.approx(5 * (letzte(x.heim, x, 5, "punkte") - letzte(x.gast, x, 5, "punkte")))
        assert m["tordifferenz"] == pytest.approx(letzte(x.heim, x, 10, "diff") - letzte(x.gast, x, 10, "diff"))
        assert m["ortsform"] == pytest.approx(
            letzte(x.heim, x, 5, "punkte", "heim") - letzte(x.gast, x, 5, "punkte", "gast"))


def test_viele_kombinationen_gleich_einzeln(spiele):
    s = spiele[spiele["saison"] <= 2004]
    zusammen = elo_differenzen(s, [0, 60, 120], [5, 20, 50], [0, 0.75, 1])
    for j, (h, k, r) in enumerate([(0, 5, 0), (60, 20, 0.75), (120, 50, 1)]):
        assert np.allclose(zusammen[:, j], elo_differenzen(s, h, k, r)[:, 0], rtol=0, atol=1e-9)


# --- Kennzahlen und Bootstrap -------------------------------------------------------

def test_gleichstand_wird_geteilt():
    P, y = np.full((2, 3), 1 / 3), np.array([0, 2])
    assert bewertung.trefferquote(P, y) == pytest.approx(1 / 3)
    assert bewertung.konfusionsmatrix(P, y).to_numpy().sum() == pytest.approx(2)


def test_bootstrap(spiele):
    s = spiele[spiele["saison"].isin([2019, 2020])].reset_index(drop=True)
    z = Ziehungen(s, wiederholungen=2000)
    assert list(z.gezogen) == ["2019/20", "2019/20 nach der Pause", "2020/21"]
    for name, anzahl in z.gezogen.items():               # ursprüngliche Wochenzahl
        assert (anzahl.sum(axis=1) == s[s["abschnitt"] == name]["woche"].nunique()).all()
    # Eine konstante Differenz hat keine Unsicherheit.
    assert z.intervall(np.full(len(s), 0.25)) == pytest.approx((0.25, 0.25))
    # Bei unabhängigen Zufallszahlen muss die bekannte Formel ungefähr herauskommen.
    x = np.random.default_rng(0).normal(size=len(s))
    unten, oben = z.intervall(x)
    assert (oben - unten) == pytest.approx(2 * 1.96 * x.std() / np.sqrt(len(s)), rel=0.2)
    with pytest.raises(ValueError):
        z.intervall(x, (s["datum"] < "2020-12-01").to_numpy())
