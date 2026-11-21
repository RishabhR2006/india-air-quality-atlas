"""Build the stand-alone website from docs_src/ (the same pages that were published on claude.ai).

    .venv\\Scripts\\python.exe website\\build_site.py

Writes website/docs/ (GitHub Pages serves this folder; server.py serves it too):
    index.html           the interactive dashboard
    how-it-works.html    "how the model works"
    versions.html        "every version compared"
    dashboard_data.json, forecast_view.json, latest_view.json (the "Latest" section), img/*.png

What changes from docs_src: each page gets a proper <!doctype html> head (claude.ai added one when publishing),
links between the pages point to this site instead of claude.ai, and the dashboard footer links to the other two pages.
Re-run it whenever the dashboard data or pages are rebuilt.
"""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs_src"
OUT = Path(__file__).resolve().parent / "docs"

PAGES = {  # source -> published name
    SRC / "dashboard" / "index.html": "index.html",
    SRC / "air_model_explained.html": "how-it-works.html",
    SRC / "air_model_versions.html": "versions.html",
}
LINKS = {  # old claude.ai links -> pages on this site
    "https://claude.ai/artifact/Y2YMBwuFJEB6yk6nQsJRPK": "index.html",
    "https://claude.ai/artifact/7dNP7zLCXNL1kohvQMRGLh": "versions.html",
    "https://claude.ai/artifact/VWAT18pWpk9uU9G2Rou32t": "how-it-works.html",
}
HEAD = ('<!doctype html>\n<html lang="en">\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n')
NAV = ('    <span><a href="how-it-works.html">How the model works</a> · '
       '<a href="versions.html">Every version compared</a></span>\n')


def page(src: Path) -> str:
    html = src.read_text(encoding="utf-8")
    html = html.replace('<meta charset="utf-8">\n', "", 1)  # HEAD adds it first, inside the first 1024 bytes
    for old, new in LINKS.items():
        html = html.replace(old, new)
    if src.name == "index.html":
        anchor = '    <span id="foot-map"></span>\n'
        assert anchor in html, "dashboard footer changed; update NAV placement"
        html = html.replace(anchor, anchor + NAV, 1)
    assert "claude.ai/artifact" not in html, f"{src.name}: a claude.ai link is left"
    return HEAD + html


def main():
    OUT.mkdir(exist_ok=True)
    for src, name in PAGES.items():
        (OUT / name).write_text(page(src), encoding="utf-8", newline="\n")
    for f in ("dashboard_data.json", "forecast_view.json", "latest_view.json"):
        if (SRC / "dashboard" / f).exists() or f != "latest_view.json":   # latest_view.json: src/latest_v10.py (optional)
            shutil.copy2(SRC / "dashboard" / f, OUT / f)
    (OUT / "img").mkdir(exist_ok=True)
    for png in (SRC / "img").glob("*.png"):
        shutil.copy2(png, OUT / "img" / png.name)
    (OUT / ".nojekyll").write_text("", encoding="utf-8")  # GitHub Pages: serve files as they are
    total = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print(f"built {OUT} ({len(list(OUT.rglob('*')))} files, {total / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
