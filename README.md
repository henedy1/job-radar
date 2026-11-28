# Job Radar

Daily tracker for two things:

1. **Minijobs** within 30 km of Gelsenkirchen. German-required, driving-licence and night-shift jobs are hidden by default, and each one can be switched back on in the dashboard.
2. **ASO and related marketing roles** (App marketing, Mobile growth / UA, CRO, Performance marketing) that don't need German. Covers remote roles in Germany, EU-remote roles, and hybrid or on-site roles in Düsseldorf, Köln and Essen. Berlin roles are shown only when they're remote, unless you switch Berlin hybrid on.

A GitHub Action runs every morning at about 8:00 Berlin time. It refreshes the dashboard on GitHub Pages and emails you the new listings. If nothing is new, no email is sent.

## Sources

| Source | What it adds | Key needed |
|---|---|---|
| Arbeitsagentur (Jobsuche) | Biggest German job database, Minijob filter, radius search | No (public key built in) |
| Arbeitnow | English-speaking jobs in Germany | No |
| Remotive | EU / worldwide remote marketing roles | No |
| Adzuna | Extra coverage (optional) | Free key from developer.adzuna.com |

## One-time setup

1. **Push this folder to a new GitHub repo** (e.g. `job-radar`).
   ```bash
   cd job-radar
   git init && git add . && git commit -m "Job radar"
   git branch -M main
   git remote add origin https://github.com/<your-username>/job-radar.git
   git push -u origin main
   ```
   (Or use GitHub Desktop: *Add existing repository → Publish*.)

2. **Add secrets** under repo → *Settings → Secrets and variables → Actions → New repository secret*:
   - `SMTP_USER`: the Gmail address that sends the alert
   - `SMTP_PASS`: a Gmail **App Password** (Google Account → Security → 2-Step Verification → App passwords). This is not your normal password.
   - `ALERT_TO`: where to send the alert (comma-separate several addresses)
   - optional: `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`

3. **Turn on the dashboard:** *Settings → Pages → Build and deployment → Deploy from a branch → `main` / `/docs` → Save*. A few minutes later your dashboard is at `https://<your-username>.github.io/job-radar/`.
   Then add that URL under *Settings → Secrets and variables → Actions → **Variables** tab* as `DASHBOARD_URL` so the email links to it.

4. **First run:** *Actions → Daily job radar → Run workflow*. The first run takes about 10–20 minutes, because it reads each Arbeitsagentur ad to check the language, licence and night-shift rules. It emails you everything it found. After that, you only get the new listings.

## Changing what it searches

Everything lives in `job_radar/config.py`: search terms, cities, radius and default filters.
The tagging rules (e.g. what counts as "German required" or "night shift") are the regexes in `job_radar/classify.py`. Tests are in `tests/test_classify.py`.

When you get your driving licence, untick *Hide jobs needing a driving licence* in the dashboard. To include those jobs in the emails as well, set `hide_needs_license` to `False` in `config.py`.

## Run locally (optional)

```bash
pip install -r requirements.txt
python run.py --no-email
cd docs && python -m http.server 8000   # open http://localhost:8000
```

## Troubleshooting

- **The run fails with "Arbeitsagentur returned nothing".** The Arbeitsagentur endpoint is unofficial and changes its version now and then. Check https://github.com/bundesAPI/jobsuche-api for the current URL and API key, then update `SEARCH_URLS` / `HEADERS` in `job_radar/sources/ba.py`.
- **No email arrives.** Check the Action log for `Email:` lines, and make sure the App Password secret is set and 2-Step Verification is on.
- **Too many or too few minijobs marked "German ad, not stated".** Almost every minijob ad is written in German and doesn't mention a language requirement. These are shown but marked amber. Tick *Only English / German-optional ads* to see the strict list.
