"""Tagging + filtering rules. All heuristics are regex based so they're easy to tweak."""
import re

from . import config
from .util import haversine_km

I = re.IGNORECASE

# ---------------------------------------------------------------- language
_EN_WORDS = set("the and you will with for our are your we this team to of in is be as an on experience about what".split())
_DE_WORDS = set("und die der wir sie für mit das ist ein eine bei von zu auf ihre unser dich du sowie oder werden".split())


def ad_language(text):
    words = re.findall(r"[a-zäöüß]+", (text or "").lower())[:600]
    if len(words) < 8:
        return "?"
    en = sum(w in _EN_WORDS for w in words)
    de = sum(w in _DE_WORDS for w in words)
    if en > de * 1.5:
        return "en"
    if de > en * 1.5:
        return "de"
    return "mixed"


_DE_PLUS = re.compile(
    r"german\W{0,3}(skills\W{0,3})?(is\s+)?(a\s+)?(plus|nice[\s-]to[\s-]have|bonus|advantage|beneficial|not\s+required|not\s+necessary|optional)"
    r"|no\s+german\s+(required|needed|necessary)|without\s+german|german\s+not\s+required"
    r"|keine\s+deutschkenntnisse|deutsch(kenntnisse)?[^.\n]{0,25}?(von\s+vorteil|wünschenswert|nicht\s+(erforderlich|notwendig|zwingend))"
    r"|grundkenntnisse\W{0,15}deutsch|basic\s+german|englisch\s+ausreichend|english\s+(is\s+)?sufficient",
    I,
)
_DE_REQ = re.compile(
    r"(sehr\s+)?gute\s+deutschkenntnisse|deutschkenntnisse\W{0,20}(in\s+wort\s+und\s+schrift|erforderlich|vorausgesetzt|zwingend|notwendig)"
    r"|fließende?s?\s+deutsch|deutsch\W{0,15}(in\s+wort\s+und\s+schrift|fließend|verhandlungssicher|muttersprach|auf\s+(c1|c2|b2))"
    r"|verhandlungssichere?s?\s+deutsch|deutsch\s+als\s+muttersprache|deutsch\s*\(?(c1|c2|b2)"
    r"|fluent\s+(in\s+)?german|german\W{0,5}(c1|c2|b2|native|fluency|is\s+(required|a\s+must|mandatory|essential)|required|mandatory)"
    r"|native\s+(level\s+)?german|business[\s-]fluent\s+german|proficien\w+\s+in\s+german|(excellent|strong|very\s+good)\s+german"
    r"|german\s+and\s+english\s+(skills|proficiency|fluency)|fluent\s+(in\s+)?(both\s+)?german\s+and\s+english|fluency\s+in\s+(both\s+)?german",
    I,
)


def german_status(title, text):
    """english | basic_ok | unclear | required"""
    blob = f"{title}\n{text or ''}"
    if _DE_PLUS.search(blob):
        return "basic_ok"
    if _DE_REQ.search(blob):
        return "required"
    lang = ad_language(blob)
    if lang == "en":
        return "english"
    return "unclear"


# ---------------------------------------------------------------- minijob flags
_LICENSE = re.compile(
    r"führerschein|fuehrerschein|fahrerlaubnis|driver'?s?\s+licen[cs]e|driving\s+licen[cs]e|klasse\s+(b|be|c1|c)\b"
    r"|(?<!rad)(?<!fahr)fahrer(in)?\b|(?<!rad)fahrer(/|\s*\()|auslieferungsfahrer|kraftfahrer|kurierfahrer|pkw[\s-]?fahrer"
    r"|transporterfahrer|lieferfahrer|chauffeur|delivery\s+driver|\bdriver\b|eigener?\s+pkw|eigenes\s+auto|own\s+car",
    I,
)
_NIGHT = re.compile(
    r"nachtschicht|nachtdienst|nachtarbeit|nachtwache|nachtportier|nachts\b|in\s+der\s+nacht|night\s*shift|overnight|night\s+work"
    r"|(ab|von)\s*(21|22|23|0?0)[:.]?\d{0,2}\s*uhr|bis\s*0?[1-5]([:.]\d{2})?\s*uhr|\b(22|23)[:.]00\s*[-–]\s*0?[0-6][:.]00",
    I,
)
# Phrases that say a licence is NOT needed (common in bike-courier ads)
_NO_LICENSE = re.compile(
    r"(kein(en)?|ohne)\s+(pkw-?)?führerschein|führerschein\W{0,20}(nicht|kein)\s+(erforderlich|notwendig|nötig|benötigt|vorausgesetzt)"
    r"|no\s+driver'?s?\s+licen[cs]e|(driver'?s?|driving)\s+licen[cs]e\W{0,20}(not\s+(required|needed|necessary))|without\s+(a\s+)?(driver'?s?|driving)\s+licen",
    I,
)

# Easy-start minijob types (no formal qualification). Order matters: first match wins.
EASY_KINDS = [
    ("Bike delivery", r"fahrradkurier|radkurier|fahrrad\W{0,3}(kurier|bote|lieferant|fahrer)|\brider\b|bike\s*(courier|delivery)|e-?bike"
                      r"|lieferando|\bwolt\b|\bflink\b|uber\s*eats|lieferbote|essens?lieferant|kurier\s*\(?(fahrrad|rad)"),
    ("Warehouse & picking", r"\blager|kommissionier|\bpicker\b|\bpacker\b|verpack|warehouse|versandmitarbeiter|versandhelfer|logistikhelfer"
                            r"|produktionshelfer|lagerist|wareneingang|warenausgang|sortier"),
    ("Shelf stocking & retail", r"regal|warenverräum|verräum|auffüller|aushilfe\s+(im\s+)?(markt|supermarkt|einzelhandel|verkauf|filiale)"
                                r"|kassierer|kassenkraft|verkaufshilfe|verkäufer|inventur|mitarbeiter\s+im\s+markt|\bmarkthelfer"),
    ("Leaflets & newspapers", r"zusteller|prospekt|zeitung|werbemittel|flyer|briefverteil|austräger|post\s*verteil"),
    ("Cleaning", r"reinigung|raumpfleg|gebäudereinig|putzhilfe|unterhaltsreinig|cleaner|cleaning|spülkraft|haushaltshilfe"),
    ("Kitchen & service help", r"küchenhilfe|spülhilfe|kitchen|servicekraft|servicemitarbeiter|kellner|thekenkraft|bedienung|barista|gastronomie\s*aushilfe|aushilfe\s+(gastro|service|küche)"),
    ("Events & promotion", r"promoter|promotion|event\s*(helfer|personal|aushilfe)|veranstaltungshelfer|messehelfer|hostess|garderobe|einlass"),
]
_EASY_RX = [(name, re.compile(rx, I)) for name, rx in EASY_KINDS]

# Signals that a formal qualification / training / licence-type certificate is required
_QUALIFIED = re.compile(
    r"abgeschlossene\w*\s+(berufs)?ausbildung|ausbildung\s+(als|zum|zur)\b|erfolgreich\s+abgeschlossen|studium|hochschulabschluss"
    r"|fachkraft|examiniert|staatlich\s+anerkannt|approbation|meister(in)?\b|qualifikation\s+als|zertifikat|lizenz\b|trainerschein"
    r"|übungsleiter|pflegefach|pflegehelfer|altenpfleg|krankenpfleg|erzieher|sozialpädagog|heilerziehung|medizinische\w*\s+fachangestellt|\bmfa\b"
    r"|zahnmedizin|physiotherap|ergotherap|logopäd|apothek|pharmazeut|steuerfach|buchhalt|bilanz|lohnbuchhalt|rechtsanwalt|notar"
    r"|elektriker|elektroniker|mechatroniker|anlagenmechaniker|tischler|schreiner|maler\s+und|friseur|kosmetiker|koch\b|köchin"
    r"|sachkundenachweis|34a|bewacher|sicherheitsmitarbeiter|staplerschein|gabelstaplerschein|ersthelfer|rettungs|nachhilfe|lehrkraft|dozent"
    r"|mehrjährige\s+(berufs)?erfahrung|berufserfahrung\s+(als|in|im)|einschlägige\s+erfahrung|fundierte\s+kenntnisse"
    r"|degree\s+in|qualified\s+|certified\s+|apprenticeship",
    I,
)


def easy_kind(title, text):
    """Category for easy-start jobs. Title is checked first, then the start of the description."""
    for name, rx in _EASY_RX:
        if rx.search(title or ""):
            return name
    head = (text or "")[:400]
    for name, rx in _EASY_RX:
        if rx.search(head):
            return name
    return None


_MINIJOB = re.compile(r"mini[\s-]?job|minijob|geringfügig|auf\s+(520|538|556|603)\s*(€|euro)|(520|538|556|603)[\s-]*(€|euro)[\s-]*(basis|job)", I)


# ---------------------------------------------------------------- work mode / region
_FULL_REMOTE = re.compile(r"fully\s+remote|100\s*%\s*remote|remote[\s-]first|work\s+from\s+anywhere|ortsunabhängig|komplett\s+remote|vollständig\s+remote|remote\s+only|\(remote\)|-\s*remote\b", I)
_HYBRID = re.compile(r"hybrid|\d\s*(tage?|days?)\s*(pro\s+woche|per\s+week|a\s+week)?\s*(im\s+büro|in\s+(the\s+)?office|vor\s+ort)|teilweise\s+(remote|home\s*-?office|mobil)|mobiles\s+arbeiten|home[\s-]?office", I)
_REMOTE = re.compile(r"\bremote\b", I)
_EU_SCOPE = re.compile(r"germany|deutschland|europe|\beu\b|emea|worldwide|anywhere|global|cet|cest|dach|\buk\b.*europe", I)


def work_mode(job):
    blob = f"{job['title']}\n{job.get('location', '')}\n{(job.get('description') or '')[:4000]}"
    if job["source"] == "Remotive" or _FULL_REMOTE.search(blob):
        return "remote"
    if _HYBRID.search(blob):
        return "hybrid"
    if job.get("remote_hint") or _REMOTE.search(blob):
        return "remote"
    return "onsite"


def region(job):
    loc = (job.get("location") or "").lower()
    if job["source"] == "Remotive":
        return "eu"
    if "berlin" in loc:
        return "berlin"
    if any(c in loc for c in config.NRW_CITIES):
        return "nrw"
    if job.get("distance_km") is not None and job["distance_km"] <= 80:
        return "nrw"
    return "germany"


def category(title):
    for name, spec in sorted(config.CATEGORIES.items(), key=lambda kv: kv[1]["priority"]):
        if re.search(spec["title_regex"], title or "", I):
            return name
    return None


# ---------------------------------------------------------------- main entry
def classify(jobs):
    """Return the list of jobs to keep, each enriched with tags."""
    kept = []
    home = config.HOME
    for j in jobs:
        if j.get("lat") is not None:
            j["distance_km"] = haversine_km(home["lat"], home["lon"], j["lat"], j["lon"])
        else:
            j.setdefault("distance_km", None)
        text = j.get("description") or ""
        blob = f"{j['title']}\n{j.get('profession', '')}\n{text}"

        # decide tab for sources that don't set it
        if j.get("tab") is None:
            jt = " ".join(map(str, j.get("job_types", [])))
            if _MINIJOB.search(blob + " " + jt) and (j["distance_km"] is None or j["distance_km"] <= config.MINIJOB_RADIUS_KM + 5) \
                    and region(j) == "nrw":
                j["tab"] = "minijob"
            elif category(j["title"]):
                j["tab"] = "career"
            else:
                continue

        j["german"] = german_status(j["title"], text)
        j["has_description"] = bool(text.strip())

        if j["tab"] == "minijob":
            if j["distance_km"] is not None and j["distance_km"] > config.MINIJOB_RADIUS_KM + 5:
                continue
            j["needs_license"] = bool(_LICENSE.search(blob)) and not _NO_LICENSE.search(blob)
            j["night"] = bool(_NIGHT.search(blob))
            j["kind"] = easy_kind(f"{j['title']} {j.get('profession', '')}", text)
            # an easy-kind title (e.g. "Lagerhelfer") wins over vague qualification words in the ad
            j["needs_qualification"] = bool(_QUALIFIED.search(blob)) and not (
                j["kind"] and not _QUALIFIED.search(j["title"] or ""))
            kept.append(j)
            continue

        # career tab
        cat = category(j["title"])
        if not cat:
            continue  # fuzzy API match, not actually relevant
        j["category"] = cat
        j["work_mode"] = work_mode(j)
        j["region"] = region(j)
        if j["source"] == "Remotive":
            scope = j.get("remote_scope") or ""
            if scope and not _EU_SCOPE.search(scope):
                continue  # e.g. "USA only"
        if j["work_mode"] != "remote" and j["region"] not in ("nrw", "berlin"):
            continue  # on-site/hybrid somewhere not commutable
        j["berlin_onsite"] = j["region"] == "berlin" and j["work_mode"] != "remote"
        kept.append(j)
    return kept


def dedupe(jobs):
    """Same job often appears in several queries / sources."""
    seen_ids, seen_keys, out = {}, set(), []
    for j in jobs:
        if j["id"] in seen_ids:
            if j.get("remote_hint"):
                seen_ids[j["id"]]["remote_hint"] = True
            continue
        key = (re.sub(r"\W+", "", (j["title"] or "").lower())[:60], re.sub(r"\W+", "", (j["company"] or "").lower())[:30], j.get("tab"))
        if key in seen_keys and key[1]:
            continue
        seen_ids[j["id"]] = j
        seen_keys.add(key)
        out.append(j)
    return out
