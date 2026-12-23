"""Tests für den Bau der ganzen Website (Portfolio und EPL Forecast)."""
import pytest

import website_bauen


@pytest.fixture
def dist(tmp_path, monkeypatch):
    wurzel = website_bauen.WURZEL
    for name in ("portfolio", "website"):
        (tmp_path / name).symlink_to(wurzel / name)
    (tmp_path / "cloudflare").mkdir()
    for name in ("_headers", "404.html"):
        (tmp_path / "cloudflare" / name).symlink_to(wurzel / "cloudflare" / name)
    monkeypatch.setattr(website_bauen, "WURZEL", tmp_path)
    website_bauen.baue(tmp_path / "dist")
    return tmp_path / "dist"


def test_die_website_ist_vollstaendig(dist):
    assert website_bauen.pruefe(dist) == []


def test_fehler_werden_gefunden(dist):
    (dist / "img" / "chart-000.png").unlink()
    (dist / "epl" / "geheim.csv").write_text("x")
    (dist / "epl" / "daten.json").write_text("{")
    (dist / "en.html").write_text('<a href="https://bence-darvas.netlify.app/">Alt</a> <a href="epl/fehlt.html">Neu</a>')
    fehler = "\n".join(website_bauen.pruefe(dist))
    for teil in ("epl/geheim.csv", "kein gültiges JSON", "netlify", "epl/fehlt.html"):
        assert teil in fehler
