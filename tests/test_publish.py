import xml.etree.ElementTree as ET
from datetime import date

import pytest

from podcast import feed, publish, tts


def test_split_text_long():
    text = "\n".join(["Phrase numéro un. " * 40] * 15)  # ~10 000 caractères
    chunks = tts.split_text(text, 3000)
    assert len(chunks) > 1 and all(len(c) <= 3000 for c in chunks)
    assert "".join(chunks).replace("\n", "").replace(" ", "") .count("Phrasenuméroun") == 600


def test_split_huge_paragraph():
    chunks = tts.split_text("Mot. " * 2000, 3000)
    assert all(len(c) <= 3000 for c in chunks)


@pytest.fixture
def fake_tts(monkeypatch):
    def synth(text, out):
        out.write_bytes(b"\xff" * 6000)
        return 1.0
    monkeypatch.setattr(publish.tts, "synthesize", synth)


def test_publish_end_to_end(tmp_path, fake_tts):
    script = tmp_path / "script.txt"
    script.write_text("Bonjour Erwan, BTC & ETH <fort> aujourd'hui. " * 20)
    old = tmp_path / "docs" / "episodes"
    old.mkdir(parents=True)
    (old / "2026-10-01.mp3").write_bytes(b"x")
    mp3 = publish.publish(date(2026, 12, 21), tmp_path / "docs", script)
    assert mp3.exists() and mp3.with_suffix(".txt").exists()
    assert not (old / "2026-10-01.mp3").exists()  # purge > 30 jours
    root = ET.fromstring((tmp_path / "docs" / "feed.xml").read_text())  # XML valide malgré & et <
    items = root.findall("channel/item")
    assert len(items) == 1
    assert items[0].find("title").text == "Point marché du 21/12/2026"
    assert items[0].find("enclosure").get("url") == "https://bolideur.github.io/podcast-finance/episodes/2026-12-21.mp3"
    with pytest.raises(FileExistsError):
        publish.publish(date(2026, 12, 21), tmp_path / "docs", script)


def test_publish_refuses_missing_script(tmp_path, fake_tts):
    with pytest.raises(ValueError):
        publish.publish(date(2026, 12, 21), tmp_path / "docs", tmp_path / "absent.txt")


def test_feed_orders_newest_first(tmp_path):
    for d in ("2026-12-19", "2026-12-20"):
        (tmp_path / f"{d}.mp3").write_bytes(b"x" * 100)
    (tmp_path / ".gitkeep").write_text("")
    root = ET.fromstring(feed.build_feed(tmp_path, "https://x"))
    assert [i.find("title").text for i in root.findall("channel/item")] == ["Point marché du 20/12/2026", "Point marché du 19/12/2026"]


def test_parse_turns_dialogue():
    text = "VIVIENNE : Bonjour Erwan.\nRÉMY : Salut !\nLe bitcoin recule.\n\nVIVIENNE: On regarde ça."
    assert tts.parse_turns(text) == [
        (tts.VOICES["VIVIENNE"], "Bonjour Erwan."),
        (tts.VOICES["RÉMY"], "Salut !\nLe bitcoin recule."),
        (tts.VOICES["VIVIENNE"], "On regarde ça."),
    ]


def test_parse_turns_plain_text_single_voice():
    assert tts.parse_turns("Bonjour.\nSuite.") == [(tts.VOICE, "Bonjour.\nSuite.")]


def test_synthesize_uses_each_voice(tmp_path, monkeypatch):
    calls = []

    async def speak(chunk, voice):
        calls.append(voice)
        return b"\xff" * 10

    monkeypatch.setattr(tts, "_speak", speak)
    tts.synthesize("VIVIENNE : Bonjour.\nREMY : Salut.", tmp_path / "a.mp3")
    assert calls == [tts.VOICES["VIVIENNE"], tts.VOICES["RÉMY"]]
    assert (tmp_path / "a.mp3").read_bytes() == b"\xff" * 20
