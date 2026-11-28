"""Run with:  python -m pytest -q   (or python tests/test_classify.py)"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from job_radar import classify as c  # noqa: E402


def job(**kw):
    base = {"id": kw.get("title", "x"), "source": "Arbeitsagentur", "company": "ACME", "location": "Essen",
            "lat": 51.4556, "lon": 7.0116, "url": "u", "posted": "2026-11-27", "description": "", "tab": "career"}
    base.update(kw)
    return base


def test_german_status():
    assert c.german_status("ASO Manager", "Fluent German and English required.") == "required"
    assert c.german_status("ASO Manager", "You will work with our team. German is a plus, but not required.") == "basic_ok"
    assert c.german_status("ASO Manager", "You will own the app store listing and work with the team on experiments for our apps.") == "english"
    assert c.german_status("Aushilfe", "Wir suchen dich für unser Team. Sehr gute Deutschkenntnisse in Wort und Schrift.") == "required"
    assert c.german_status("Aushilfe", "Wir suchen dich für die Unterstützung unseres Teams und die Pflege der Regale in der Filiale.") == "unclear"
    assert c.german_status("Aushilfe", "Deutschkenntnisse sind von Vorteil, aber nicht zwingend.") == "basic_ok"


def test_minijob_flags():
    kept = c.classify([
        job(title="Auslieferungsfahrer (m/w/d) Minijob", tab="minijob"),
        job(title="Fahrradkurier Minijob", tab="minijob", description="Mit dem Rad durch die Stadt."),
        job(title="Aushilfe Tankstelle", tab="minijob", description="Nachtschicht von 22 Uhr bis 6 Uhr"),
        job(title="Aushilfe Lager", tab="minijob", description="Führerschein Klasse B wünschenswert"),
        job(title="Regalauffüller", tab="minijob", description="Vormittags 8-12 Uhr"),
    ])
    flags = {j["title"]: (j["needs_license"], j["night"]) for j in kept}
    assert flags["Auslieferungsfahrer (m/w/d) Minijob"] == (True, False)
    assert flags["Fahrradkurier Minijob"] == (False, False)
    assert flags["Aushilfe Tankstelle"] == (False, True)
    assert flags["Aushilfe Lager"] == (True, False)
    assert flags["Regalauffüller"] == (False, False)


def test_minijob_radius():
    far = job(title="Minijob Bonn", tab="minijob", lat=50.73, lon=7.10)
    assert c.classify([far]) == []


def test_career_rules():
    kept = c.classify([
        job(title="ASO Manager (m/w/d)", description="Hybrid: 2 days per week in the office."),
        job(title="Marketing Assistant"),  # irrelevant fuzzy match -> dropped
        job(title="App Store Optimization Specialist", location="München", lat=48.1, lon=11.5),  # onsite Munich -> dropped
        job(title="App Store Optimization Specialist - Remote", location="München", lat=48.1, lon=11.5, id="m2"),
        job(title="User Acquisition Manager", location="Berlin", lat=52.52, lon=13.4, id="b1"),
        job(title="Growth Marketing Manager", source="Remotive", location="USA only", remote_scope="USA only", id="r1"),
        job(title="Growth Marketing Manager", source="Remotive", location="Europe", remote_scope="Europe", id="r2"),
    ])
    by = {j["id"]: j for j in kept}
    assert by["ASO Manager (m/w/d)"]["work_mode"] == "hybrid" and by["ASO Manager (m/w/d)"]["category"] == "ASO"
    assert "Marketing Assistant" not in by
    assert "App Store Optimization Specialist" not in by
    assert by["m2"]["work_mode"] == "remote"
    assert by["b1"]["berlin_onsite"] is True
    assert "r1" not in by and by["r2"]["region"] == "eu"


def test_easy_kinds_and_qualification():
    kept = c.classify([
        job(title="Rider (m/w/d) Minijob", tab="minijob", description="Liefere Lebensmittel mit unserem E-Bike. Kein Führerschein erforderlich."),
        job(title="Lagerhelfer / Kommissionierer (m/w/d) auf Minijob-Basis", tab="minijob"),
        job(title="Pflegefachkraft (m/w/d) Minijob", tab="minijob", description="Abgeschlossene Ausbildung als Pflegefachkraft."),
        job(title="Steuerfachangestellte Minijob", tab="minijob"),
        job(title="Regalauffüller (m/w/d)", tab="minijob", description="Ersthelfer im Team wäre schön."),
        job(title="Bürokraft Minijob", tab="minijob"),
    ])
    by = {j["title"]: j for j in kept}
    rider = by["Rider (m/w/d) Minijob"]
    assert rider["kind"] == "Bike delivery" and rider["needs_license"] is False and rider["needs_qualification"] is False
    assert by["Lagerhelfer / Kommissionierer (m/w/d) auf Minijob-Basis"]["kind"] == "Warehouse & picking"
    assert by["Pflegefachkraft (m/w/d) Minijob"]["needs_qualification"] is True
    assert by["Steuerfachangestellte Minijob"]["needs_qualification"] is True
    assert by["Regalauffüller (m/w/d)"]["kind"] == "Shelf stocking & retail" and by["Regalauffüller (m/w/d)"]["needs_qualification"] is False
    assert by["Bürokraft Minijob"]["kind"] is None


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
