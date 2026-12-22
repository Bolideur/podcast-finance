"""Relecture automatique de data/script.txt : signale ce qui fatigue à l'écoute. Ne bloque jamais la publication."""
import json
import re
from datetime import datetime
from pathlib import Path

from podcast.feed import PARIS

_NUM = ("zéro|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|treize|quatorze|quinze|seize|vingts?|trente|quarante|"
        "cinquante|soixante|cents?|mille|millions?|milliards?")
_NUMBER = re.compile(rf"\b(?:une?(?: virgule)?[- ])?(?:{_NUM})(?:[- ](?:et[- ](?:une?|onze|demie?)|virgule|une?|{_NUM}))*\b", re.IGNORECASE)
_RANGE = re.compile(r"\b(?:de|entre) #(?: \w+)?(?: #)? (?:à|et) #(?! %)", re.IGNORECASE)
_YEAR = re.compile(r"deux mille vingt[- ]\w+", re.IGNORECASE)


def _body(script: str) -> str:
    """Le texte dit, sans les noms des voix ; « pour cent » devient % pour ne pas compter comme un nombre."""
    text = re.sub(r"^\s*(?:VIVIENNE|R[ÉE]MY)\s*:\s*", "", script, flags=re.MULTILINE | re.IGNORECASE)
    return re.sub(r"pour cent", "%", text, flags=re.IGNORECASE)


def _precise_numbers(body: str) -> list[str]:
    """Les nombres longs (4 mots ou plus), hors années : ceux que l'oreille remarque quand ils reviennent."""
    found = (n.lower().replace("-", " ") for n in _NUMBER.findall(body))
    return [n for n in found if len(n.split()) >= 4 and not _YEAR.fullmatch(n)]


def check(script: str, previous: str = "", allowed_ranges: int = 3) -> list[str]:
    body = _body(script)
    words = len(re.findall(r"[^\W\d_]+", body))
    alerts = []
    if words > 3000:
        alerts.append(f"{words} mots : 3 000 au maximum, couper le sujet le moins utile")
    density = len(_NUMBER.findall(body)) / words * 100
    if density > 4:
        alerts.append(f"{density:.1f} nombres pour 100 mots : 4 au maximum, garder ceux qui servent une idée")
    ranges = len(_RANGE.findall(_NUMBER.sub("#", body)))
    if ranges > allowed_ranges:
        alerts.append(f"{ranges} fourchettes de prix : {allowed_ranges} au maximum (liste ranges_a_annoncer)")
    numbers = _precise_numbers(body)
    twice = sorted({n for n in numbers if numbers.count(n) > 1})
    if twice:
        alerts.append("nombres dits plusieurs fois : " + ", ".join(twice))
    again = sorted(set(numbers) & set(_precise_numbers(_body(previous))))
    if len(again) > 5:  # quelques niveaux ronds reviennent forcément tant que le prix ne bouge pas
        alerts.append("nombres déjà dits dans l'épisode précédent (5 au maximum) : " + ", ".join(again))
    host = re.findall(r"^\s*VIVIENNE\s*:\s*(.*)$", script, re.MULTILINE | re.IGNORECASE)
    short = [line for line in host if line.rstrip().endswith("?") and len(line.split()) < 8]
    if len(short) > len(host) / 5:
        alerts.append(f"{len(short)} répliques de Vivienne sur {len(host)} sont des questions de moins de 8 mots : 1 sur 5 au maximum")
    return alerts


if __name__ == "__main__":
    today = datetime.now(PARIS).date().isoformat()
    before = [p for p in sorted(Path("docs/episodes").glob("*.txt")) if p.stem < today]
    data = json.loads(Path("data/today.json").read_text())
    alerts = check(Path("data/script.txt").read_text(), before[-1].read_text() if before else "", len(data["ranges_a_annoncer"]))
    print("\n".join(f"- {a}" for a in alerts) or "Rien à signaler.")
