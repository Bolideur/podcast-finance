import pandas as pd
import pytest

from podcast.ranges import check_ranges, compute_ranges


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
