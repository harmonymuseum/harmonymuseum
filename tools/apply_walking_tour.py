"""Write data/walking-tour.js, the copy of the walking-tour stops that the map page loads.

    python3 tools/apply_walking_tour.py

Run after editing data/walking-tour.json. Only what the map page shows is copied: the working
notes in the JSON (sources, name disputes, rulings) stay out of the published file, because
search tools read it and some notes quote the old brochure's out-of-date hours.
data/walking-tour.json itself is not published (_config.yml). tools/check.py fails when the
copy is out of date. Idempotent.
"""
import json, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT)
KEEP = ("number", "name", "nameVariants", "era", "inTown", "needsConfirmation", "address",
        "description", "lat", "lng")          # the fields walkingtour.html reads, plus geo.approximate


def built():
    d = json.load(open("data/walking-tour.json", encoding="utf-8"))
    stops = []
    for s in d["stops"]:
        t = {k: s[k] for k in KEEP if k in s}
        t["geo"] = {"approximate": bool(s.get("geo", {}).get("approximate"))}
        stops.append(t)
    return {"stops": stops}


def text():
    return "window.WALKING_TOUR = " + json.dumps(built(), ensure_ascii=False, indent=1) + ";\n"


if __name__ == "__main__":
    open("data/walking-tour.js", "w", encoding="utf-8", newline="\n").write(text())
    print(f"data/walking-tour.js written ({len(built()['stops'])} stops)")
