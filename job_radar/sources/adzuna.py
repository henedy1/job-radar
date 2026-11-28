"""Adzuna jobs API (optional – runs only if ADZUNA_APP_ID / ADZUNA_APP_KEY are set).
Free key: https://developer.adzuna.com
"""
import logging
import os
import time

import requests

from .. import config

log = logging.getLogger(__name__)
URL = "https://api.adzuna.com/v1/api/jobs/de/search/{page}"


def enabled():
    return bool(os.getenv("ADZUNA_APP_ID") and os.getenv("ADZUNA_APP_KEY"))


def _search(what, where=None, distance=None, pages=2):
    params = {
        "app_id": os.getenv("ADZUNA_APP_ID"), "app_key": os.getenv("ADZUNA_APP_KEY"),
        "results_per_page": 50, "what": what, "max_days_old": config.MAX_AGE_DAYS,
        "content-type": "application/json",
    }
    if where:
        params["where"] = where
    if distance:
        params["distance"] = distance
    for page in range(1, pages + 1):
        try:
            r = requests.get(URL.format(page=page), params=params, timeout=30)
            r.raise_for_status()
            res = r.json().get("results") or []
        except (requests.RequestException, ValueError) as e:
            log.warning("Adzuna '%s' failed: %s", what, e)
            return
        yield from res
        if len(res) < 50:
            return
        time.sleep(config.REQUEST_DELAY)


def _norm(raw, tab, category=None):
    return {
        "id": f"adzuna:{raw.get('id')}",
        "source": "Adzuna",
        "title": raw.get("title", ""),
        "company": (raw.get("company") or {}).get("display_name", ""),
        "location": (raw.get("location") or {}).get("display_name", ""),
        "lat": raw.get("latitude"), "lon": raw.get("longitude"),
        "url": raw.get("redirect_url", ""),
        "posted": (raw.get("created") or "")[:10],
        "description": raw.get("description", ""),  # snippet only
        "tab": tab,
        "query": {"category": category} if category else {},
    }


def fetch():
    if not enabled():
        log.info("Adzuna: skipped (no API key)")
        return []
    out = []
    for raw in _search("Minijob", config.HOME["name"], config.MINIJOB_RADIUS_KM, pages=4):
        out.append(_norm(raw, "minijob"))
    for cat, spec in config.CATEGORIES.items():
        for q in spec["queries"][:1]:
            for raw in _search(q, pages=2):  # Germany-wide; location filtered in classify
                out.append(_norm(raw, "career", cat))
    log.info("Adzuna: %d", len(out))
    return out
