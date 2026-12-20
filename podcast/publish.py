"""data/script.txt -> docs/episodes/AAAA-MM-JJ.mp3 + .txt, purge 30 jours, docs/feed.xml."""
import sys
from datetime import date, datetime
from pathlib import Path

from podcast import tts
from podcast.feed import PARIS, build_feed, prune

BASE_URL = "https://bolideur.github.io/podcast-finance"
DOCS = Path("docs")
SCRIPT = Path("data/script.txt")


def publish(today: date, docs: Path = DOCS, script: Path = SCRIPT) -> Path:
    episodes = docs / "episodes"
    episodes.mkdir(parents=True, exist_ok=True)
    mp3 = episodes / f"{today.isoformat()}.mp3"
    if mp3.exists():
        raise FileExistsError(f"épisode déjà publié : {mp3}")
    text = script.read_text().strip() if script.exists() else ""
    if len(text) < 500:
        raise ValueError(f"{script} absent ou trop court ({len(text)} caractères)")
    tts.synthesize(text, mp3)
    mp3.with_suffix(".txt").write_text(text)
    prune(episodes, today=today)
    (docs / "feed.xml").write_text(build_feed(episodes, BASE_URL))
    return mp3


if __name__ == "__main__":
    try:
        print(publish(datetime.now(PARIS).date()))
    except (FileExistsError, ValueError) as e:
        sys.exit(str(e))
