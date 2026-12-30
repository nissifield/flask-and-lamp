"""Blank project worksheets only. Never read a planner, profile or request parameters."""
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SHEETS = {
    "family-pack": ("docs/educator-demo.html",),
    "subject": ("docs/victoria-plan.html",),
    "review": ("docs/evidence-review.html",),
    "areas": ("docs/state-review.html",),
    "week": ("portal/planning.html", "portal/home.css", "portal/planning.css", "portal/planning.js"),
}


def available():
    return [name for name, files in SHEETS.items() if all((ROOT / f).is_file() for f in files)]


def family_week(html, home, planning, script):
    # Use the classroom's existing form and preview, without its navigation or network assets.
    start = html.index("<h2>Prepare a planning sheet</h2>")
    end = html.index("</main>", start)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Family week · Flask and Lamp</title>
<style>{home}\n{planning}</style></head>
<body><main><div class="online"><h1>Plan my week</h1>
{html[start:end]}</main>
<script>
const preset = location.hash.slice(1);
if (['sg', 'ph'].includes(preset)) document.getElementById('model').value = preset;
</script>
<script>{script}</script></body></html>"""


def blank(name):
    files = [(ROOT / f).read_text(encoding="utf-8") for f in SHEETS[name]]
    html = family_week(*files) if name == "week" else files[0]
    # Pin only the worksheet's scripts. Sandbox it on an opaque origin so even
    # though this is a loopback URL it cannot read or edit the parent document.
    hashes = []
    for script in re.findall(r"<script>(.*?)</script>", html, re.DOTALL):
        digest = b64encode(sha256(script.encode()).digest()).decode()
        hashes.append(f"'sha256-{digest}'")
    policy = ("sandbox allow-scripts allow-modals allow-downloads allow-popups allow-popups-to-escape-sandbox; "
              "default-src 'none'; base-uri 'none'; object-src 'none'; frame-ancestors 'self'; "
              "form-action 'none'; connect-src 'none'; img-src blob: data:; style-src 'unsafe-inline'; "
              "script-src " + " ".join(hashes))
    return html.encode(), policy
