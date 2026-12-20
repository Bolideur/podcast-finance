"""Ranges jour/semaine à partir de l'ATR 14 jours."""
import math

import pandas as pd


def atr(df: pd.DataFrame, n: int = 14) -> float:
    prev = df["close"].shift(1)
    tr = pd.concat(
        [df["high"] - df["low"], (df["high"] - prev).abs(), (df["low"] - prev).abs()], axis=1
    ).max(axis=1)
    return float(tr.tail(n).mean())


def compute_ranges(df: pd.DataFrame, days_per_week: int = 5) -> dict:
    """Range jour = dernier close ± ATR14 ; semaine = ± ATR14 × √(jours de cotation par semaine)."""
    a = atr(df)
    c = float(df["close"].iloc[-1])
    w = a * math.sqrt(days_per_week)
    return {"day": [round(c - a, 4), round(c + a, 4)], "week": [round(c - w, 4), round(c + w, 4)], "atr14": round(a, 4)}


def recent_sessions(df: pd.DataFrame, n: int = 3) -> dict:
    """{date ISO: [haut, bas]} des n dernières bougies, pour le bilan des ranges du lendemain."""
    tail = df.tail(n)
    return {str(d): [float(h), float(l)] for d, h, l in zip(tail["date"], tail["high"], tail["low"]) if h == h and l == l}


def check_ranges(previous: list, actual_high: float, actual_low: float) -> str:
    low, high = previous
    up, down = actual_high > high, actual_low < low
    if up and down:
        return "cassé des deux côtés"
    if up:
        return "cassé à la hausse"
    if down:
        return "cassé à la baisse"
    return "dans le range"
