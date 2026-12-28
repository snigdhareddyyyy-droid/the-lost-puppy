"""Build the browser version into build/web.

    pip install pygbag==0.9.3
    python build_web.py
    python -m http.server -d build/web
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "build" / "web"
TITLE = "The Lost Puppy"

# Small style changes to pygbag's standard page.
STYLE = """<style>
    body { background: #1e2924 !important; overflow: hidden; }
    #infobox { background: #58b460 !important; color: #1e2924 !important;
               border-radius: 14px; font-size: 20px; }
    #status, #progress { visibility: hidden; }
</style>
</head>"""


def main():
    with tempfile.TemporaryDirectory() as folder:
        stage = Path(folder) / "the-lost-puppy"
        skip = shutil.ignore_patterns("__pycache__")
        shutil.copytree(ROOT / "lost_puppy", stage / "lost_puppy", ignore=skip)
        shutil.copytree(ROOT / "assets", stage / "assets")
        shutil.copy(ROOT / "main.py", stage)
        subprocess.run([sys.executable, "-m", "pygbag", "--build", "--title", TITLE,
                        "--can_close", "1",  # no "leave this page?" prompt
                        "--icon", str(ROOT / "assets" / "puppy.png"), str(stage)], check=True)

        page = stage / "build" / "web" / "index.html"
        html = page.read_text(encoding="utf-8")
        for old, new in (
            ("</head>", STYLE),
            ('style.background = "#7f7f7f"', 'style.background = "#1e2924"'),
            ("Ready to start ! Please click/touch page", "Click to play"),
            ("Loading, please wait ...", "Loading The Lost Puppy..."),
        ):
            if old not in html:
                raise SystemExit(f"pygbag's page has changed, could not find: {old}")
            html = html.replace(old, new, 1)
        page.write_text(html, encoding="utf-8")

        shutil.rmtree(OUTPUT, ignore_errors=True)
        shutil.copytree(page.parent, OUTPUT)
    (OUTPUT / ".nojekyll").touch()
    print(f"Ready: {OUTPUT}")


if __name__ == "__main__":
    main()
