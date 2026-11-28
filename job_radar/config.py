"""All tunable settings live here. Edit this file to change searches or filters."""

# Home base for the Minijob search and distance calculation
HOME = {"name": "Gelsenkirchen", "lat": 51.5177, "lon": 7.0857}
MINIJOB_RADIUS_KM = 30

# ---------------------------------------------------------------------------
# ASO / marketing career search
# ---------------------------------------------------------------------------
# Each category: search phrases sent to the APIs + regex used to confirm
# relevance in the job title (APIs do fuzzy matching, so we re-check locally).
CATEGORIES = {
    "ASO": {
        "queries": ["App Store Optimization", "ASO Manager", "App Store Optimisation"],
        "title_regex": r"\bASO\b|app\s*store\s*optimi[sz]|store\s*listing|app\s*store\s*(manager|specialist)",
        "priority": 1,
    },
    "App marketing": {
        "queries": ["App Marketing Manager", "App Marketing"],
        "title_regex": r"\bapp\b.*marketing|marketing.*\bapps?\b|mobile\s*marketing",
        "priority": 2,
    },
    "Mobile growth / UA": {
        "queries": ["User Acquisition Manager", "Mobile Growth Manager", "Growth Marketing Manager"],
        "title_regex": r"user\s*acquisition|\bUA\b|mobile\s*growth|growth\s*(marketing|manager|lead)",
        "priority": 2,
    },
    "CRO / experimentation": {
        "queries": ["Conversion Rate Optimization", "CRO Manager", "Experimentation Manager"],
        "title_regex": r"conversion\s*(rate)?\s*optimi|\bCRO\b|experimentation|a/?b[\s-]*test",
        "priority": 3,
    },
    "Performance marketing": {
        "queries": ["Performance Marketing Manager", "Performance Marketing"],
        "title_regex": r"performance\s*market|paid\s*(social|media|search)|\bSEA\b|online\s*marketing\s*manager",
        "priority": 4,
    },
}

# Where to look for on-site / hybrid career roles (city, radius km)
CAREER_LOCATIONS = [
    ("Düsseldorf", 30),
    ("Köln", 30),
    ("Essen", 30),
    ("Berlin", 20),  # kept only if remote / remote-friendly (see classify.py)
]

# Regions considered "commutable" for hybrid / on-site roles
NRW_CITIES = [
    "düsseldorf", "dusseldorf", "köln", "koln", "cologne", "essen", "gelsenkirchen",
    "bochum", "dortmund", "duisburg", "oberhausen", "mülheim", "mulheim", "bottrop",
    "gladbeck", "herne", "recklinghausen", "neuss", "leverkusen", "ratingen",
    "wuppertal", "hilden", "krefeld", "bonn", "hattingen", "witten", "marl",
    "castrop-rauxel", "dorsten", "herten", "moers", "velbert", "langenfeld",
    "nordrhein-westfalen", "nrw",
]

# Extra Minijob searches so easy-start jobs aren't lost among the hundreds of other minijobs
MINIJOB_EXTRA_QUERIES = [
    "Fahrradkurier", "Rider", "Lieferant Fahrrad", "Lagerhelfer", "Lagermitarbeiter", "Kommissionierer",
    "Picker", "Verpacker", "Regalauffüller", "Warenverräumer", "Zeitungszusteller", "Prospektverteiler",
    "Reinigungskraft", "Küchenhilfe", "Promoter", "Aushilfe",
]

# Remotive (remote-only board): categories to pull
REMOTIVE_CATEGORIES = ["marketing"]

# Job ads older than this are ignored
MAX_AGE_DAYS = 30

# Polite delay between API calls (seconds)
REQUEST_DELAY = 0.4

# Dashboard / alert defaults (user can change these in the dashboard UI too)
DEFAULT_FILTERS = {
    "minijob": {"hide_german_required": True, "hide_needs_license": True, "hide_night": True,
                "hide_needs_qualification": True, "only_easy_kinds": False, "max_age_days": 14},
    "career": {"hide_german_required": True, "hide_berlin_onsite": True, "max_age_days": 30},
}
