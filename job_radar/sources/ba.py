"""Bundesagentur für Arbeit – Jobsuche (public REST endpoint used by arbeitsagentur.de).

Docs (community maintained): https://github.com/bundesAPI/jobsuche-api
The endpoint is unofficial, so field names are read defensively.
"""
import base64
import logging
import time

import requests

from .. import config
from ..util import html_to_text

log = logging.getLogger(__name__)

BASE = "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service"
SEARCH_URLS = [f"{BASE}/pc/v4/jobs", f"{BASE}/pc/v6/jobs", f"{BASE}/pc/v4/app/jobs"]
DETAIL_URLS = [f"{BASE}/pc/v4/jobdetails/{{code}}", f"{BASE}/pc/v3/jobdetails/{{code}}"]
HEADERS = {"X-API-Key": "jobboerse-jobsuche", "User-Agent": "job-radar/1.0 (personal job alert)"}

_session = requests.Session()
_session.headers.update(HEADERS)
_working_search_url = None


def _get(url, params=None):
    r = _session.get(url, params=params, timeout=30)
    time.sleep(config.REQUEST_DELAY)
    return r


def search(was=None, wo=None, umkreis=None, arbeitszeit=None, max_pages=4, size=100):
    """Yield raw BA job dicts for a query, across pages."""
    global _working_search_url
    params = {"angebotsart": 1, "size": size, "veroeffentlichtseit": config.MAX_AGE_DAYS, "pav": "false"}
    if was:
        params["was"] = was
    if wo:
        params["wo"] = wo
    if umkreis:
        params["umkreis"] = umkreis
    if arbeitszeit:
        params["arbeitszeit"] = arbeitszeit

    urls = [_working_search_url] if _working_search_url else SEARCH_URLS
    for page in range(1, max_pages + 1):
        params["page"] = page
        data = None
        for url in urls:
            try:
                r = _get(url, params)
                if r.status_code == 200:
                    data = r.json()
                    _working_search_url = url
                    urls = [url]
                    break
                log.warning("BA %s -> HTTP %s", url, r.status_code)
            except (requests.RequestException, ValueError) as e:
                log.warning("BA %s failed: %s", url, e)
        if not data:
            return
        jobs = data.get("stellenangebote") or []
        yield from jobs
        total = int(data.get("maxErgebnisse") or 0)
        if page * size >= total or not jobs:
            return


def details(refnr):
    """Return description text for a job, or '' if unavailable."""
    code = base64.b64encode(refnr.encode()).decode()
    for tpl in DETAIL_URLS:
        try:
            r = _get(tpl.format(code=code))
            if r.status_code == 200:
                d = r.json()
                desc = d.get("stellenangebotsBeschreibung") or d.get("stellenbeschreibung") or ""
                extras = []
                for key in ("fuehrerscheine", "mobilitaet", "arbeitszeitmodelle", "arbeitszeitSchichtNachtWochenende"):
                    if d.get(key):
                        extras.append(f"{key}: {d[key]}")
                return html_to_text(desc) + ("\n" + "\n".join(map(str, extras)) if extras else "")
        except (requests.RequestException, ValueError) as e:
            log.debug("BA detail %s failed: %s", refnr, e)
    return ""


def normalize(raw, tab, query_meta=None):
    refnr = raw.get("refnr") or raw.get("referenznummer") or raw.get("hashId")
    if not refnr:
        return None
    ort = raw.get("arbeitsort") or {}
    if isinstance(raw.get("arbeitsorte"), list) and raw["arbeitsorte"]:
        ort = raw["arbeitsorte"][0]
    coords = ort.get("koordinaten") or {}
    location = ", ".join(x for x in [ort.get("ort"), ort.get("region")] if x)
    url = raw.get("externeUrl") or f"https://www.arbeitsagentur.de/jobsuche/jobdetail/{refnr}"
    return {
        "id": f"ba:{refnr}",
        "source": "Arbeitsagentur",
        "refnr": refnr,
        "title": raw.get("titel") or raw.get("beruf") or "",
        "profession": raw.get("beruf") or "",
        "company": raw.get("arbeitgeber") or "",
        "location": location or ort.get("plz", ""),
        "lat": coords.get("lat"),
        "lon": coords.get("lon"),
        "url": url,
        "posted": (raw.get("aktuelleVeroeffentlichungsdatum") or raw.get("eintrittsdatum") or "")[:10],
        "description": "",
        "tab": tab,
        "query": query_meta or {},
    }


def fetch_minijobs():
    out = []
    for raw in search(wo=config.HOME["name"], umkreis=config.MINIJOB_RADIUS_KM, arbeitszeit="mj", max_pages=10):
        j = normalize(raw, "minijob", {"arbeitszeit": "mj"})
        if j:
            out.append(j)
    log.info("BA minijobs: %d", len(out))
    return out


def fetch_career():
    out = []
    for cat, spec in config.CATEGORIES.items():
        for q in spec["queries"]:
            # NRW + Berlin
            for city, radius in config.CAREER_LOCATIONS:
                for raw in search(was=q, wo=city, umkreis=radius, max_pages=2):
                    j = normalize(raw, "career", {"was": q, "wo": city, "category": cat})
                    if j:
                        out.append(j)
            # Germany-wide home office
            for raw in search(was=q, arbeitszeit="ho", max_pages=2):
                j = normalize(raw, "career", {"was": q, "arbeitszeit": "ho", "category": cat})
                if j:
                    j["remote_hint"] = True
                    out.append(j)
    log.info("BA career (raw, pre-dedupe): %d", len(out))
    return out


def enrich(jobs, limit=400):
    """Fetch descriptions for BA jobs (needed for language / license / night checks)."""
    n = 0
    for j in jobs:
        if j["source"] != "Arbeitsagentur" or j.get("description"):
            continue
        if n >= limit:
            break
        j["description"] = details(j["refnr"])
        n += 1
    log.info("BA details fetched: %d", n)
