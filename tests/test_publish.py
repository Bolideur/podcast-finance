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
    monkeypatch.setattr(tts.requests, "post", lambda *a, **k: GoogleResp(fail=True))
    tts.synthesize("VIVIENNE : Bonjour.\nREMY : Salut.", tmp_path / "a.mp3")
    assert calls == [tts.VOICES["VIVIENNE"], tts.VOICES["RÉMY"]]
    assert (tmp_path / "a.mp3").read_bytes() == b"\xff" * 20


class GoogleResp:
    def __init__(self, fail=False):
        self.fail = fail

    def raise_for_status(self):
        if self.fail:
            raise RuntimeError("403 API key not valid")

    def json(self):
        import base64
        return {"audioContent": base64.b64encode(b"GG").decode()}


def test_synthesize_google_chirp(tmp_path, monkeypatch):
    sent = []
    def post(url, json, headers, timeout):
        sent.append(json["voice"]["name"])
        assert len(json["input"]["text"].encode()) <= 5000
        return GoogleResp()
    monkeypatch.setattr(tts.requests, "post", post)
    tts.synthesize("VIVIENNE : Bonjour.\nRÉMY : " + "Phrase longue. " * 400, tmp_path / "a.mp3")
    assert sent[0] == tts.GOOGLE_VOICES["VIVIENNE"]
    assert set(sent[1:]) == {tts.GOOGLE_VOICES["RÉMY"]} and len(sent) > 2
    assert (tmp_path / "a.mp3").read_bytes() == b"GG" * len(sent)


def test_synthesize_falls_back_to_edge(tmp_path, monkeypatch):
    monkeypatch.setattr(tts.requests, "post", lambda *a, **k: GoogleResp(fail=True))

    async def speak(chunk, voice):
        return b"EE"

    monkeypatch.setattr(tts, "_speak", speak)
    tts.synthesize("VIVIENNE : Bonjour.\nRÉMY : Salut.", tmp_path / "a.mp3")
    assert (tmp_path / "a.mp3").read_bytes() == b"EEEE"


def test_blank_line_between_topics_adds_a_pause(tmp_path, monkeypatch):
    monkeypatch.setattr(tts.requests, "post", lambda *a, **k: GoogleResp())
    tts.synthesize("VIVIENNE : Le bitcoin.\nRÉMY : Stable.\n\nVIVIENNE : Le pétrole.", tmp_path / "a.mp3")
    assert (tmp_path / "a.mp3").read_bytes() == b"GGGG" + tts.PAUSE + b"GG"
    # une ligne vide au milieu d'une réplique ne change ni la voix ni le rythme
    tts.synthesize("RÉMY : Un.\n\nDeux.", tmp_path / "b.mp3")
    assert (tmp_path / "b.mp3").read_bytes() == b"GG"


def test_mp3_duration_reads_bitrate(tmp_path):
    google = tmp_path / "g.mp3"
    google.write_bytes(b"\xff\xf3\x44\xc4" + b"\x00" * 3996)  # MPEG-2 couche III, 32 kb/s : 4 000 octets = 1 s
    assert feed.mp3_duration(google) == pytest.approx(1.0)
    edge = tmp_path / "e.mp3"
    edge.write_bytes(b"ID3\x03\x00\x00\x00\x00\x00\x0a" + b"\x00" * 10 + b"\xff\xf3\x64\xc4" + b"\x00" * 5996)  # 48 kb/s
    assert feed.mp3_duration(edge) == pytest.approx(1.0)


def test_published_episodes_have_plausible_duration():
    from pathlib import Path
    for mp3 in Path("docs/episodes").glob("*.mp3"):
        assert 60 < feed.mp3_duration(mp3) < 1800, mp3  # 1 à 30 min
