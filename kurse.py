"""Holt die Schlusskurse für die Seite zu Novo Nordisk im Portfolio.

    python kurse.py

Schreibt portfolio/kurse.json, website_bauen.py setzt die Werte in beide Sprachfassungen ein.
Bei einem Fehler bleibt der letzte gute Stand stehen. Braucht nur Python, keine Pakete.
"""
import datetime as dt
import json
import sys
import urllib.request
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

DATEI = Path(__file__).resolve().parent / "portfolio" / "kurse.json"
ZEIT = ZoneInfo("Europe/Copenhagen")
START, EINSTIEG = dt.date(2026, 12, 15), 274.35      # Tag und Kurs der Empfehlung
SCHLUSS = dt.time(17, 45)                            # vorher ist der Kurs des Tages noch nicht endgültig
AKTIE, INDEX = "NOVO-B.CO", "^STOXX"                 # Index: STOXX Europe 600


def hole(symbol):
    ab = int(dt.datetime.combine(START, dt.time(), ZEIT).timestamp())
    bis = int(dt.datetime.now(ZEIT).timestamp()) + 86400
    fehler = None
    for rechner in ("query1", "query2"):
        adresse = f"https://{rechner}.finance.yahoo.com/v8/finance/chart/{quote(symbol)}?period1={ab}&period2={bis}&interval=1d"
        try:
            with urllib.request.urlopen(urllib.request.Request(adresse, headers={"User-Agent": "Mozilla/5.0"}), timeout=20) as antwort:
                return json.load(antwort)["chart"]["result"][0]
        except (OSError, ValueError, KeyError, TypeError) as grund:
            fehler = grund
    raise ValueError(f"{symbol} nicht erreichbar: {fehler}")


def schlusskurse(roh, jetzt):
    """Kurse abgeschlossener Handelstage als {Datum: Kurs}."""
    kurse = {}
    for zeit, kurs in zip(roh["timestamp"], roh["indicators"]["quote"][0]["close"]):
        tag = dt.datetime.fromtimestamp(zeit, ZEIT).date()
        if kurs and (tag < jetzt.date() or (tag == jetzt.date() and jetzt.time() >= SCHLUSS)):
            kurse[tag] = round(kurs, 2)
    return kurse


def stelle_zusammen(aktie, index, gespeichert=()):
    """Neue Kurse gehen vor. Fehlt ein Tag bei Yahoo (nachts oft der letzte), bleibt der gespeicherte stehen."""
    if START not in aktie or START not in index or abs(aktie[START] / EINSTIEG - 1) > 0.005:
        raise ValueError("Der Kurs am Tag der Empfehlung stimmt nicht, vielleicht wegen eines Aktiensplits")
    zeilen = {zeile[0]: list(zeile) for zeile in gespeichert}
    zeilen |= {f"{t}": [f"{t}", aktie[t], index[t]] for t in aktie.keys() & index.keys()}
    reihe = [zeilen[t] for t in sorted(zeilen)]
    return {"asof": f"{dt.date.fromisoformat(reihe[-1][0]):%d.%m.%Y}", "s": reihe}


def main():
    jetzt = dt.datetime.now(ZEIT)
    try:
        alt = json.loads(DATEI.read_text(encoding="utf-8")) if DATEI.exists() else {"s": []}
        daten = stelle_zusammen(*(schlusskurse(hole(s), jetzt) for s in (AKTIE, INDEX)), alt["s"])
    except (ValueError, KeyError, TypeError, IndexError) as fehler:
        print(f"::warning::Aktienkurse nicht erneuert: {fehler}")
        sys.exit(1)
    if daten != alt:
        DATEI.write_text(json.dumps(daten, separators=(",", ":")) + "\n", encoding="utf-8")
    print("Aktienkurse:", "erneuert" if daten != alt else "unverändert", daten["s"][-1])


if __name__ == "__main__":
    main()
