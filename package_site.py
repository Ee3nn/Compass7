"""Build a hosting archive containing only the IB11.8 web app."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
FILES = ("compass7_wsgi.py", "timetable.py", "data/ib11-8.json",
         "web/index.html", "web/app.js", "web/week.js", "web/styles.css", "web/compass.png")

if __name__ == "__main__":
    output = ROOT / "Compass7-site.zip"
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for name in FILES:
            archive.write(ROOT / name, name)
    print(output)
