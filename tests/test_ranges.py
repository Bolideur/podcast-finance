from datetime import date

import pandas as pd
import pytest

from podcast.ranges import check_ranges, compute_ranges, ranges_to_announce, week_ranges


def frame(n=30, close=100.0, spread=2.0):
    return pd.DataFrame({"high": [close + spread / 2] * n, "low": [close - spread / 2] * n, "close": [close] * n})


def test_compute_ranges_uses_atr():
    r = compute_ranges(frame(), days_per_week=4)
    assert r["atr14"] == pytest.approx(2.0)
    assert r["day"] == pytest.approx([98.0, 102.0])
    assert r["week"] == pytest.approx([96.0, 104.0])  # ATR × √4


@pytest.mark.parametrize(
    "high,low,expected",
    [(101, 99, "dans le range"), (103, 99, "cassé à la hausse"), (101, 97, "cassé à la baisse"), (103, 97, "cassé des deux côtés")],
)
def test_check_ranges(high, low, expected):
    assert check_ranges([98, 102], high, low) == expected


MONDAY, TUESDAY, SATURDAY = date(2026, 12, 21), date(2026, 12, 22), date(2026, 12, 26)


def asset(price, **extra):
    return {"dernier": price, "ranges": {"day": [price - 5, price + 5], "week": [price - 10, price + 10]}, **extra}


def test_week_ranges_frozen_until_next_monday():
    monday = week_ranges({"DAX": asset(100)}, {}, MONDAY)
    tuesday = week_ranges({"DAX": asset(108), "or": asset(50)}, monday, TUESDAY)
    assert tuesday["ranges"] == {"DAX": [90, 110], "or": [40, 60]}  # DAX figé lundi, or absent lundi donc ajouté
    assert week_ranges({"DAX": asset(108)}, tuesday, date(2026, 12, 28))["ranges"] == {"DAX": [98, 118]}


def test_announce_monday_gives_week_range_of_main_assets_only():
    flat = {"BTC": {"prix": 100, "ranges": asset(100)["ranges"]}, "S&P 500": asset(100), "DAX": asset(100)}
    out = ranges_to_announce(flat, [], week_ranges(flat, {}, MONDAY), MONDAY)
    assert [(r["actif"], r["horizon"], r["range"]) for r in out] == [("BTC", "semaine", [90, 110]), ("S&P 500", "semaine", [90, 110])]


def test_announce_other_days_only_when_something_happens():
    start = {"CAC 40": asset(100), "DAX": asset(100), "or": asset(100), "Brent": asset(100), "cuivre": asset(100)}
    week = week_ranges(start, {}, MONDAY)
    flat = {"CAC 40": asset(101), "DAX": asset(101), "or": asset(109), "Brent": asset(101), "cuivre": asset(89)}
    review = [{"actif": "Brent", "verdict": "cassé à la hausse"}, {"actif": "DAX", "verdict": "dans le range"}]
    out = {r["actif"]: r for r in ranges_to_announce(flat, review, week, TUESDAY)}
    assert set(out) == {"CAC 40", "or", "Brent", "cuivre"}  # DAX : rien à signaler
    assert out["CAC 40"]["horizon"] == "jour" and out["CAC 40"]["range"] == [96, 106]
    assert out["or"]["horizon"] == "semaine" and out["or"]["range"] == [90, 110] and "proche du haut" in out["or"]["raison"]
    assert "sorti par le bas" in out["cuivre"]["raison"]
    assert out["Brent"]["horizon"] == "jour" and "cassé à la hausse" in out["Brent"]["raison"]


def test_announce_weekend_crypto_only():
    flat = {"BTC": {"prix": 100, "ranges": asset(100)["ranges"]}, "S&P 500": asset(100)}
    week = week_ranges(flat, {}, MONDAY)
    assert [r["actif"] for r in ranges_to_announce(flat, [], week, SATURDAY)] == ["BTC"]


def test_announce_wheat_in_euros_per_tonne():
    flat = {"blé": asset(500, eur_par_tonne=250.0)}
    week = week_ranges(flat, {}, MONDAY)
    out = ranges_to_announce(flat, [{"actif": "blé", "verdict": "cassé à la baisse"}], week, TUESDAY)
    assert out[0]["range"] == [247.5, 252.5]
