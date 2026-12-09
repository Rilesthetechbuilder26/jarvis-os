# Game downloads server — PRIVATE, Riley only (Private Update G).
#
# Status: WRITTEN, UNTESTED on a Dot. Never in the buyer pack.
#
# Endpoints (JSON, short spoken "message" in every answer):
#   GET  /games/health
#   POST /games/download  {"platform": "steam"|"epic",
#                          "game": "Apex Legends",
#                          "appid": "1172470" (optional),
#                          "app_name": "..." (epic, optional)}
#   POST /games/update    same; "game": "all" = Steam games
#                         flagged as needing an update
#   POST /games/list      {"platform": "steam"|"epic"}
#   POST /games/wake      Wake-on-LAN packet to Riley's PC
#   GET  /games/status    progress (voice + phone app)
#   GET  /games/progress  same payload, phone-app name
#
# Binding and safety: localhost only by default (127.0.0.1:8769),
# like the game/movies servers, for the pinnad tool wiring. For
# Riley's phone app to read progress, set "app_host": "0.0.0.0"
# AND a long random "app_token" in /var/lib/jarvis/games.json
# (mode 600, example config/games-example.json); every endpoint
# except health then needs header X-Jarvis-Token. The server
# refuses LAN binding without an app token. The PC agent token
# is a different secret and is never sent to the phone.

"""Private game downloads tool server. Standard library only."""

import hmac
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import games

PORT = int(os.environ.get("JARVIS_GAMES_PORT", "8769"))


def _app_token():
    try:
        return str(games.load_config().get("app_token") or "")
    except Exception:
        return ""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        # Riley's phone app is a web page on another origin;
        # the app token still guards every real endpoint.
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers",
                         "Content-Type, X-Jarvis-Token")
        self.send_header("Access-Control-Allow-Methods",
                         "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > 8192:
            raise ValueError("That request is too big, sir.")
        return json.loads(self.rfile.read(length) or b"{}")

    def _authed(self):
        token = _app_token()
        if not token:
            return True  # localhost-only binding; see main()
        given = self.headers.get("X-Jarvis-Token") or ""
        return hmac.compare_digest(given, token)

    def do_OPTIONS(self):
        self._send(200, {"ok": True})

    def do_GET(self):
        path = urlparse(self.path).path
        try:
            if path == "/games/health":
                self._send(200, {
                    "ok": True,
                    "message": "Game downloads ready, sir.",
                })
            elif path in ("/games/status", "/games/progress"):
                if not self._authed():
                    self._send(401, {
                        "ok": False,
                        "message": "Wrong games app token, sir."})
                    return
                self._send(200, games.status(games.load_config()))
            else:
                self._send(404, {"ok": False,
                                 "message": "Unknown path, sir."})
        except Exception as e:
            self._send(400, {"ok": False, "message": str(e)})

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            if not self._authed():
                self._send(401, {
                    "ok": False,
                    "message": "Wrong games app token, sir."})
                return
            body = self._body()
            cfg = games.load_config()
            if path == "/games/download":
                self._send(200, games.download(
                    cfg, body.get("platform"), body.get("game"),
                    body.get("appid"), body.get("app_name")))
            elif path == "/games/update":
                self._send(200, games.update(
                    cfg, body.get("platform"), body.get("game"),
                    body.get("appid"), body.get("app_name")))
            elif path == "/games/list":
                self._send(200, games.list_games(
                    cfg, body.get("platform")))
            elif path == "/games/wake":
                self._send(200, games.wake(cfg))
            else:
                self._send(404, {"ok": False,
                                 "message": "Unknown path, sir."})
        except Exception as e:  # plain message for Jarvis to speak
            self._send(400, {"ok": False, "message": str(e)})


def main():
    try:
        cfg = games.load_config()
        host = str(cfg.get("app_host") or "127.0.0.1")
        token = str(cfg.get("app_token") or "")
    except Exception:
        # No config yet: still serve localhost health so the
        # service stays up and answers plainly when asked.
        host, token = "127.0.0.1", ""
    if host not in ("127.0.0.1", "localhost", "::1") and \
            (len(token) < 16 or "REPLACE" in token):
        print("jarvis-games: refusing LAN binding without a long "
              "app_token in %s" % games.CONFIG_PATH,
              file=sys.stderr, flush=True)
        return 1
    server = ThreadingHTTPServer((host, PORT), Handler)
    print("jarvis-games listening on %s:%d" % (host, PORT),
          flush=True)
    server.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
