"""BTC / ETH : bougies Kraken, futures OKX, volatilité implicite Deribit (DVOL)."""
import math
import time

import pandas as pd

from podcast.http import get_json
from podcast.ranges import compute_ranges, recent_sessions

KRAKEN_PAIR = {"BTC": "XBTUSD", "ETH": "ETHUSD"}


def daily_candles(asset: str) -> pd.DataFrame | None:
    j = get_json("https://api.kraken.com/0/public/OHLC", {"pair": KRAKEN_PAIR[asset], "interval": 1440})
    if not j or j.get("error") or not j.get("result"):
        return None
    rows = next(v for k, v in j["result"].items() if k != "last")
    df = pd.DataFrame(rows, columns=["time", "open", "high", "low", "close", "vwap", "volume", "count"])
    df[["open", "high", "low", "close", "volume"]] = df[["open", "high", "low", "close", "volume"]].astype(float)
    df["date"] = pd.to_datetime(df["time"], unit="s").dt.date
    return df


def funding(asset: str) -> float | None:
    j = get_json("https://www.okx.com/api/v5/public/funding-rate", {"instId": f"{asset}-USDT-SWAP"})
    try:
        return float(j["data"][0]["fundingRate"])
    except (TypeError, KeyError, IndexError, ValueError):
        return None


def open_interest(asset: str) -> float | None:
    j = get_json("https://www.okx.com/api/v5/public/open-interest", {"instType": "SWAP", "instId": f"{asset}-USDT-SWAP"})
    try:
        return float(j["data"][0]["oiCcy"])
    except (TypeError, KeyError, IndexError, ValueError):
        return None


def change_24h(asset: str) -> float | None:
    """Variation sur 24 h glissantes (la bougie journalière Kraken, elle, démarre à minuit UTC)."""
    j = get_json("https://www.okx.com/api/v5/market/ticker", {"instId": f"{asset}-USDT"})
    try:
        t = j["data"][0]
        return round((float(t["last"]) / float(t["open24h"]) - 1) * 100, 2)
    except (TypeError, KeyError, IndexError, ValueError, ZeroDivisionError):
        return None


def dvol(asset: str) -> float | None:
    now = int(time.time() * 1000)
    j = get_json(
        "https://www.deribit.com/api/v2/public/get_volatility_index_data",
        {"currency": asset, "start_timestamp": now - 3 * 86_400_000, "end_timestamp": now, "resolution": "1D"},
    )
    try:
        return float(j["result"]["data"][-1][4])
    except (TypeError, KeyError, IndexError, ValueError):
        return None


def get_crypto(asset: str) -> dict | None:
    df = daily_candles(asset)
    if df is None or len(df) < 30:
        return None
    close = df["close"]
    last = float(close.iloc[-1])
    out = {
        "prix": last,
        "var_24h_pct": change_24h(asset),
        "var_7j_pct": round((last / close.iloc[-8] - 1) * 100, 2),
        "haut_30j": float(df["high"].tail(30).max()),
        "bas_30j": float(df["low"].tail(30).min()),
        "mm50": round(float(close.tail(50).mean()), 2),
        "mm200": round(float(close.tail(200).mean()), 2) if len(df) >= 200 else None,
        "seances_recentes": recent_sessions(df),
        "ranges": compute_ranges(df, days_per_week=7),
        "funding_8h_pct": None,
        "open_interest": None,
        "dvol": None,
    }
    f = funding(asset)
    out["funding_8h_pct"] = round(f * 100, 4) if f is not None else None
    out["open_interest"] = open_interest(asset)
    out["dvol"] = dvol(asset)
    if out["dvol"]:  # range implicite 1 écart-type : prix × DVOL / √365
        s = last * out["dvol"] / 100 / math.sqrt(365)
        out["range_implicite_jour"] = [round(last - s, 2), round(last + s, 2)]
    return out
