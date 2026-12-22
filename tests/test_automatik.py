"""Tests für Auswertung, Veröffentlichung und Website. GitHub ist hier nachgebaut."""
import json
import shutil
import subprocess

import numpy as np
import pandas as pd
import pytest

import automatik
from epl import plan
from epl.daten import lade_spiele
from live import auswertung, modell as m, quelle, rating, regeln, tipps, veroeffentlichen, website
from test_live import KEINE, P, london, roh, roh_vorlage  # noqa: F401  (erfundener Spielplan)

NODE = shutil.which("node")


class GitHub:
    """Merkt sich Releases wie GitHub. `uhr` ist der Zeitpunkt einer Veröffentlichung."""

    def __init__(self):
        self.releases, self.dateien, self.uhr = {}, {}, None

    def __call__(self, *a, roh=False):
        pfad = next(x for x in a if x.startswith(("repos/", "https://uploads")))
        art = a[a.index("-X") + 1] if "-X" in a else "GET"
        felder = dict(x.split("=", 1) for v, x in zip(a, a[1:]) if v in ("-f", "-F"))
        if "/releases/assets/" in pfad:
            return self.dateien[int(pfad.rsplit("/", 1)[1])]
        if "/assets?name=" in pfad:
            nr, name = int(pfad.split("/releases/")[1].split("/")[0]), pfad.split("name=")[1]
            assert self.releases[nr]["draft"], "Veröffentlichte Releases sind unveränderlich"
            self.dateien[len(self.dateien) + 1] = open(a[a.index("--input") + 1], "rb").read()
            self.releases[nr]["assets"].append({"id": len(self.dateien), "name": name})
            return None
        if "?per_page" in pfad:
            return list(self.releases.values()) if pfad.endswith("page=1") else []
        if art == "POST":
            nr = len(self.releases) + 1
            self.releases[nr] = {"id": nr, "tag_name": felder["tag_name"], "draft": True, "assets": [],
                                 "html_url": f"https://example.org/{nr}", "published_at": None, "immutable": False}
            return self.releases[nr]
        nr = int(pfad.rsplit("/", 1)[1])
        if art == "DELETE":
            assert self.releases.pop(nr)["draft"]
            return None
        if art == "PATCH":
            self.releases[nr] |= {"draft": False, "immutable": True, "published_at": f"{self.uhr.tz_convert('UTC'):%Y-%m-%dT%H:%M:%SZ}"}
        return self.releases[nr]


@pytest.fixture
def betrieb(roh, tmp_path, monkeypatch):  # noqa: F811
    """Das ganze Programm in einem leeren Ordner. `lauf(zeit)` entspricht einem Start durch GitHub."""
    for name in ("TIPPS", "WURZEL"):
        monkeypatch.setattr(regeln, name, tmp_path / ("tipps" if name == "TIPPS" else ""))
    (tmp_path / "live").mkdir()
    (tmp_path / "tippliste.py").touch()
    monkeypatch.setattr(automatik, "STAND", tmp_path / "stand" / "spieldaten.csv")
    monkeypatch.setenv("GITHUB_REPOSITORY", "ich/projekt")
    monkeypatch.setenv("LIVE_COMMIT", "abc")
    github = GitHub()
    monkeypatch.setattr(veroeffentlichen, "_gh", github)
    monkeypatch.setattr(quelle, "hole", lambda: quelle.bereite_auf(roh, KEINE))

    class Betrieb:
        ordner, daten = tmp_path, roh

        def lauf(self, zeit, *argumente):
            zeit = london(zeit)
            github.uhr = zeit
            with pytest.MonkeyPatch.context() as mp:
                class Uhr(pd.Timestamp):
                    @classmethod
                    def now(cls, tz=None):
                        return zeit.tz_convert(tz)
                for modul in (automatik, veroeffentlichen):
                    mp.setattr(modul, "pd", type("pd", (), {**vars(pd), "Timestamp": Uhr}))
                automatik.main(list(argumente))
            return json.loads((tmp_path / "website" / "daten.json").read_text(encoding="utf-8"))

    b = Betrieb()
    b.github = github
    return b


def beende(r, zeilen, tore=(1, 0)):
    r.loc[zeilen, "home_score"], r.loc[zeilen, "away_score"], r.loc[zeilen, "finished"] = *map(float, tore), True


def namen(betrieb):
    assert all(r["immutable"] and not r["draft"] for r in betrieb.github.releases.values())
    return [r["tag_name"] for r in betrieb.github.releases.values()]


def test_erste_runde_nur_unter_aufsicht(betrieb):
    d = betrieb.lauf("2026-08-28 09:17")
    assert not betrieb.github.releases and d["runde"]["art"] == "vorschau" and d["bilanz"] is None
    d = betrieb.lauf("2026-08-28 10:17", "--erste-runde")
    assert namen(betrieb) == ["regeln-elo-2026-27-v1", "tipps-001-2026-08-28"]       # Regeln vor dem ersten Tipp
    assert d["runde"]["art"] == "live" and d["runde"]["release"]["zeit"] == "2026-08-28T09:17:00Z"
    # Weitere Läufe ändern nichts, die zweite Runde kommt von selbst.
    stand = (betrieb.ordner / "website" / "daten.json").read_bytes()
    betrieb.lauf("2026-08-28 11:17")
    assert (betrieb.ordner / "website" / "daten.json").read_bytes() == stand and len(namen(betrieb)) == 2
    beende(betrieb.daten, range(10, 20))
    betrieb.lauf("2026-09-04 09:17")
    assert namen(betrieb) == ["regeln-elo-2026-27-v1", "tipps-001-2026-08-28", "tipps-002-2026-09-04"]


def test_warnung_statt_tipps_wenn_ergebnisse_fehlen(betrieb):
    betrieb.daten.loc[0, ["home_score", "away_score", "finished"]] = [np.nan, np.nan, False]
    d = betrieb.lauf("2026-08-28 10:17", "--erste-runde")
    assert "Es fehlen noch Ergebnisse" in d["warnung"] and not betrieb.github.releases
    d = betrieb.lauf("2026-08-29 12:17", "--erste-runde")              # knapp zwei Stunden vor der Frist
    assert d["warnung"] is None and d["runde"]["vermerk"] == "unvollständig"


def test_quelle_faellt_aus(betrieb, monkeypatch):
    betrieb.lauf("2026-08-26 10:17")

    def kaputt():
        raise quelle.DatenFehler("Die Datenquelle ist nicht erreichbar")
    monkeypatch.setattr(quelle, "hole", kaputt)
    d = betrieb.lauf("2026-08-28 10:17", "--erste-runde")
    assert "nicht erneuert" in d["warnung"] and not betrieb.github.releases and len(d["rangliste"]["teams"]) == 20


def test_abbruch_nach_der_veroeffentlichung(betrieb):
    betrieb.lauf("2026-08-28 10:17", "--erste-runde")
    original = (regeln.TIPPS / "2026-08-28" / "tipps.csv").read_bytes()
    shutil.rmtree(regeln.TIPPS)                                          # nicht mehr hochgeladen
    betrieb.lauf("2026-08-28 11:17")
    assert (regeln.TIPPS / "2026-08-28" / "tipps.csv").read_bytes() == original and len(namen(betrieb)) == 2


def test_frist_laeuft_beim_veroeffentlichen_ab(betrieb):
    ordner, _ = tipps.speichere(quelle.hole(), london("2026-08-28"), m.lade(), rating.saisonstart(
        lade_spiele(), regeln.VEREINE.values(), 95, 15, 1.0), london("2026-08-28 10:00"), [])
    with pytest.raises(SystemExit, match="Frist"):
        veroeffentlichen.veroeffentliche("ich/projekt", "abc", ordner, pd.Timestamp("2020-01-01", tz="UTC"))
    assert not betrieb.github.releases


# --- Auswertung ----------------------------------------------------------------------------

def test_bilanz(betrieb):
    betrieb.lauf("2026-08-28 10:17", "--erste-runde")
    beende(betrieb.daten, range(10, 16))
    betrieb.daten.loc[16, "kickoff_time"] = "2026-09-02T19:00:00"       # auf Mittwoch verschoben
    d = betrieb.lauf("2026-08-30 09:17")["bilanz"]
    assert d["gesamt"]["spiele"] == 6 and d["gesamt"]["intervall"] is None and d["vorlaeufig"]
    zustand = pd.Series([t["status"] for t in d["tipps"]]).value_counts().to_dict()
    assert zustand == {"gewertet": 6, "offen": 3, "verschoben": 1} and d["ohne_tipp"] == []
    # Log Loss von Hand: alle sechs Spiele endeten mit einem Heimsieg.
    p = [t["p"][0] for t in d["tipps"] if t["status"] == "gewertet"]
    werte = {z["name"]: z for z in d["gesamt"]["tabelle"]}
    assert werte["Elo-Modell"]["log_loss"] == pytest.approx(-np.log(p).mean(), abs=1e-5)
    assert werte["Liga-Häufigkeiten"]["treffer"] == 1 and werte["Gleichverteilung"]["treffer"] == pytest.approx(1 / 3)
    # Das verschobene Spiel erhält am Dienstag einen eigenen Tipp und wird nur dort gewertet.
    beende(betrieb.daten, range(16, 20), (0, 2))
    betrieb.daten.loc[16, ["home_score", "away_score", "finished"]] = [np.nan, np.nan, False]
    betrieb.lauf("2026-09-01 09:17")
    beende(betrieb.daten, [16], (0, 2))
    d = betrieb.lauf("2026-09-03 09:17")["bilanz"]
    assert d["gesamt"]["spiele"] == 10
    assert sorted(t["status"] for t in d["tipps"]) == ["gewertet"] * 10 + ["verschoben"]


def test_zu_spaete_tipps_zaehlen_nicht(betrieb):
    betrieb.lauf("2026-08-28 10:17", "--erste-runde")
    datei = regeln.TIPPS / "veroeffentlichungen.csv"
    v = pd.read_csv(datei)
    v["veroeffentlicht_am"] = "2026-08-29T13:00:01Z"                     # eine Sekunde nach der Frist
    v.to_csv(datei, index=False)
    beende(betrieb.daten, range(10, 20))
    b = auswertung.bilanz(quelle.hole(), m.lade(), london("2026-08-31 09:00"))
    assert b["gesamt"] is None and set(b["tipps"]["status"]) == {"zu spät"} and len(b["ohne_tipp"]) == 10


def test_kennzahlen_wie_in_der_studie():
    """Mit den gespeicherten Prognosen für 2025/26 kommen die Zahlen aus der Studie heraus."""
    studie = pd.read_csv(plan.WURZEL / "ergebnisse" / "3_prognosen.csv", float_precision="round_trip")
    s = studie[studie["saison"] == 2025]
    g = pd.DataFrame(s[["Elo: heim", "Elo: remis", "Elo: gast"]].to_numpy(), columns=P)
    g["ausgang"] = s["ausgang"].map(plan.AUSGAENGE.index).to_numpy()
    g["anpfiff"] = pd.to_datetime(s["datum"]).dt.tz_localize(regeln.LONDON).to_numpy()
    g["anpfiff"] = pd.to_datetime(g["anpfiff"], utc=True).dt.tz_convert(regeln.LONDON)
    liga = s[[f"Liga-Häufigkeiten: {a}" for a in ("heim", "remis", "gast")]].iloc[0].to_list()
    k = auswertung.kennzahlen(g, liga)
    assert k["spiele"] == 380 and round(k["differenz"], 4) == -0.0427
    assert k["intervall"][0] < k["differenz"] < k["intervall"][1] < 0


# --- Website -------------------------------------------------------------------------------

@pytest.mark.skipif(NODE is None, reason="Node.js fehlt")
def test_simulator_rechnet_wie_das_programm():
    modell, x = m.lade(), [-400.0, -123.4, 0.0, 33.3, 250.0]
    programm = f"""import {{ wahrscheinlichkeiten, aenderungen }} from {json.dumps((plan.WURZEL / 'website' / 'rechnen.js').as_uri())};
        const m = {json.dumps(modell)};
        console.log(JSON.stringify({x}.map((d) => [wahrscheinlichkeiten(m, d).p, aenderungen(m, d)])));"""
    lauf = subprocess.run([NODE, "--input-type=module", "-e", programm], capture_output=True, check=True, text=True)
    js = json.loads(lauf.stdout)
    assert np.allclose([p for p, _ in js], m.wahrscheinlichkeiten(modell, x), atol=1e-12)
    spiel = pd.DataFrame([{"heim": "A", "gast": "B", "tore_heim": 0, "tore_gast": 0}])
    neu = rating.nachfuehren({"A": 1533.3, "B": 1500.0}, spiel, modell["H"], modell["K"])
    assert js[3][1][1] == pytest.approx(neu["A"] - 1533.3, abs=1e-9)


def test_saisonende(betrieb):
    beende(betrieb.daten, range(380))
    assert website.naechste_runde(quelle.hole(), london("2027-06-01 10:00"), m.lade(), {}) is None
