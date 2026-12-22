from datetime import date

import pandas as pd
import pytest

from podcast import commodities, markets, sectors


def df_series(closes, start="2026-11-01", volume=None):
    dates = pd.bdate_range(start, periods=len(closes))
    d = pd.DataFrame({"close": closes, "high": [c + 1 for c in closes], "low": [c - 1 for c in closes], "date": [x.date() for x in dates]})
    if volume is not None:
        d["volume"] = volume
    return d


def test_summarize_weekend_not_today():
    df = df_series([100 + i for i in range(30)])
    last = df["date"].iloc[-1]
    s = markets.summarize(df, today=date(2026, 12, 19), with_ranges=True)  # samedi
    assert s["seance_du_jour"] is (last == date(2026, 12, 19))
    assert s["var_jour_pct"] == pytest.approx((129 / 128 - 1) * 100, abs=0.01)
    assert "ranges" in s


def test_get_markets_missing_ticker(monkeypatch):
    monkeypatch.setattr(markets, "history", lambda t, period="1y": None if t == "^VIX" else df_series([100.0] * 30))
    out = markets.get_markets(date(2026, 12, 21))
    assert out["VIX"] is None
    assert out["CAC 40"]["dernier"] == 100.0


def test_wheat_eur_per_tonne():
    # 550 cents/boisseau, 27,2155 kg, EUR/USD 1,10 -> 5,50 / 27,2155 × 1000 / 1,10
    assert commodities.cents_per_bushel_to_eur_per_tonne(550, 27.2155, 1.10) == pytest.approx(183.71, abs=0.01)


def test_get_commodities_eur_and_missing(monkeypatch):
    def hist(t, period="1y"):
        if t == "TIO=F":
            return None
        if t == "EURUSD=X":
            return df_series([1.25] * 5)
        return df_series([100.0] * 30)
    monkeypatch.setattr(markets, "history", hist)
    out = commodities.get_commodities(date(2026, 12, 21))
    assert out["industrie"]["minerai de fer"] is None
    assert out["refuges"]["or"]["dernier_eur"] == 80.0
    assert "eur_par_tonne" in out["alimentaire"]["blé"]
    assert "dernier_eur" not in out["fret_devises"]["taux US 10 ans"]


def test_rank_sectors_and_rotation():
    bench = pd.Series([100.0] * 70)
    data = {
        "SMH": df_series([100.0] * 60 + [110.0] * 10, volume=[1] * 65 + [3] * 5),
        "XLU": df_series([100.0] * 60 + [95.0] * 10),
        "INCONNU": df_series([100.0] * 70),
        "XLK": None,
    }
    ranked = sectors.rank_sectors(data, {"US": bench})
    assert [r["ticker"] for r in ranked] == ["SMH", "XLU"]
    assert ranked[0]["score"] > 0 > ranked[1]["score"]
    assert ranked[0]["volume_relatif"] > 1
    yesterday = [{"nom": "Japon"}, {"nom": "semi-conducteurs"}]
    assert sectors.rotation(ranked, yesterday, top=2) == ["services publics US entre dans le top 2", "Japon sort du top 2"]
    assert sectors.rotation(ranked, None) == []


def test_rank_sectors_ignores_nan_rows():
    closes = [100.0] * 60 + [float("nan")] + [110.0] * 10
    bench = pd.Series([100.0] * 69 + [float("nan")] * 2)
    ranked = sectors.rank_sectors({"EXV1.DE": df_series(closes)}, {"EU": bench})
    assert ranked[0]["score"] == ranked[0]["score"]  # pas NaN
    assert ranked[0]["score"] > 0


def test_summarize_sparse_data_no_zero_high():
    df = df_series([5658.0])
    df["high"] = 0.0
    df["low"] = 0.0
    s = markets.summarize(markets.clean(df), date(2026, 12, 21))
    assert s["dernier"] == 5658.0
    assert s["haut_52s"] is None and s["bas_52s"] is None
    assert s["var_jour_pct"] is None


def test_ttf_already_in_eur(monkeypatch):
    def hist(t, period="1y"):
        return df_series([1.25] * 5) if t == "EURUSD=X" else df_series([40.0] * 30)
    monkeypatch.setattr(markets, "history", hist)
    out = commodities.get_commodities(date(2026, 12, 21))
    assert out["énergie"]["gaz européen TTF"]["dernier_eur"] == 40.0
    assert out["énergie"]["Brent"]["dernier_eur"] == 32.0


def roll_frame():
    # 30 bougies à 90 (ancienne échéance), puis la bougie en cours à 91 sur la nouvelle échéance, qui cotait 88 la veille
    return df_series([90.0] * 30 + [91.0])


def test_align_contract_on_roll():
    df = roll_frame()
    meta = {"regularMarketPrice": 91.0, "regularMarketChangePercent": (91 / 88 - 1) * 100}
    s = markets.summarize(markets.align_contract(df, meta), df["date"].iloc[-1], with_ranges=True)
    assert s["var_jour_pct"] == pytest.approx(3.41, abs=0.01)  # et non 1,11 % entre deux échéances
    veille = s["seances_recentes"][str(df["date"].iloc[-2])]
    assert veille == pytest.approx([88.98, 87.02], abs=0.01)  # haut/bas ramenés à l'échéance suivie
    assert s["haut_52s"] == 92.0


@pytest.mark.parametrize("meta", [
    {"regularMarketPrice": 161.9, "regularMarketChangePercent": 21.0},  # cotation Yahoo sans rapport avec la bougie
    {"regularMarketPrice": 91.0},
    {},
])
def test_align_contract_ignores_unusable_quote(meta):
    df = roll_frame()
    pd.testing.assert_frame_equal(markets.align_contract(df, meta), df)
