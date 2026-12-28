"""Which spots were used recently, carried from one run to the next via the deployed latest.json."""

import logging
import time

import requests

from .config import HISTORY_RETRY_DELAYS

logger = logging.getLogger(__name__)

HISTORY_KEY = "recent_spot_ids"


def fetch_recent_ids(url: str, get=requests.get, timeout: int = 10, sleep=time.sleep) -> list[str]:
    """Recent spot ids (newest first) from the deployed latest.json.

    A passing failure (network, server error, a broken page from the CDN) is tried again, because
    an empty result also restarts the published history. Any failure that remains, a first deploy
    or an unexpected format degrades to an empty list: history must never block image generation.
    """
    delays = iter(HISTORY_RETRY_DELAYS)
    while True:
        try:
            return _read_recent_ids(url, get, timeout)
        except (requests.RequestException, ValueError) as exc:
            delay = next(delays, None)
            if delay is None:
                return _without_history(exc)
            sleep(delay)
        except (KeyError, TypeError) as exc:
            return _without_history(exc)


def _read_recent_ids(url: str, get, timeout: int) -> list[str]:
    response = get(
        url,
        params={"t": int(time.time())},  # Pages sits behind a CDN; avoid a stale copy
        headers={"Cache-Control": "no-cache"},
        timeout=timeout,
    )
    if response.status_code == 404:  # nothing deployed yet: asking again cannot help
        logger.warning("no deployed spot history yet; choosing without it")
        return []
    response.raise_for_status()
    recent = response.json()[HISTORY_KEY]
    if not isinstance(recent, list) or not all(isinstance(item, str) for item in recent):
        raise TypeError(f"{HISTORY_KEY} is not a list of strings")
    return recent


def _without_history(exc: Exception) -> list[str]:
    logger.warning("spot history unavailable (%s); choosing without it", type(exc).__name__)
    return []


def record(recent: list[str], spot_id: str, limit: int) -> list[str]:
    """`spot_id` becomes the newest entry; older entries follow, without duplicates, up to limit."""
    return [spot_id, *(item for item in recent if item != spot_id)][:limit]
