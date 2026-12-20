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
BITRATE = 48_000  # format par défaut d'edge-tts : audio-24khz-48kbitrate-mono-mp3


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
    turns = parse_turns(text)
    by_edge_voice = {v: k for k, v in VOICES.items()}
    try:
        # Google limite chaque requête à 5 000 octets : 2 000 caractères laissent de la marge pour les accents.
        audio = b"".join(
            _google(c, GOOGLE_VOICES[by_edge_voice.get(v, "VIVIENNE")]) for v, turn in turns for c in split_text(turn, 2000)
        )
    except Exception as e:  # clé absente, quota, réseau : l'épisode sort quand même avec edge-tts
        log.warning("Google TTS indisponible (%s), repli sur edge-tts", e)
        audio = b"".join(asyncio.run(_speak(c, v)) for v, turn in turns for c in split_text(turn))
    if not audio:
        raise RuntimeError("aucun son généré")
    out_path.write_bytes(audio)
    # shortcut: durée estimée au débit edge-tts (48 kb/s), fausse pour Google ; lire l'en-tête MP3 si l'appli l'affiche mal.
    return len(audio) * 8 / BITRATE
