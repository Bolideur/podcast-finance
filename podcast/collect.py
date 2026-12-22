"""Collecte toutes les sources dans data/today.json, avec le bilan des ranges annoncés la veille."""
import json
import logging
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from podcast import commodities, crypto, markets, news, polymarket, sectors, stocks
from podcast.ranges import check_ranges, ranges_to_announce, week_ranges

log = logging.getLogger(__name__)
DATA = Path("data")


def _ranged(data: dict) -> dict:
    """Aplatit les actifs qui portent des ranges : {nom: résumé}."""
    flat = {}
    for name in ("BTC", "ETH"):
        if data.get(name):
            flat[name] = data[name]
    for name, s in (data.get("indices") or {}).items():
        if s and "ranges" in s:
            flat[name] = s
    for theme in (data.get("matieres_premieres") or {}).values():
        for name, s in (theme or {}).items():
            if s and "ranges" in s:
                flat[name] = s
    return flat


def range_review(flat: dict, history: dict) -> list[dict]:
    """Compare les ranges du dernier épisode avec la séance du même jour."""
    if not history:
        return []
    prev_date = max(history)
    out = []
    for name, rng in history[prev_date].items():
        session = (flat.get(name) or {}).get("seances_recentes", {}).get(prev_date)
        if session:
            out.append({"actif": name, "date": prev_date, "range_annonce": rng, "haut": session[0], "bas": session[1],
                        "verdict": check_ranges(rng, session[0], session[1])})
    return out


def _sectors() -> dict:
    data = {t: markets.history(t) for t in sectors.UNIVERSE}
    benches = {}
    for region, t in sectors.BENCHMARKS.items():
        df = markets.history(t)
        if df is not None:
            benches[region] = df["close"]
    ranked = sectors.rank_sectors(data, benches)
    return {"classement": ranked, "tickers_invalides": [t for t, d in data.items() if d is None]}


def _safe(errors: list, name: str, fn, *args):
    try:
        return fn(*args)
    except Exception as e:  # une source qui plante ne bloque pas l'épisode
        log.exception("source %s", name)
        errors.append(f"{name} : {e}")
        return None


def collect(today: date, data_dir: Path = DATA) -> dict:
    data_dir.mkdir(exist_ok=True)
    errors: list[str] = []
    data = {
        "date": today.isoformat(),
        "genere_a": datetime.now(ZoneInfo("Europe/Paris")).isoformat(timespec="minutes"),
        "BTC": _safe(errors, "BTC", crypto.get_crypto, "BTC"),
        "ETH": _safe(errors, "ETH", crypto.get_crypto, "ETH"),
        "indices": _safe(errors, "indices", markets.get_markets, today),
        "valeurs_phares": _safe(errors, "valeurs phares", stocks.get_stocks, today),
        "matieres_premieres": _safe(errors, "matières premières", commodities.get_commodities, today),
        "marches_porteurs": _safe(errors, "marchés porteurs", _sectors),
        "polymarket": _safe(errors, "Polymarket", polymarket.get_polymarket),
        "actus": _safe(errors, "actus", news.get_news),
    }
    for key in ("BTC", "ETH", "indices", "matieres_premieres", "polymarket", "actus"):
        if not data[key]:
            errors.append(f"{key} : aucune donnée")

    prev_sectors_path = data_dir / "sectors_prev.json"
    if data["marches_porteurs"]:
        prev = json.loads(prev_sectors_path.read_text()) if prev_sectors_path.exists() else None
        data["marches_porteurs"]["rotations"] = sectors.rotation(data["marches_porteurs"]["classement"], prev)
        prev_sectors_path.write_text(json.dumps(data["marches_porteurs"]["classement"], ensure_ascii=False))

    history_path = data_dir / "ranges_history.json"
    history = json.loads(history_path.read_text()) if history_path.exists() else {}
    history.pop(today.isoformat(), None)  # relance le même jour : on compare toujours à l'épisode précédent
    flat = _ranged(data)
    data["bilan_ranges"] = range_review(flat, history)
    history[today.isoformat()] = {name: s["ranges"]["day"] for name, s in flat.items()}
    history = dict(sorted(history.items())[-30:])
    history_path.write_text(json.dumps(history, ensure_ascii=False, indent=1))

    week_path = data_dir / "ranges_semaine.json"
    week = week_ranges(flat, json.loads(week_path.read_text()) if week_path.exists() else {}, today)
    week_path.write_text(json.dumps(week, ensure_ascii=False, indent=1))
    data["ranges_a_annoncer"] = ranges_to_announce(flat, data["bilan_ranges"], week, today)

    data["erreurs"] = errors
    (data_dir / "today.json").write_text(json.dumps(data, ensure_ascii=False, indent=1, default=str))
    return data


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    d = collect(datetime.now(ZoneInfo("Europe/Paris")).date())
    print(f"data/today.json écrit, erreurs : {d['erreurs'] or 'aucune'}", file=sys.stderr)
