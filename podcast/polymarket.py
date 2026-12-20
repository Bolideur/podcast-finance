"""Probabilités Polymarket (API publique Gamma) sur les marchés qui comptent pour l'épisode."""
import json

from podcast.http import get_json

KEYWORDS = ["bitcoin", "btc", "ethereum", "fed", "rate cut", "ecb", "recession", "inflation", "tariff", "s&p"]


def get_polymarket(keywords: list[str] = KEYWORDS, top: int = 8) -> list[dict]:
    j = get_json(
        "https://gamma-api.polymarket.com/markets",
        {"active": "true", "closed": "false", "limit": 500, "order": "volume24hr", "ascending": "false"},
    )
    if not isinstance(j, list):
        return []
    out = []
    for m in j:
        q = (m.get("question") or "").lower()
        if not any(k in q for k in keywords):
            continue
        try:
            outcomes = json.loads(m.get("outcomes") or "[]")
            prices = [float(p) for p in json.loads(m.get("outcomePrices") or "[]")]
        except (ValueError, TypeError):
            continue
        out.append({
            "question": m.get("question"),
            "probabilites": {o: round(p * 100, 1) for o, p in zip(outcomes, prices)},
            "variation_24h_pts": round(float(m.get("oneDayPriceChange") or 0) * 100, 1),
            "volume_24h_usd": round(float(m.get("volume24hr") or 0)),
            "echeance": m.get("endDate"),
        })
    return sorted(out, key=lambda x: x["volume_24h_usd"], reverse=True)[:top]
