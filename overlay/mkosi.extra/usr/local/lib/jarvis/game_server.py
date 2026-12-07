# Music game server — guess the song (Jarvis OS, Update 2)
#
# Status: WRITTEN, UNTESTED on a Dot. Localhost only, like clips.py.
# The brain/tool wiring that calls this from pinnad is a PC/Dot test
# step (Pinna MCP/tools in v0.9.0 — verify the exact mechanism in
# the checkout on Riley's PC before relying on it).
#
# Endpoints (JSON, short spoken "message" in every answer):
#   POST /spotify/play    {"query": "Venom Eminem"} search + play
#   POST /spotify/resume  {}                        resume on Dot
#   POST /spotify/pause   {}                        pause Dot
#   POST /game/start      {"playlist_id": "..."}    shuffled, round 1
#   POST /game/next       {}                        next round snippet
#   POST /game/guess      {"guess": "Venom"}        score a guess
#   GET  /game/score                                current score
#   GET  /game/health
#
# Spotify config: /var/lib/jarvis/spotify.json on the Dot only,
# mode 600: access_token, refresh_token, client_id, client_secret,
# device_id (optional, discovered by name JARVIS). Expired access
# tokens are refreshed and written back to that Dot-only file.
# Never in this repo, never in an image. Snippets pause themselves
# after SNIPPET_SECONDS. This server keeps score so the brain
# cannot mark a wrong answer right.

"""Guess-the-song game server. Standard library only."""

import json
import random
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import game as game_logic
import spotify

TOKEN_FILE = Path("/var/lib/jarvis/spotify.json")
HOST = "127.0.0.1"
PORT = 8766


def load_spotify():
    if not TOKEN_FILE.is_file():
        raise ValueError("Spotify is not set up on the Dot yet, sir.")
    cfg = json.loads(TOKEN_FILE.read_text())
    if cfg.get("refresh_token") and cfg.get("client_id"):
        try:
            cfg["access_token"] = spotify.refresh_access_token(
                cfg["client_id"], cfg.get("client_secret", ""),
                cfg["refresh_token"])
            TOKEN_FILE.write_text(json.dumps(cfg))
        except Exception:
            pass
    if not cfg.get("access_token"):
        raise ValueError("Spotify is not set up on the Dot yet, sir.")
    if not cfg.get("device_id"):
        cfg["device_id"] = spotify.find_device(cfg["access_token"])
    if not cfg.get("device_id"):
        raise ValueError("I cannot see JARVIS in Spotify yet, sir. "
                         "Open Spotify and pick JARVIS once.")
    return cfg


def play_snippet(cfg, uri):
    spotify.play_track(cfg["access_token"], cfg["device_id"], uri)
    timer = threading.Timer(game_logic.SNIPPET_SECONDS,
                            lambda: _quiet_pause(cfg))
    timer.daemon = True
    timer.start()


def _quiet_pause(cfg):
    try:
        spotify.pause(cfg["access_token"], cfg["device_id"])
    except Exception:
        pass


class Handler(BaseHTTPRequestHandler):
    current = None  # game_logic.Game or None
    tracks = []
    cfg = None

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

    def _start_round(self):
        if Handler.current.start_round() is None:
            return {"ok": True, "finished": True,
                    "message": Handler.current.final_score()}
        uri = Handler.tracks[Handler.current.round_number - 1][2]
        play_snippet(Handler.cfg, uri)
        return {"ok": True,
                "message": "Guess the song, Mr Stark - the name, or the singer?",
                "snippet_seconds": game_logic.SNIPPET_SECONDS,
                "round": Handler.current.round_number}

    def do_GET(self):
        if self.path == "/game/health":
            self._send(200, {"ok": True, "message": "Music game ready, sir."})
        elif self.path == "/game/score" and Handler.current:
            self._send(200, {"ok": True,
                             "message": Handler.current.final_score()})
        else:
            self._send(404, {"ok": False, "message": "No game running, sir."})

    def do_POST(self):
        try:
            body = self._body()
            if self.path in ("/spotify/play", "/spotify/resume",
                             "/spotify/pause", "/game/start"):
                Handler.cfg = load_spotify()
            cfg = Handler.cfg
            if self.path == "/spotify/resume":
                spotify.resume(cfg["access_token"], cfg["device_id"])
                self._send(200, {"ok": True, "message": "Playing Spotify, sir."})
            elif self.path == "/spotify/pause":
                spotify.pause(cfg["access_token"], cfg["device_id"])
                self._send(200, {"ok": True, "message": "Paused, sir."})
            elif self.path == "/spotify/play":
                query = (body.get("query") or "").strip()
                if not query:
                    spotify.resume(cfg["access_token"], cfg["device_id"])
                    self._send(200, {"ok": True,
                                     "message": "Playing Spotify, sir."})
                    return
                found = spotify.search_tracks(cfg["access_token"], query)
                if not found:
                    raise ValueError("I could not find that on Spotify, sir.")
                title, artist, uri = found[0]
                spotify.play_track(cfg["access_token"], cfg["device_id"], uri)
                self._send(200, {"ok": True, "message":
                                 "Playing %s by %s, sir." % (title, artist)})
            elif self.path == "/game/start":
                tracks = spotify.playlist_tracks(
                    cfg["access_token"], body["playlist_id"])
                if not tracks:
                    raise ValueError("That playlist has no playable songs, sir.")
                random.shuffle(tracks)
                Handler.tracks = tracks
                Handler.current = game_logic.Game(
                    [(t, a) for t, a, _uri in tracks])
                self._send(200, self._start_round())
            elif self.path == "/game/next" and Handler.current:
                if Handler.cfg is None:
                    Handler.cfg = load_spotify()
                self._send(200, self._start_round())
            elif self.path == "/game/guess" and Handler.current:
                correct, message = Handler.current.guess(body.get("guess", ""))
                finished = (Handler.current.current is None and
                            Handler.current.round_number >=
                            min(game_logic.ROUNDS_PER_GAME,
                                len(Handler.tracks)))
                self._send(200, {"ok": True, "correct": correct,
                                 "message": message,
                                 "score": Handler.current.final_score(),
                                 "finished": finished,
                                 "next": None if finished else "/game/next"})
            else:
                self._send(404, {"ok": False, "message": "Unknown path, sir."})
        except Exception as e:  # plain message for Jarvis to speak
            self._send(400, {"ok": False, "message": str(e)})

def main():
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print("jarvis-game listening on %s:%d" % (HOST, PORT), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    sys.exit(main())
