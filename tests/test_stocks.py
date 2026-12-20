from datetime import date

import pandas as pd

from podcast import markets, stocks


def df_series(closes):
    dates = pd.bdate_range("2026-11-01", periods=len(closes))
    return pd.DataFrame({"close": closes, "high": [c + 1 for c in closes], "low": [c - 1 for c in closes], "date": [d.date() for d in dates]})


def test_get_stocks_movers_and_earnings(monkeypatch):
    moves = {"MC.PA": 110.0, "TTE.PA": 90.0, "NVDA": 105.0}
    monkeypatch.setattr(markets, "history", lambda t, period="1y": None if t == "KER.PA" else df_series([100.0] * 20 + [moves.get(t, 100.0)]))
    monkeypatch.setattr(stocks, "next_earnings", lambda t: date(2026, 12, 23) if t == "NVDA" else date(2027, 2, 1))
    out = stocks.get_stocks(date(2026, 12, 21))
    cac = out["CAC 40"]
    assert cac["top_hausses"][0]["nom"] == "LVMH" and cac["top_hausses"][0]["var_jour_pct"] == 10.0
    assert cac["top_baisses"][0]["nom"] == "TotalEnergies"
    assert "KER.PA" in cac["tickers_invalides"]
    assert any(r["nom"] == "LVMH" for r in cac["poids_lourds"])
    assert out["S&P 500"]["resultats_a_venir"] == [{"nom": "Nvidia", "date": "2026-12-23"}]
    assert cac["resultats_a_venir"] == []
