"""The India Air Quality Atlas as a real web server (Flask app served by Waitress).

Run on this laptop:
    .venv\\Scripts\\python.exe website\\server.py            -> http://localhost:8000
On a host (Render etc.):
    waitress-serve --listen=0.0.0.0:$PORT server:app

Pages:  /  (dashboard)   /how-it-works.html   /versions.html
API (JSON, read-only):
    /api/health                         is the server up, when the data was built
    /api/summary                        headline numbers (data size, cleaning, worst/cleanest city, speed test)
    /api/cities                         every city with a forecast, with its forecast scorecard
    /api/forecast/<city>?days=30        day-by-day: actual, forecast, "same as yesterday", 90% range, Poor-day warning
    /api/stations?city=<city>           monitors with their long-run pollutant averages
    /api/latest/<city>                  the latest data: today's forecast, the chance of a Poor day, the last 24 h of
                                        readings, and the daily forecasts since 22 Sep 2026 (src/latest_v10.py)
"""
import datetime as dt
import json
import os
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_from_directory

SITE = Path(__file__).resolve().parent / "docs"
DATA = json.loads((SITE / "dashboard_data.json").read_text(encoding="utf-8"))
FV = json.loads((SITE / "forecast_view.json").read_text(encoding="utf-8"))
START = dt.date.fromisoformat(FV["start"])
FIELDS = {"a": "actual", "f": "forecast", "b": "same_as_yesterday", "lo": "range_low", "hi": "range_high", "w": "poor_day_warning"}
LV_PATH = SITE / "latest_view.json"
LV = json.loads(LV_PATH.read_text(encoding="utf-8")) if LV_PATH.exists() else None

app = Flask(__name__, static_folder=None)
app.json.sort_keys = False


def find_city(name: str):
    for c in FV["cities"]:
        if c.lower() == name.lower():
            return c
    abort(404, description=f"no forecast for city '{name}'; see /api/cities")


@app.get("/api/health")
def health():
    return {"status": "ok", "data_built": DATA["generated"], "cities_with_forecasts": len(FV["cities"]),
            "stations": len(DATA["stations"])}


@app.get("/api/summary")
def summary():
    cl, eda, bm = DATA["cleaning"], DATA["eda"], DATA["benchmark"]
    return {"raw_readings": cl["raw_rows"], "stations_on_map": len(DATA["stations"]), "cities_ranked": eda["cities_ranked"],
            "worst_city": eda["worst_city"], "cleanest_city": eda["cleanest_city"], "cleaning": cl,
            "speed_test": bm, "forecast": {"issued_at_hour": FV["issue_hour"], "first_day": FV["start"], "days": FV["days"],
                                           "warnings_from": FV["warn_source"], "ranges": FV["ranges"]}}


@app.get("/api/cities")
def cities():
    return {"cities": [{"city": c, "station": v["station"], **v["sum"]} for c, v in sorted(FV["cities"].items())]}


@app.get("/api/forecast/<city>")
def forecast(city):
    c = find_city(city)
    v = FV["cities"][c]
    n = len(v["a"])
    days = request.args.get("days", default=n, type=int)
    days = max(1, min(days or n, n))
    rows = []
    for i in range(n - days, n):
        row = {"date": (START + dt.timedelta(days=i)).isoformat()}
        row.update({out: v[k][i] for k, out in FIELDS.items() if k in v})
        if row.get("poor_day_warning") is not None:
            row["poor_day_warning"] = bool(row["poor_day_warning"])
        rows.append(row)
    return {"city": c, "station": v["station"], "unit": "PM2.5, µg/m³, 24-hour mean", "scorecard": v["sum"], "days": rows}


@app.get("/api/latest/<city>")
def latest(city):
    if LV is None:
        abort(404, description="no latest data on this server")
    c = next((k for k in LV["cities"] if k.lower() == city.lower()), None)
    if c is None:
        abort(404, description=f"no latest forecast for city '{city}' ({len(LV['cities'])} cities have one, e.g. Delhi, Mumbai, Kolkata)")
    v, start = LV["cities"][c], dt.date.fromisoformat(LV["start"])
    rows = []
    for i in range(len(v["f"])):
        if v["f"][i] is None:
            continue
        row = {"date": (start + dt.timedelta(days=i)).isoformat(), **{out: v[k][i] for k, out in FIELDS.items() if k in v}}
        if row.get("poor_day_warning") is not None:
            row["poor_day_warning"] = bool(row["poor_day_warning"])
        rows.append(row)
    nx = v.get("next")
    r24 = LV["readings"]["last24"].get(c)
    return {"city": c, "station": v["station"], "unit": "PM2.5, µg/m³, 24-hour mean", "updated": LV["made"],
            "readings_until": LV["readings"]["last_hour"],
            "today": None if nx is None else {"forecast_made": f"{LV['newest_issue_day']} {LV['issue_hour']:02d}:00",
                                              "forecast": nx["f"], "range_low": nx["lo"], "range_high": nx["hi"],
                                              "chance_of_poor_day": nx["p_poor"], "poor_day_warning": bool(nx["warn"])},
            "last_24_hours": None if r24 is None else {"pm25": r24[0], "stations": r24[1]},
            "scorecard": v["sum"], "days": rows}


@app.get("/api/stations")
def stations():
    city = request.args.get("city")
    st = [s for s in DATA["stations"] if not city or s["c"].lower() == city.lower()]
    keep = ("pm25", "pm10", "no2", "so2", "co", "o3")
    return {"stations": [{"station": s["k"], "city": s["c"], "hours": s["h"], **{k: s.get(k) for k in keep}} for s in st]}


@app.errorhandler(404)
def not_found(e):
    if request.path.startswith("/api/"):
        return jsonify(error=e.description), 404
    return e


@app.get("/")
def home():
    return send_from_directory(SITE, "index.html")


@app.get("/<path:name>")
def files(name):
    if name.startswith("."):
        abort(404)
    return send_from_directory(SITE, name)


@app.after_request
def headers(resp):
    resp.headers.setdefault("Cache-Control", "public, max-age=600")
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


if __name__ == "__main__":
    from waitress import serve
    port = int(os.environ.get("PORT", 8000))
    print(f"India Air Quality Atlas on http://localhost:{port}  (Ctrl+C to stop)", flush=True)
    serve(app, host="0.0.0.0", port=port, threads=8)
