"""WSGI entry point for Compass7. Importing this module does not open a port."""

from http import HTTPStatus
import json
from pathlib import Path

from timetable import ROOMS, ValidationError, calendar, catalog, class_directory, exportable, generate, spreadsheet

WEB = Path(__file__).resolve().parent / "web"
STATIC = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/week.js": ("week.js", "text/javascript"),
          "/styles.css": ("styles.css", "text/css"), "/compass.png": ("compass.png", "image/png")}
POST_ROUTES = {"/api/generate", "/api/export/png", "/api/export/xlsx", "/api/export/ics"}
CATALOG_ROUTES = {f"/api/catalog/11/{room}": room for room in ROOMS}


def application(environ, start_response):
    def send(status, content, mime, filename=None):
        if mime.startswith("text/") or mime == "application/json":
            mime += "; charset=utf-8"
        headers = [
            ("Content-Type", mime), ("Content-Length", str(len(content))),
            ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
            ("Content-Security-Policy", "default-src 'self'; img-src 'self' blob: data:; style-src 'self'; "
             "script-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"),
        ]
        if filename:
            headers.append(("Content-Disposition", f'attachment; filename="{filename}"'))
        start_response(f"{status} {HTTPStatus(status).phrase}", headers)
        return [content]

    def reply(status, value):
        return send(status, json.dumps(value, ensure_ascii=False).encode("utf-8"), "application/json")

    path = environ["PATH_INFO"]
    method = environ["REQUEST_METHOD"]
    if method == "GET":
        if path == "/api/classes":
            return reply(200, class_directory())
        if path in CATALOG_ROUTES:
            return reply(200, catalog(CATALOG_ROUTES[path]))
        if path == "/api/catalog":
            return reply(200, catalog())
        if path in STATIC:
            name, mime = STATIC[path]
            return send(200, (WEB / name).read_bytes(), mime)
    if method != "POST" or path not in POST_ROUTES:
        return reply(404, {"error": "Not found."})

    try:
        length = int(environ.get("CONTENT_LENGTH") or "0")
        if not 0 < length <= 16384:
            raise ValidationError("Request must contain 1-16384 bytes of JSON.")
        if environ.get("CONTENT_TYPE", "").split(";")[0] != "application/json":
            raise ValidationError("Send requests as application/json.")
        payload = json.loads(environ["wsgi.input"].read(length))
        if not isinstance(payload, dict):
            raise ValidationError("Request must be a JSON object.")
        result = generate(payload.get("selections"), payload.get("tokSelections"),
                          payload.get("grade"), payload.get("class"))
        if path == "/api/generate":
            return reply(200, result)
        if path == "/api/export/png":
            exportable(result)
            return reply(200, result)
        if path == "/api/export/xlsx":
            return send(200, spreadsheet(result, payload.get("colors")),
                        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        f"Compass7-IB11-{result['class']}.xlsx")
        return send(200, calendar(result, payload.get("calendar")), "text/calendar", f"Compass7-IB11-{result['class']}.ics")
    except ValueError as error:
        return reply(400, {"error": str(error)})
