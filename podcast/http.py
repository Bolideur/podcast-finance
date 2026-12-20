"""GET JSON tolérant : renvoie None en cas d'échec, pour qu'une source en panne ne bloque pas l'épisode."""
import logging

import requests

log = logging.getLogger(__name__)
HEADERS = {"User-Agent": "podcast-finance/0.1"}


def get_json(url: str, params: dict | None = None, timeout: int = 15):
    try:
        r = requests.get(url, params=params, headers=HEADERS, timeout=timeout)
        r.raise_for_status()
        return r.json()
    except Exception as e:  # réseau, HTTP, JSON : tout échec = donnée absente
        log.warning("échec %s : %s", url, e)
        return None
