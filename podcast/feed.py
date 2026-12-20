"""Flux RSS podcast (RSS 2.0 + balises iTunes) généré à partir de docs/episodes/."""
import xml.etree.ElementTree as ET
from datetime import date, datetime, time, timedelta
from email.utils import format_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ITUNES = "http://www.itunes.com/dtds/podcast-1.0.dtd"
TITLE = "Point marché quotidien"
PARIS = ZoneInfo("Europe/Paris")


def _episode_date(p: Path) -> date | None:
    try:
        return date.fromisoformat(p.stem)
    except ValueError:
        return None


def prune(episodes_dir: Path, keep_days: int = 30, today: date | None = None) -> None:
    limit = (today or date.today()) - timedelta(days=keep_days)
    for p in episodes_dir.glob("*"):
        d = _episode_date(p)
        if d and d < limit:
            p.unlink()


def build_feed(episodes_dir: Path, base_url: str, durations: dict[str, float] | None = None) -> str:
    ET.register_namespace("itunes", ITUNES)
    rss = ET.Element("rss", {"version": "2.0"})
    ch = ET.SubElement(rss, "channel")
    for tag, val in [("title", TITLE), ("link", base_url), ("language", "fr-fr"),
                     ("description", "BTC, crypto, matières premières et bourses US/Europe, chaque jour à 11 h.")]:
        ET.SubElement(ch, tag).text = val
    ET.SubElement(ch, f"{{{ITUNES}}}author").text = "podcast-finance"
    ET.SubElement(ch, f"{{{ITUNES}}}explicit").text = "false"
    ET.SubElement(ch, f"{{{ITUNES}}}category", {"text": "Business"})
    for mp3 in sorted(episodes_dir.glob("*.mp3"), reverse=True):
        d = _episode_date(mp3)
        if not d:
            continue
        txt = mp3.with_suffix(".txt")
        item = ET.SubElement(ch, "item")
        ET.SubElement(item, "title").text = f"Point marché du {d:%d/%m/%Y}"
        ET.SubElement(item, "description").text = txt.read_text()[:600] if txt.exists() else ""
        ET.SubElement(item, "guid", {"isPermaLink": "false"}).text = f"podcast-finance-{d.isoformat()}"
        ET.SubElement(item, "pubDate").text = format_datetime(datetime.combine(d, time(11, 0), PARIS))
        ET.SubElement(item, "enclosure", {"url": f"{base_url}/episodes/{mp3.name}", "length": str(mp3.stat().st_size), "type": "audio/mpeg"})
        secs = (durations or {}).get(mp3.name) or mp3.stat().st_size * 8 / 48_000
        ET.SubElement(item, f"{{{ITUNES}}}duration").text = str(int(secs))
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(rss, encoding="unicode")
