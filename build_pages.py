"""Build a self-contained GitHub Pages site (no server-side Python)."""

import argparse
import base64
import hashlib
import io
from importlib.metadata import distribution
import json
from pathlib import Path
import shutil
import tarfile
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZipFile

from timetable import DATA_FILES, ROOMS, catalog, class_directory

ROOT = Path(__file__).resolve().parent
VERSION = "0.28.3"
TARBALL = f"https://registry.npmjs.org/pyodide/-/pyodide-{VERSION}.tgz"
INTEGRITY = "rtCsyTU55oNGpLzSVuAd55ZvruJDEX8o6keSdWKN9jPeBVSNlynaKFG7eRqkiIgU7i2M6HEgYtm0atCEQX3u4A=="


def build(output, tarball):
    if output.exists() and any(output.iterdir()):
        raise ValueError(f"Refusing to publish a nonempty directory: {output}. Choose a fresh output directory.")
    if base64.b64encode(hashlib.sha512(tarball).digest()).decode() != INTEGRITY:
        raise ValueError("Pyodide runtime failed its pinned integrity check.")
    runtime = output / "runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(tarball), mode="r:gz") as archive:
        for name in ("pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "pyodide-lock.json",
                     "python_stdlib.zip", "README.md", "package.json"):
            (runtime / name).write_bytes(archive.extractfile("package/" + name).read())
    with urlopen(f"https://raw.githubusercontent.com/pyodide/pyodide/{VERSION}/LICENSE", timeout=60) as license_file:
        (runtime / "LICENSE").write_bytes(license_file.read())

    for name in ("app.js", "week.js", "styles.css", "compass.png"):
        shutil.copyfile(ROOT / "web" / name, output / name)
    for name in ("client.js", "worker.js"):
        shutil.copyfile(ROOT / "pages" / name, output / name)
    (output / "classes.json").write_text(json.dumps(class_directory()), encoding="utf-8")
    catalogs = []
    for room in ROOMS:
        filename = f"catalog-11-{room}.json"
        (output / filename).write_text(json.dumps(catalog(room), ensure_ascii=False), encoding="utf-8")
        catalogs.append(filename)
    # Keep the preview scripts and their data on the same browser cache revision.
    scripts = ("app.js", "week.js", "client.js")
    digest = hashlib.sha256()
    for name in (*scripts, "classes.json", *catalogs, "styles.css", "worker.js"):
        digest.update(hashlib.sha256((output / name).read_bytes()).digest())
    revision = digest.hexdigest()[:16]
    html = (ROOT / "web/index.html").read_text(encoding="utf-8")
    html = html.replace("<!-- pages-client -->", f'<script src="./client.js" data-classes="./classes.json?v={revision}" defer></script>')
    for name in scripts:
        html = html.replace(f'src="./{name}"', f'src="./{name}?v={revision}"')
    html = html.replace('href="./styles.css"', f'href="./styles.css?v={revision}"')
    (output / "index.html").write_text(html, encoding="utf-8")
    with ZipFile(output / "engine.zip", "w", ZIP_DEFLATED) as bundle:
        for name in ("timetable.py", "compass7_wsgi.py", *DATA_FILES):
            bundle.write(ROOT / name, name)
        bundle.write(ROOT / "pages/pages_bridge.py", "pages_bridge.py")
        tz = distribution("tzdata")
        for entry in tz.files:
            path = Path(tz.locate_file(entry))
            name = entry.as_posix()
            if name.startswith("tzdata/zoneinfo/") and path.read_bytes().startswith(b"TZif"):
                bundle.write(path, "zones/" + name.removeprefix("tzdata/zoneinfo/"))
            elif ".dist-info/licenses/" in name:
                bundle.write(path, "tzdata-licenses/" + name.split(".dist-info/licenses/", 1)[1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "_site")
    parser.add_argument("--runtime-tarball", type=Path, help="Local copy of the integrity-checked Pyodide package")
    args = parser.parse_args()
    if args.runtime_tarball:
        package = args.runtime_tarball.read_bytes()
    else:
        with urlopen(TARBALL, timeout=120) as download:
            package = download.read()
    build(args.out, package)
    print(f"Static Pages build ready: {args.out}")
