import json
from datetime import date

from podcast import collect as c


def summary(day, high, low):
    return {"dernier": 100, "ranges": {"day": [95, 105], "week": [90, 110], "atr14": 5}, "seances_recentes": {day: [high, low]}}


def patch_sources(monkeypatch, btc_fails=False):
    def btc(asset):
        if btc_fails and asset == "BTC":
            raise RuntimeError("kraken en panne")
        return summary("2026-12-20", 106, 99)
    monkeypatch.setattr(c.crypto, "get_crypto", btc)
    monkeypatch.setattr(c.markets, "get_markets", lambda today: {"CAC 40": summary("2026-12-20", 101, 99), "VIX": None})
    monkeypatch.setattr(c.commodities, "get_commodities", lambda today: {"refuges": {"or": summary("2026-12-20", 104, 94)}})
    monkeypatch.setattr(c, "_sectors", lambda: {"classement": [{"nom": "Japon"}], "tickers_invalides": []})
    monkeypatch.setattr(c.stocks, "get_stocks", lambda today: {"CAC 40": {}})
    monkeypatch.setattr(c.polymarket, "get_polymarket", lambda: [])
    monkeypatch.setattr(c.news, "get_news", lambda: [{"titre": "x"}])


def test_collect_two_days(tmp_path, monkeypatch):
    patch_sources(monkeypatch)
    first = c.collect(date(2026, 12, 20), tmp_path)
    assert first["bilan_ranges"] == []
    assert "polymarket : aucune donnée" in first["erreurs"]
    second = c.collect(date(2026, 12, 21), tmp_path)
    verdicts = {r["actif"]: r["verdict"] for r in second["bilan_ranges"]}
    assert verdicts == {"BTC": "cassé à la hausse", "ETH": "cassé à la hausse", "CAC 40": "dans le range", "or": "cassé à la baisse"}
    saved = json.loads((tmp_path / "today.json").read_text())
    assert saved["date"] == "2026-12-21"
    assert set(json.loads((tmp_path / "ranges_history.json").read_text())) == {"2026-12-20", "2026-12-21"}
    assert {r["actif"] for r in second["ranges_a_annoncer"]} == {"BTC", "ETH", "CAC 40", "or"}  # ETH et or : range cassé la veille
    assert json.loads((tmp_path / "ranges_semaine.json").read_text())["lundi"] == "2026-12-21"


def test_collect_source_crash_is_reported(tmp_path, monkeypatch):
    patch_sources(monkeypatch, btc_fails=True)
    d = c.collect(date(2026, 12, 20), tmp_path)
    assert d["BTC"] is None and d["ETH"] is not None
    assert any("kraken en panne" in e for e in d["erreurs"])
