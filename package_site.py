"""Build a hosting archive containing only the Grade 11 IB web app."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
from timetable import DATA_FILES

ROOT = Path(__file__).resolve().parent
FILES = ("compass7_wsgi.py", "timetable.py", *DATA_FILES,
         "web/index.html", "web/app.js", "web/week.js", "web/styles.css", "web/compass.png")

if __name__ == "__main__":
    output = ROOT / "Compass7-site.zip"
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for name in FILES:
            archive.write(ROOT / name, name)
    print(output)
