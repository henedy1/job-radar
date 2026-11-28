"""Keeps state between runs (committed to the repo by the GitHub Action)."""
import datetime as dt
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATE = ROOT / "data" / "state.json"
DESC_CACHE = ROOT / "data" / "desc_cache.json"
OUT = ROOT / "docs" / "jobs.json"


def _load(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return default


def _save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def load_state():
    return _load(STATE, {"first_seen": {}, "runs": 0})


def load_desc_cache():
    return _load(DESC_CACHE, {})


def apply_cache(jobs, cache):
    for j in jobs:
        if not j.get("description") and j["id"] in cache:
            j["description"] = cache[j["id"]]


def save(jobs, state, now):
    """Mark new jobs, write dashboard data + state. Returns list of new jobs."""
    first_seen = state.setdefault("first_seen", {})
    is_first_run = not first_seen
    new = []
    for j in jobs:
        if j["id"] not in first_seen:
            first_seen[j["id"]] = now
            new.append(j)
        j["first_seen"] = first_seen[j["id"]]

    # forget ids not seen for 60 days
    cutoff = (dt.datetime.fromisoformat(now) - dt.timedelta(days=60)).isoformat()
    live = {j["id"] for j in jobs}
    state["first_seen"] = {k: v for k, v in first_seen.items() if k in live or v > cutoff}
    state["runs"] = state.get("runs", 0) + 1
    state["last_run"] = now
    _save(STATE, state)

    # description cache only for Arbeitsagentur (other sources return text every time)
    _save(DESC_CACHE, {j["id"]: j["description"] for j in jobs if j["source"] == "Arbeitsagentur" and j.get("description")})

    public = []
    for j in jobs:
        p = {k: v for k, v in j.items() if k not in ("description", "query", "refnr", "job_types", "tags", "remote_hint")}
        p["snippet"] = (j.get("description") or "")[:280]
        public.append(p)
    _save(OUT, {"generated_at": now, "jobs": public})
    return new, is_first_run
