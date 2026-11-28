"""Entry point: fetch -> classify -> save -> email.

    python run.py              # full run
    python run.py --no-email   # don't send mail
    python run.py --no-details # skip Arbeitsagentur description lookups (faster, less accurate)
"""
import argparse
import datetime as dt
import logging
import sys
import zoneinfo

from job_radar import classify, emailer, store
from job_radar.sources import adzuna, arbeitnow, ba, remotive


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-email", action="store_true")
    ap.add_argument("--no-details", action="store_true")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    log = logging.getLogger("run")

    now = dt.datetime.now(zoneinfo.ZoneInfo("Europe/Berlin")).replace(microsecond=0).isoformat()
    jobs, failures = [], []
    for name, fn in [("BA minijobs", ba.fetch_minijobs), ("BA career", ba.fetch_career),
                     ("Arbeitnow", arbeitnow.fetch), ("Remotive", remotive.fetch), ("Adzuna", adzuna.fetch)]:
        try:
            got = fn()
            jobs += got
            if not got and name.startswith("BA"):
                failures.append(name)
        except Exception as e:  # one broken source must not kill the run
            log.exception("%s crashed: %s", name, e)
            failures.append(name)

    jobs = classify.dedupe(jobs)
    store.apply_cache(jobs, store.load_desc_cache())
    if not args.no_details:
        ba.enrich(jobs, limit=1200)
    kept = classify.classify(jobs)
    log.info("Kept %d of %d jobs (%d minijob, %d career)", len(kept), len(jobs),
             sum(j["tab"] == "minijob" for j in kept), sum(j["tab"] == "career" for j in kept))

    state = store.load_state()
    new, first = store.save(kept, state, now)
    log.info("New since last run: %d", len(new))
    if not args.no_email:
        emailer.send(new, is_first_run=first)

    if "BA minijobs" in failures and "BA career" in failures:
        log.error("Arbeitsagentur returned nothing - the unofficial API may have changed. See README > Troubleshooting.")
        sys.exit(2)


if __name__ == "__main__":
    main()
