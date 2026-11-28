"""Daily e-mail with only the new listings. Uses SMTP (Gmail app password by default)."""
import datetime as dt
import html
import logging
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from . import config

log = logging.getLogger(__name__)
MAX_PER_SECTION = 40

GERMAN_LABEL = {"english": "English ad", "basic_ok": "German optional", "unclear": "German ad, not stated", "required": "German required"}


def _too_old(j, days):
    try:
        return (dt.date.today() - dt.date.fromisoformat(j.get("posted") or "")).days > days
    except ValueError:
        return False


def _visible(j):
    """Apply the same default filters as the dashboard."""
    f = config.DEFAULT_FILTERS
    if _too_old(j, f[j["tab"]].get("max_age_days", 30)):
        return False
    if j["tab"] == "minijob":
        m = f["minijob"]
        if m["hide_german_required"] and j["german"] == "required":
            return False
        if m["hide_needs_license"] and j.get("needs_license"):
            return False
        if m["hide_night"] and j.get("night"):
            return False
        if m.get("hide_needs_qualification") and j.get("needs_qualification"):
            return False
        if m.get("only_easy_kinds") and not j.get("kind"):
            return False
        return True
    c = f["career"]
    if c["hide_german_required"] and j["german"] in ("required", "unclear"):
        return False
    if c["hide_berlin_onsite"] and j.get("berlin_onsite"):
        return False
    return True


def _row(j):
    bits = [j.get("company") or "", j.get("location") or ""]
    if j["tab"] == "minijob" and j.get("distance_km") is not None:
        bits.append(f"{j['distance_km']:.0f} km")
    if j["tab"] == "career":
        bits = [j.get("category", ""), j.get("work_mode", "").capitalize()] + bits
    elif j.get("kind"):
        bits = [j["kind"]] + bits
    bits.append(GERMAN_LABEL.get(j["german"], ""))
    meta = " · ".join(html.escape(b) for b in bits if b)
    return (f'<li style="margin:0 0 10px"><a href="{html.escape(j["url"])}" style="font-weight:600;color:#0b57d0">'
            f'{html.escape(j["title"])}</a><br><span style="color:#555;font-size:13px">{meta} · {html.escape(j["source"])}</span></li>')


def _section(title, jobs):
    if not jobs:
        return f"<h3>{title}</h3><p style='color:#777'>Nothing new today.</p>"
    more = len(jobs) - MAX_PER_SECTION
    items = "".join(_row(j) for j in jobs[:MAX_PER_SECTION])
    tail = f"<p>…and {more} more on the dashboard.</p>" if more > 0 else ""
    return f"<h3>{title} ({len(jobs)} new)</h3><ul style='padding-left:18px'>{items}</ul>{tail}"


def send(new_jobs, is_first_run=False):
    user, pw, to = os.getenv("SMTP_USER"), os.getenv("SMTP_PASS"), os.getenv("ALERT_TO")
    if not (user and pw and to):
        log.info("Email: skipped (SMTP_USER / SMTP_PASS / ALERT_TO not set)")
        return False
    visible = [j for j in new_jobs if _visible(j)]
    if not visible:
        log.info("Email: no new visible jobs, not sending")
        return False

    career = sorted([j for j in visible if j["tab"] == "career"], key=lambda j: j.get("posted") or "", reverse=True)
    career.sort(key=lambda j: config.CATEGORIES[j["category"]]["priority"])  # stable: ASO first, newest within
    mini = sorted([j for j in visible if j["tab"] == "minijob"], key=lambda j: (j.get("kind") is None, j.get("distance_km") or 99))
    dash = os.getenv("DASHBOARD_URL", "")
    intro = ("Your job radar is set up. Here's everything it found on the first run." if is_first_run
             else "New listings since yesterday.")
    body = (f"<div style='font-family:-apple-system,Segoe UI,Arial,sans-serif;max-width:680px'>"
            f"<p>{intro}" + (f" <a href='{dash}'>Open dashboard</a>" if dash else "") + "</p>"
            + _section("ASO &amp; marketing roles", career)
            + _section(f"Minijobs within {config.MINIJOB_RADIUS_KM} km of {config.HOME['name']}", mini)
            + "</div>")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"Job radar: {len(career)} career, {len(mini)} minijob new"
    msg["From"], msg["To"] = user, to
    msg.attach(MIMEText(body, "html", "utf-8"))
    host, port = os.getenv("SMTP_HOST", "smtp.gmail.com"), int(os.getenv("SMTP_PORT", "465"))
    with smtplib.SMTP_SSL(host, port, timeout=60) as s:
        s.login(user, pw)
        s.sendmail(user, [a.strip() for a in to.split(",")], msg.as_string())
    log.info("Email sent to %s (%d jobs)", to, len(visible))
    return True
