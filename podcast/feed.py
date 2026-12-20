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


# Débits MP3 couche III (kb/s) par index : MPEG-1, puis MPEG-2/2.5 (24 kHz pour Google et edge-tts).
_KBPS = {
    3: [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320],
    2: [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160],
}


def mp3_duration(path: Path) -> float:
    """Durée d'un MP3 à débit constant : taille / débit lu dans l'en-tête de la première trame."""
    data = path.read_bytes()
    start = 0
    if data[:3] == b"ID3":  # taille de l'étiquette ID3 en entiers « syncsafe » (7 bits par octet)
        start = 10 + ((data[6] << 21) | (data[7] << 14) | (data[8] << 7) | data[9])
    i = data.find(b"\xff", start)
    while i != -1 and i + 2 < len(data):
        b1, b2 = data[i + 1], data[i + 2]
        if b1 & 0xE0 == 0xE0 and (b1 >> 1) & 0x3 == 1:  # synchro + couche III
            kbps = _KBPS[3 if (b1 >> 3) & 0x3 == 3 else 2][b2 >> 4]
            if kbps:
                return (len(data) - start) * 8 / (kbps * 1000)
        i = data.find(b"\xff", i + 1)
    return len(data) * 8 / 48_000  # en-tête illisible : débit d'edge-tts par défaut


def build_feed(episodes_dir: Path, base_url: str) -> str:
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
        ET.SubElement(item, f"{{{ITUNES}}}duration").text = str(int(mp3_duration(mp3)))
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(rss, encoding="unicode")
