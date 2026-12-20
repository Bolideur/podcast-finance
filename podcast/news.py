"""Titres d'actualité récents depuis des flux RSS."""
import calendar
import logging
import time

import feedparser
import requests

from podcast.http import HEADERS

log = logging.getLogger(__name__)

FEEDS = [
    "https://www.coindesk.com/arc/outboundfeeds/rss/",
    "https://cointelegraph.com/rss",
    "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10000664",
    "https://feeds.content.dowjones.io/public/rss/mw_topstories",
    "https://services.lesechos.fr/rss/les-echos-finance-marches.xml",
    "https://www.boursorama.com/rss/actualites/economie",
]


def get_news(feeds: list[str] = FEEDS, since_hours: int = 24, now: float | None = None, limit: int = 60) -> list[dict]:
    now = now or time.time()
    seen, out = set(), []
    for url in feeds:
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            r.raise_for_status()
            parsed = feedparser.parse(r.content)
        except Exception as e:
            log.warning("flux %s : %s", url, e)
            continue
        source = parsed.feed.get("title", url)
        for e in parsed.entries:
            t = e.get("published_parsed") or e.get("updated_parsed")
            ts = calendar.timegm(t) if t else None
            if ts and now - ts > since_hours * 3600:
                continue
            key = (e.get("title") or "").strip().lower()
            if not key or key in seen:
                continue
            seen.add(key)
            summary = (e.get("summary") or "").split("<")[0].strip()[:300]
            out.append({"titre": e.get("title").strip(), "source": source, "date_utc": ts, "resume": summary})
    return sorted(out, key=lambda x: x["date_utc"] or 0, reverse=True)[:limit]
