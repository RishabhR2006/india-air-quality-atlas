"""Offline copy of the website as a zip: unzip, double-click index.html, done (no server, no install).

The live dashboard loads dashboard_data.json, forecast_view.json and latest_view.json with fetch(), which browsers block
for pages opened from disk. The offline copy puts them into data.js (a plain <script>) and the page reads them from there.
Before zipping, every file is checked for the API keys in the project's .env (when that file exists).

    python make_offline.py <out.zip>        (run from anywhere; reads docs/ next to this file)
"""
import json
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "docs"
ENV = HERE.parent / ".env"
NAME = "India_Air_Quality_Atlas"

HOW_TO_OPEN = """India Air Quality Atlas - offline copy (Team 21 BDA project)

1. Right-click the zip file and choose "Extract All...", then open the extracted folder.
   (Do not open index.html from inside the zip without extracting: the page would not find its data.)
2. Double-click index.html. It opens in the web browser (Chrome or Edge).
3. The links at the bottom of the page open the other two pages:
   how-it-works.html (how the model works) and versions.html (every version compared).

Nothing needs to be installed and no internet is needed. With internet the fonts look nicer;
without it the browser uses its own fonts and every number and chart is the same.

Live version of the same website: https://rishabhr2006.github.io/india-air-quality-atlas/
"""


def build(stage):
    for f in ("how-it-works.html", "versions.html"):
        shutil.copy2(SRC / f, stage / f)
    shutil.copytree(SRC / "img", stage / "img")
    load = lambda f: json.loads((SRC / f).read_text(encoding="utf-8")) if (SRC / f).exists() else None  # noqa: E731
    js = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))  # noqa: E731
    (stage / "data.js").write_text(
        "// All numbers the dashboard shows (the same as dashboard_data.json, forecast_view.json and latest_view.json).\n"
        f"window.ATLAS_DATA = {js(load('dashboard_data.json'))};\n"
        f"window.ATLAS_FV = {js(load('forecast_view.json'))};\n"
        f"window.ATLAS_LV = {js(load('latest_view.json'))};\n",
        encoding="utf-8")
    html = (SRC / "index.html").read_text(encoding="utf-8")
    for old, new in [
        ('fetch("dashboard_data.json").then(r => r.json())', "Promise.resolve(window.ATLAS_DATA)"),
        ('fetch("forecast_view.json").then(r => r.ok ? r.json() : null)', "Promise.resolve(window.ATLAS_FV || null)"),
        ('fetch("latest_view.json").then(r => r.ok ? r.json() : null)', "Promise.resolve(window.ATLAS_LV || null)"),
        ("<script>", '<script src="data.js"></script>\n<script>'),
    ]:
        assert html.count(old) == 1, f"index.html changed, update make_offline.py: {old}"
        html = html.replace(old, new)
    (stage / "index.html").write_text(html, encoding="utf-8")
    (stage / "HOW_TO_OPEN.txt").write_text(HOW_TO_OPEN.replace("\n", "\r\n"), encoding="utf-8", newline="")


def check_keys(stage):
    if not ENV.exists():
        print("no .env next to the project: key check skipped")
        return
    keys = []
    for line in ENV.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            v = line.split("=", 1)[1].strip().strip('"').strip("'")
            if len(v) >= 8:
                keys.append(v.encode())
    for p in stage.rglob("*"):
        if p.is_file():
            b = p.read_bytes()
            assert not any(k in b for k in keys), f"an API key is in {p.name}: not zipping"
    print(f"checked {len(keys)} keys: none present")


def main():
    out = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / NAME
        stage.mkdir()
        build(stage)
        check_keys(stage)
        if out.exists():
            out.unlink()
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted(stage.rglob("*")):
                if p.is_file():
                    z.write(p, Path(NAME) / p.relative_to(stage))
    print("wrote", out, f"{out.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
