"""Tests für die Aktienkurse im Portfolio."""
import datetime as dt

import pytest

import kurse


def zeit(tag, stunde=9, minute=0):
    return dt.datetime(2026, 12, tag, stunde, minute, tzinfo=kurse.ZEIT)


def roh(*werte):
    return {"timestamp": [int(zeit(t).timestamp()) for t, _ in werte], "indicators": {"quote": [{"close": [k for _, k in werte]}]}}


def test_nur_abgeschlossene_tage():
    r = roh((15, 274.35), (16, None), (17, 280.004))
    assert list(kurse.schlusskurse(r, zeit(17, 17, 0))) == [dt.date(2026, 12, 15)]
    assert kurse.schlusskurse(r, zeit(17, 17, 45))[dt.date(2026, 12, 17)] == 280.0


def test_zusammenstellung_und_pruefung():
    a, b = dt.date(2026, 12, 15), dt.date(2026, 12, 17)
    assert kurse.stelle_zusammen({a: 274.35, b: 280.0}, {a: 634.71, b: 640.0}) == {
        "asof": "17.12.2026", "s": [["2026-12-15", 274.35, 634.71], ["2026-12-17", 280.0, 640.0]]}
    with pytest.raises(ValueError, match="Aktiensplit"):
        kurse.stelle_zusammen({a: 137.18}, {a: 634.71})
