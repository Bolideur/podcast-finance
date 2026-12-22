"""Cours via Yahoo Finance (yfinance) : indices, et helpers partagés avec matières premières et secteurs."""
import logging
from datetime import date

import pandas as pd
import yfinance as yf

from podcast.ranges import compute_ranges, recent_sessions

log = logging.getLogger(__name__)

INDICES = {
    "^GSPC": "S&P 500", "^NDX": "Nasdaq 100", "^VIX": "VIX", "ES=F": "future S&P 500", "NQ=F": "future Nasdaq 100",
    "^FCHI": "CAC 40", "^GDAXI": "DAX", "^STOXX50E": "Euro Stoxx 50",
}
RANGED = {"^GSPC", "^NDX", "^FCHI", "^GDAXI"}


def history(ticker: str, period: str = "1y") -> pd.DataFrame | None:
    try:
        t = yf.Ticker(ticker)
        df = t.history(period=period, auto_adjust=False)
        meta = t.history_metadata if ticker.endswith("=F") else {}
    except Exception as e:
        log.warning("yfinance %s : %s", ticker, e)
        return None
    if df is None or df.empty:
        log.warning("yfinance %s : aucune donnée", ticker)
        return None
    df = df.rename(columns=str.lower)
    df["date"] = [d.date() for d in df.index]
    df = align_contract(clean(df.reset_index(drop=True)), meta)
    return df if not df.empty else None


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Yahoo renvoie parfois des lignes sans clôture (jours fériés Xetra) ou des haut/bas à 0 (cacao)."""
    df = df.dropna(subset=["close"]).reset_index(drop=True)
    df[["high", "low"]] = df[["high", "low"]].where(df[["high", "low"]] > 0)
    return df


def align_contract(df: pd.DataFrame, meta: dict) -> pd.DataFrame:
    """Futures : la bougie en cours peut porter sur une autre échéance que les précédentes. On ramène celles-ci à son niveau."""
    price, change = meta.get("regularMarketPrice"), meta.get("regularMarketChangePercent")
    if price is None or change is None or len(df) < 2 or abs(price / df["close"].iloc[-1] - 1) > 0.001:
        return df
    ratio = price / (1 + change / 100) / df["close"].iloc[-2]
    # Un mois suffit aux variations et à l'ATR ; au-delà, les extrêmes sur 52 semaines restent des cours réellement cotés.
    recent = df.index[-22:-1]
    df = df.copy()
    df.loc[recent, ["high", "low", "close"]] *= ratio
    return df


def _num(x) -> float | None:
    return None if pd.isna(x) else round(float(x), 4)


def _pct(close: pd.Series, n: int) -> float | None:
    return round((close.iloc[-1] / close.iloc[-1 - n] - 1) * 100, 2) if len(close) > n else None


def summarize(df: pd.DataFrame, today: date, with_ranges: bool = False) -> dict:
    close = df["close"]
    out = {
        "dernier": round(float(close.iloc[-1]), 4),
        "date_derniere_seance": str(df["date"].iloc[-1]),
        "seance_du_jour": df["date"].iloc[-1] == today,
        "var_jour_pct": _pct(close, 1),
        "var_semaine_pct": _pct(close, 5),
        "var_mois_pct": _pct(close, 21),
        "haut_52s": _num(df["high"].tail(252).max()),
        "bas_52s": _num(df["low"].tail(252).min()),
        "seances_recentes": recent_sessions(df),
    }
    if with_ranges and len(df) > 15 and df[["high", "low"]].tail(15).notna().all().all():
        out["ranges"] = compute_ranges(df)
    return out


def get_markets(today: date) -> dict:
    out = {}
    for ticker, name in INDICES.items():
        df = history(ticker)
        out[name] = summarize(df, today, ticker in RANGED) if df is not None else None
    return out
