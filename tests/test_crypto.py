import pytest

from podcast import crypto


def kraken_payload(n=210):
    rows = [[1_700_000_000 + i * 86400, "100", str(100 + i % 3 + 1), str(100 - 1), str(100 + i), "100", "5", 10] for i in range(n)]
    return {"error": [], "result": {"XXBTZUSD": rows, "last": 0}}


def fake_get(responses):
    def _get(url, params=None, timeout=15):
        for key, val in responses.items():
            if key in url:
                return val
        return None
    return _get


def test_get_crypto_full(monkeypatch):
    monkeypatch.setattr(crypto, "get_json", fake_get({
        "kraken": kraken_payload(),
        "funding-rate": {"data": [{"fundingRate": "0.0001"}]},
        "open-interest": {"data": [{"oiCcy": "250000"}]},
        "ticker": {"data": [{"last": "102", "open24h": "100"}]},
        "deribit": {"result": {"data": [[0, 50, 50, 50, 50.0]]}},
    }))
    d = crypto.get_crypto("BTC")
    assert d["prix"] == 309.0
    assert d["var_24h_pct"] == 2.0  # 24 h glissantes, pas depuis minuit UTC
    assert d["var_7j_pct"] == pytest.approx((309 / 302 - 1) * 100, abs=0.01)
    assert d["funding_8h_pct"] == 0.01
    assert d["open_interest"] == 250000
    assert d["mm200"] is not None
    assert d["range_implicite_jour"][0] < 309 < d["range_implicite_jour"][1]


def test_futures_down_still_returns_price(monkeypatch):
    monkeypatch.setattr(crypto, "get_json", fake_get({"kraken": kraken_payload()}))
    d = crypto.get_crypto("BTC")
    assert d["prix"] == 309.0
    assert d["funding_8h_pct"] is None and d["dvol"] is None and d["var_24h_pct"] is None


def test_candles_down_returns_none(monkeypatch):
    monkeypatch.setattr(crypto, "get_json", fake_get({}))
    assert crypto.get_crypto("ETH") is None
