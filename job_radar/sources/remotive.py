"""Remotive remote-jobs API (EU / worldwide remote roles).
https://remotive.com/api/remote-jobs – no key; please keep to a few calls per day
and link back to the original Remotive URL (we do).
"""
import logging

import requests

from .. import config
from ..util import html_to_text

log = logging.getLogger(__name__)
URL = "https://remotive.com/api/remote-jobs"


def fetch():
    out = []
    for cat in config.REMOTIVE_CATEGORIES:
        try:
            r = requests.get(URL, params={"category": cat}, timeout=45,
                             headers={"User-Agent": "job-radar/1.0 (personal job alert)"})
            r.raise_for_status()
            jobs = r.json().get("jobs") or []
        except (requests.RequestException, ValueError) as e:
            log.warning("Remotive %s failed: %s", cat, e)
            continue
        for raw in jobs:
            out.append({
                "id": f"remotive:{raw.get('id')}",
                "source": "Remotive",
                "title": raw.get("title", ""),
                "company": raw.get("company_name", ""),
                "location": raw.get("candidate_required_location", "") or "Remote",
                "lat": None, "lon": None,
                "url": raw.get("url", ""),
                "posted": (raw.get("publication_date") or "")[:10],
                "description": html_to_text(raw.get("description", "")),
                "remote_hint": True,
                "remote_scope": raw.get("candidate_required_location", ""),
                "tab": "career",
            })
    log.info("Remotive: %d", len(out))
    return out
