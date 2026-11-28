import html
import math
import re

_TAG = re.compile(r"<[^>]+>")
_WS = re.compile(r"[ \t\r\f\v]+")


def html_to_text(s):
    if not s:
        return ""
    s = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</h\d>", "\n", s)
    s = _TAG.sub(" ", s)
    s = html.unescape(s)
    s = _WS.sub(" ", s)
    return re.sub(r"\n\s*\n+", "\n", s).strip()


def haversine_km(lat1, lon1, lat2, lon2):
    if None in (lat1, lon1, lat2, lon2):
        return None
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(a)), 1)


# Rough coordinates for sources that only give a city name
CITY_COORDS = {
    "gelsenkirchen": (51.5177, 7.0857), "essen": (51.4556, 7.0116), "bochum": (51.4818, 7.2162),
    "dortmund": (51.5136, 7.4653), "duisburg": (51.4344, 6.7623), "oberhausen": (51.4963, 6.8638),
    "bottrop": (51.5236, 6.9285), "gladbeck": (51.5713, 6.9849), "herne": (51.5369, 7.2009),
    "recklinghausen": (51.6141, 7.1979), "mülheim": (51.4183, 6.8845), "düsseldorf": (51.2277, 6.7735),
    "dusseldorf": (51.2277, 6.7735), "köln": (50.9375, 6.9603), "cologne": (50.9375, 6.9603),
    "berlin": (52.52, 13.405), "herten": (51.5955, 7.1405), "dorsten": (51.6604, 6.9647),
    "marl": (51.6567, 7.0904), "hattingen": (51.3995, 7.1857), "witten": (51.4436, 7.3526),
}


def city_coords(location):
    loc = (location or "").lower()
    for name, c in CITY_COORDS.items():
        if name in loc:
            return c
    return (None, None)
