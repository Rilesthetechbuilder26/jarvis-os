# Ring colour server (Jarvis OS, Update 4)
#
# Status: WRITTEN, UNTESTED on a Dot.
#
# Endpoints (JSON):
#   GET  /ring/health   -> {"ok": true, ...}
#   GET  /ring          -> current colour + presets
#   POST /ring          {"preset": "pinna-blue"}
#                       {"rgb": [255, 77, 0]}   (each 0..255)
#                       {"hex": "#ff4d00"}
#
# Binding and safety:
#   Default is localhost only (127.0.0.1:8768), like the game and
#   movies servers. The phone app cannot reach localhost on the Dot,
#   so for phone control Riley sets "host": "0.0.0.0" AND a long
#   random "token" in /var/lib/jarvis/ring.json on the Dot (mode
#   600, example config/ring-example.json). When a token is set,
#   POST /ring requires header X-Jarvis-Token with that token; the
#   phone app stores it once after Riley pastes it. Never put the
#   token in this repo, and never enable LAN binding without one:
#   the server refuses to start on a non-localhost host with no
#   token. GET stays readable on the LAN so the app can show the
#   current colour; it reveals nothing but the colour and presets.
#
# The colour itself is persisted by ring.py to the same file;
# patched pinnad reads it and recolours the main ring states.
# Mute/error stay red. See docs/LED-RING.md.

"""Ring colour tool server. Standard library only."""

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import ring

PORT = int(os.environ.get("JARVIS_RING_PORT", "8768"))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        # The phone app is a web page on another origin; colour
        # reads/writes still need the token for POST (see above).
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Jarvis-Token")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > 4096:
            raise ValueError("That request is too big, sir.")
        return json.loads(self.rfile.read(length) or b"{}")

    def do_OPTIONS(self):
        self._send(200, {"ok": True})

    def do_GET(self):
        if self.path == "/ring/health":
            state = ring.public_state()
            state["message"] = "Ring colour ready, sir."
            self._send(200, state)
        elif self.path == "/ring":
            self._send(200, ring.public_state())
        else:
            self._send(404, {"ok": False, "message": "Unknown path, sir."})

    def do_POST(self):
        try:
            if self.path != "/ring":
                self._send(404, {"ok": False, "message": "Unknown path, sir."})
                return
            token = ring.load_service_config()["token"]
            if token and self.headers.get("X-Jarvis-Token") != token:
                self._send(401, {
                    "ok": False,
                    "message": "Wrong or missing ring token, sir.",
                })
                return
            rgb = ring.choose(self._body())
            saved = ring.save_colour(rgb)
            state = ring.public_state(saved)
            state["message"] = "Ring colour set to %s, sir." % state["preset"]
            self._send(200, state)
        except Exception as e:  # plain message for the app to show
            self._send(400, {"ok": False, "message": str(e)})


def main():
    config = ring.load_service_config()
    host = config["host"]
    if host not in ("127.0.0.1", "localhost", "::1") and not config["token"]:
        print(
            "jarvis-ring: refusing LAN binding without a token in %s"
            % ring.CONFIG_PATH,
            file=sys.stderr,
            flush=True,
        )
        return 1
    server = ThreadingHTTPServer((host, PORT), Handler)
    print("jarvis-ring listening on %s:%d" % (host, PORT), flush=True)
    server.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
