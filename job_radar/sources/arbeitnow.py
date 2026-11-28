"""Arbeitnow free job board API (Germany-focused, many English-speaking roles).
https://www.arbeitnow.com/api/job-board-api  – no key needed.
"""
import datetime as dt
import logging
import time

import requests

from .. import config
from ..util import city_coords, html_to_text

log = logging.getLogger(__name__)
URL = "https://www.arbeitnow.com/api/job-board-api"


def fetch(max_pages=15):
    out = []
    cutoff = dt.datetime.utcnow() - dt.timedelta(days=config.MAX_AGE_DAYS)
    for page in range(1, max_pages + 1):
        try:
            r = requests.get(URL, params={"page": page}, timeout=30,
                             headers={"User-Agent": "job-radar/1.0 (personal job alert)"})
            r.raise_for_status()
            data = r.json().get("data") or []
        except (requests.RequestException, ValueError) as e:
            log.warning("Arbeitnow page %d failed: %s", page, e)
            break
        if not data:
            break
        stop = False
        for raw in data:
            created = raw.get("created_at")
            posted = dt.datetime.utcfromtimestamp(created) if isinstance(created, (int, float)) else None
            if posted and posted < cutoff:
                stop = True
                continue
            lat, lon = city_coords(raw.get("location"))
            out.append({
                "id": f"arbeitnow:{raw.get('slug')}",
                "source": "Arbeitnow",
                "title": raw.get("title", ""),
                "company": raw.get("company_name", ""),
                "location": raw.get("location", ""),
                "lat": lat, "lon": lon,
                "url": raw.get("url", ""),
                "posted": posted.date().isoformat() if posted else "",
                "description": html_to_text(raw.get("description", "")),
                "remote_hint": bool(raw.get("remote")),
                "job_types": raw.get("job_types") or [],
                "tags": raw.get("tags") or [],
                "tab": None,  # decided in classify
            })
        if stop:
            break
        time.sleep(config.REQUEST_DELAY)
    log.info("Arbeitnow: %d", len(out))
    return out
