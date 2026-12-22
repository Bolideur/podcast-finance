"""Synthèse vocale : Google Chirp 3 HD (quota gratuit 1 M caractères/mois), repli sur edge-tts si Google échoue.
Les morceaux MP3 sont concaténés en un seul fichier."""
import asyncio
import base64
import logging
import re
import os
from pathlib import Path

import edge_tts
import edge_tts.network
import requests

from podcast.feed import mp3_duration

log = logging.getLogger(__name__)

# edge-tts ne fait confiance qu'à certifi : on ajoute le CA du proxy de l'environnement cloud s'il existe.
if os.environ.get("SSL_CERT_FILE"):
    edge_tts.network.SSL_CTX.load_verify_locations(os.environ["SSL_CERT_FILE"])

VOICE = "fr-FR-VivienneMultilingualNeural"
# Script en dialogue : chaque réplique commence par « VIVIENNE : » ou « RÉMY : ».
VOICES = {"VIVIENNE": "fr-FR-VivienneMultilingualNeural", "RÉMY": "fr-FR-RemyMultilingualNeural"}
# Clé : secret réseau de l'environnement cloud (en-tête X-Goog-Api-Key injecté par le proxy) ou variable GOOGLE_TTS_API_KEY.
GOOGLE_URL = "https://texttospeech.googleapis.com/v1/text:synthesize"
GOOGLE_VOICES = {"VIVIENNE": "fr-FR-Chirp3-HD-Aoede", "RÉMY": "fr-FR-Chirp3-HD-Charon"}
_SPEAKER = re.compile(r"^\s*(VIVIENNE|R[ÉE]MY)\s*:\s*(.*)$", re.IGNORECASE)
# Une ligne vide avant une réplique marque un changement de sujet : l'oreille a besoin d'une respiration.
_TOPIC_BREAK = re.compile(r"\n\s*\n(?=\s*(?:VIVIENNE|R[ÉE]MY)\s*:)", re.IGNORECASE)
# 0,8 s de silence : 33 trames MP3 vides au format de Google (MPEG-2 couche III, 32 kb/s, 24 kHz mono, 96 octets pour 24 ms).
PAUSE = (b"\xff\xf3\x44\xc4" + bytes(92)) * 33


def split_text(text: str, max_chars: int = 3000) -> list[str]:
    """Découpe par paragraphes, puis par phrases si un paragraphe dépasse max_chars."""
    chunks, cur = [], ""
    pieces = []
    for para in [p.strip() for p in text.split("\n") if p.strip()]:
        if len(para) <= max_chars:
            pieces.append(para)
        else:
            pieces.extend(s.strip() + "." for s in para.split(".") if s.strip())
    for p in pieces:
        if cur and len(cur) + len(p) + 1 > max_chars:
            chunks.append(cur)
            cur = p
        else:
            cur = f"{cur}\n{p}" if cur else p
    if cur:
        chunks.append(cur)
    return chunks


def parse_turns(text: str) -> list[tuple[str, str]]:
    """[(voix, texte)] ; une ligne sans nom continue la réplique précédente ; sans aucun nom : une seule voix."""
    turns: list[list[str]] = []
    for line in text.splitlines():
        m = _SPEAKER.match(line)
        if m:
            name = m.group(1).upper().replace("REMY", "RÉMY")
            turns.append([VOICES[name], m.group(2).strip()])
        elif line.strip():
            if not turns:
                turns.append([VOICE, ""])
            turns[-1][1] = f"{turns[-1][1]}\n{line.strip()}".strip()
    return [(v, t) for v, t in turns if t]


async def _speak(chunk: str, voice: str) -> bytes:
    audio = b""
    async for msg in edge_tts.Communicate(chunk, voice).stream():
        if msg["type"] == "audio":
            audio += msg["data"]
    return audio


def _google(chunk: str, voice: str) -> bytes:
    r = requests.post(
        GOOGLE_URL,
        json={"input": {"text": chunk}, "voice": {"languageCode": "fr-FR", "name": voice}, "audioConfig": {"audioEncoding": "MP3"}},
        headers={"X-Goog-Api-Key": os.environ.get("GOOGLE_TTS_API_KEY", "remplace-par-le-proxy")},
        timeout=60,
    )
    r.raise_for_status()
    return base64.b64decode(r.json()["audioContent"])


def synthesize(text: str, out_path: Path) -> float:
    """Écrit le MP3 (une voix par interlocuteur) et renvoie sa durée approximative en secondes."""
    topics = [parse_turns(t) for t in _TOPIC_BREAK.split(text)]
    by_edge_voice = {v: k for k, v in VOICES.items()}
    try:
        # Google limite chaque requête à 5 000 octets : 2 000 caractères laissent de la marge pour les accents.
        audio = PAUSE.join(b"".join(
            _google(c, GOOGLE_VOICES[by_edge_voice.get(v, "VIVIENNE")]) for v, turn in turns for c in split_text(turn, 2000)
        ) for turns in topics)
    except Exception as e:  # clé absente, quota, réseau : l'épisode sort quand même avec edge-tts
        log.warning("Google TTS indisponible (%s), repli sur edge-tts", e)
        audio = PAUSE.join(b"".join(asyncio.run(_speak(c, v)) for v, turn in turns for c in split_text(turn)) for turns in topics)
    if not audio:
        raise RuntimeError("aucun son généré")
    out_path.write_bytes(audio)
    return mp3_duration(out_path)
