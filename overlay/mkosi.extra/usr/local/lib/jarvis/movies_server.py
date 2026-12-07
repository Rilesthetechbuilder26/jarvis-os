# Movies server — cinemas + Movie Library (Jarvis OS, Update 3)
#
# Status: WRITTEN, UNTESTED on a Dot. Localhost only, like the game
# server. The pinnad/Gemini tool wiring that calls this is a PC/Dot
# test step (Pinna MCP/tools in v0.9.0 — verify the exact mechanism
# in the checkout on Riley's PC before relying on it).
#
# Endpoints (JSON, short spoken "message" in every answer):
#   POST /movies/cinema   {"when": "today"|"tomorrow", "query": "..."}
#   POST /movies/library  {"query": "..."}
#   GET  /movies/health
#
# Config/secrets: /var/lib/jarvis/movies.json on the Dot only,
# mode 600. Example: config/movies-example.json. Never in this repo.

"""Movies tool server. Standard library only."""

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import movies

HOST = "127.0.0.1"
PORT = 8767


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(length) or b"{}")

    def do_GET(self):
        if self.path == "/movies/health":
            self._send(200, {"ok": True, "message": "Movies tool ready, sir."})
        else:
            self._send(404, {"ok": False, "message": "Unknown path, sir."})

    def do_POST(self):
        try:
            body = self._body()
            cfg = movies.load_config()
            if self.path == "/movies/cinema":
                when = body.get("when") or "today"
                query = body.get("query") or ""
                rows = movies.fetch_showtimes(cfg, when, query)
                self._send(200, {
                    "ok": True,
                    "message": movies.spoken_showtimes(rows, when, query),
                    "showtimes": rows[:20],
                })
            elif self.path == "/movies/library":
                query = body.get("query") or ""
                found, total = movies.library_movies(cfg, query)
                self._send(200, {
                    "ok": True,
                    "message": movies.spoken_library(found, total, query),
                    "movies": found,
                    "total": total,
                })
            else:
                self._send(404, {"ok": False, "message": "Unknown path, sir."})
        except Exception as e:  # plain message for Jarvis to speak
            self._send(400, {"ok": False, "message": str(e)})


def main():
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print("jarvis-movies listening on %s:%d" % (HOST, PORT), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    sys.exit(main())
