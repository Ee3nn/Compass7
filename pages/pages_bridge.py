"""Adapt browser worker messages to exactly the same application as WSGI hosting."""

import base64
import io
import json

from compass7_wsgi import application


def respond(path, payload):
    if not path.startswith("/api/"):
        raise ValueError("Unknown timetable request")
    data = payload.encode("utf-8")
    response = {}

    def start_response(status, headers):
        response.update(status=int(status.split()[0]), mime=dict(headers)["Content-Type"])

    body = application({
        "REQUEST_METHOD": "POST", "PATH_INFO": path, "CONTENT_LENGTH": str(len(data)),
        "CONTENT_TYPE": "application/json", "wsgi.input": io.BytesIO(data),
    }, start_response)
    response["base64"] = base64.b64encode(b"".join(body)).decode("ascii")
    return json.dumps(response)
