import json
import time

from podcast import news, polymarket

RSS = """<?xml version="1.0"?><rss version="2.0"><channel><title>Source A</title>
<item><title>Bitcoin franchit 100k</title><pubDate>{recent}</pubDate><description>Résumé &lt;b&gt;</description></item>
<item><title>bitcoin franchit 100k</title><pubDate>{recent}</pubDate></item>
<item><title>Vieille news</title><pubDate>Mon, 01 Jan 2024 08:00:00 GMT</pubDate></item>
</channel></rss>"""


class Resp:
    def __init__(self, content):
        self.content = content

    def raise_for_status(self):
        pass


def test_news_filters_old_and_dedupes(monkeypatch):
    recent = time.strftime("%a, %d %b %Y %H:%M:%S GMT", time.gmtime())
    def get(url, **kw):
        if "down" in url:
            raise ConnectionError("injoignable")
        return Resp(RSS.format(recent=recent).encode())
    monkeypatch.setattr(news.requests, "get", get)
    out = news.get_news(["https://ok", "https://down"])
    assert [n["titre"] for n in out] == ["Bitcoin franchit 100k"]
    assert out[0]["source"] == "Source A"


def test_polymarket_filters_and_sorts(monkeypatch):
    markets = [
        {"question": "Fed rate cut in January?", "outcomes": json.dumps(["Yes", "No"]), "outcomePrices": json.dumps(["0.3", "0.7"]),
         "oneDayPriceChange": "-0.05", "volume24hr": 1000, "endDate": "2027-01-28"},
        {"question": "Will Bitcoin hit $150k?", "outcomes": json.dumps(["Yes", "No"]), "outcomePrices": json.dumps(["0.12", "0.88"]),
         "oneDayPriceChange": "0.01", "volume24hr": 5000},
        {"question": "Who wins the Super Bowl?", "outcomes": "[]", "outcomePrices": "[]", "volume24hr": 99999},
        {"question": "Inflation above 3%?", "outcomes": "pas du json", "outcomePrices": "[]", "volume24hr": 10},
    ]
    monkeypatch.setattr(polymarket, "get_json", lambda url, params=None: markets)
    out = polymarket.get_polymarket()
    assert [m["question"] for m in out] == ["Will Bitcoin hit $150k?", "Fed rate cut in January?"]
    assert out[1]["probabilites"] == {"Yes": 30.0, "No": 70.0}
    assert out[1]["variation_24h_pts"] == -5.0


def test_polymarket_down(monkeypatch):
    monkeypatch.setattr(polymarket, "get_json", lambda url, params=None: None)
    assert polymarket.get_polymarket() == []
