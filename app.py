"""Local preview only: python app.py, then open http://127.0.0.1:8000."""

import argparse
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIServer, make_server

from compass7_wsgi import application


class PreviewServer(ThreadingMixIn, WSGIServer):
    daemon_threads = True


def local_server(port):
    return make_server("127.0.0.1", port, application, server_class=PreviewServer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with local_server(args.port) as server:
        print(f"Compass7 ready at http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
