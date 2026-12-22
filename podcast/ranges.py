"""Ranges jour/semaine à partir de l'ATR 14 jours."""
import math
from datetime import date, timedelta

import pandas as pd

CRYPTO = ("BTC", "ETH")
ALWAYS_ANNOUNCED = ("BTC", "S&P 500", "CAC 40")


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


def week_ranges(flat: dict, stored: dict, today: date) -> dict:
    """Ranges de la semaine, figés à la première collecte de la semaine pour rester comparables jusqu'au dimanche."""
    monday = str(today - timedelta(days=today.weekday()))
    if stored.get("lundi") != monday:
        stored = {"lundi": monday, "annonce_le": str(today), "ranges": {}}
    return {**stored, "ranges": {name: s["ranges"]["week"] for name, s in flat.items()} | stored["ranges"]}


def ranges_to_announce(flat: dict, review: list[dict], week: dict, today: date) -> list[dict]:
    """Les seuls ranges à dire à l'antenne, un par actif : les trois principaux, et les autres s'il s'y passe quelque chose."""
    # shortcut: si un future change d'échéance en cours de semaine, son range du lundi porte sur l'ancienne ; à recaler si ça crée de fausses alertes.
    broken = {r["actif"]: r["verdict"] for r in review if r["verdict"] != "dans le range"}
    new_week = week["annonce_le"] == str(today)
    out = []
    for name, s in flat.items():
        if today.weekday() >= 5 and name not in CRYPTO:
            continue
        low, high = week["ranges"][name]
        position = ((s["prix"] if "prix" in s else s["dernier"]) - low) / (high - low)
        edge = ("sorti par le bas" if position < 0 else "sorti par le haut" if position > 1
                else "proche du bas" if position < 0.1 else "proche du haut" if position > 0.9 else None)
        reasons = [f"range de la veille {broken[name]}"] if name in broken else []
        if edge:
            reasons.append(f"{edge} du range de la semaine")
        if not reasons and name not in ALWAYS_ANNOUNCED:
            continue
        weekly = bool(edge) or (new_week and name in ALWAYS_ANNOUNCED)
        # Le blé est coté en cents par boisseau : on donne le range en euros la tonne, comme le prix à l'antenne.
        unit = s["eur_par_tonne"] / s["dernier"] if "eur_par_tonne" in s else 1
        out.append({"actif": name, "horizon": "semaine" if weekly else "jour",
                    "range": [round(x * unit, 2) for x in ((low, high) if weekly else s["ranges"]["day"])],
                    "raison": " ; ".join(reasons) or "actif principal"})
    return out
