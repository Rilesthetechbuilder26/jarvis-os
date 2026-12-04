# jarvis-clips — MP3 voice clips for fixed Jarvis phrases.
#
# Status: DESIGN + code, untested on a Dot. Written 2026-12-04.
#
# What it is: Jarvis answers new questions with live TTS (ElevenLabs).
# Fixed phrases do not need live TTS — they can play from MP3 files
# stored on the Dot, made with the same legal British male voice.
# That is what Riley asked for: MP3 voice clips for fixed phrases,
# not a replacement for the live voice.
#
# How it works:
#   - MP3 files live in /var/lib/jarvis/clips/ on the Dot (not in the
#     image, and not in this repo — they are made at the weekend with
#     the Jarvis voice, one file per phrase, see clips.toml).
#   - clips.py serves a tiny HTTP server on localhost only
#     (127.0.0.1:8765). POST /play/<clip-id> plays that clip with
#     mpg123. GET /clips lists the clips it knows.
#   - A future step wires it to pinnad: a standalone MCP tool (Pinna
#     has an MCP endpoint and its own tools: timers, weather, radio)
#     that calls this server when the brain wants a fixed phrase.
#     That wiring is NOT done yet — it is a weekend job with Riley,
#     because it touches pinnad's tool list. Until then, the player
#     runs on its own and can be tested by hand with curl.
#
# UNTESTED, and the honest gaps:
#   - mpg123 writes to ALSA by default. The Dot's audio goes through
#     PipeWire (Pinna ADR 0004). Whether mpg123 plays cleanly through
#     PipeWire on the Dot, and whether the wake word still works over
#     it, must be checked on the device. If not, play through
#     PipeWire (pw-play) instead.
#   - The clips do not exist yet. No MP3 is in this repo, and no
#     Fish Audio / MCU clone audio is used. See docs/VOICE.md.
#   - The systemd unit (jarvis-clips.service) is included but not
#     enabled or tested. Enabling is a weekend step.

"""MP3 voice clips player for Jarvis OS. Standard library only."""

import json
import subprocess
import sys
import tomllib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

CLIPS_DIR = Path("/var/lib/jarvis/clips")
CONFIG = Path(__file__).with_name("clips.toml")
HOST = "127.0.0.1"
PORT = 8765


def load_clips(config_path=CONFIG):
    """Read clips.toml. Returns {clip_id: {"file": ..., "text": ...}}."""
    with open(config_path, "rb") as f:
        data = tomllib.load(f)
    clips = {}
    for clip in data.get("clip", []):
        clips[clip["id"]] = {"file": clip["file"], "text": clip.get("text", "")}
    return clips


class ClipPlayer:
    def __init__(self, clips_dir=CLIPS_DIR):
        self.clips_dir = Path(clips_dir)
        self.clips = load_clips()

    def play(self, clip_id):
        """Play one clip. Returns (ok, message)."""
        clip = self.clips.get(clip_id)
        if clip is None:
            return False, "unknown clip: %s" % clip_id
        path = self.clips_dir / clip["file"]
        if not path.is_file():
            return False, "clip file missing: %s" % path
        # mpg123 to the default output. See the header note about
        # PipeWire: if this does not play cleanly on the Dot, use
        # pw-play instead and change this one command.
        result = subprocess.run(
            ["mpg123", "-q", str(path)],
            capture_output=True, text=True, timeout=30,
        )
        if result.returncode != 0:
            return False, "mpg123 failed: %s" % result.stderr.strip()
        return True, "played %s" % clip_id


class Handler(BaseHTTPRequestHandler):
    player = None  # set in main()

    def log_message(self, *args):  # keep the log quiet
        pass

    def _send(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/clips":
            self._send(200, {"clips": sorted(self.player.clips)})
        else:
            self._send(404, {"error": "unknown path"})

    def do_POST(self):
        parts = self.path.strip("/").split("/")
        if len(parts) == 2 and parts[0] == "play":
            ok, message = self.player.play(parts[1])
            self._send(200 if ok else 404, {"ok": ok, "message": message})
        else:
            self._send(404, {"error": "unknown path"})


def main():
    Handler.player = ClipPlayer()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print("jarvis-clips listening on %s:%d, %d clips"
          % (HOST, PORT, len(Handler.player.clips)), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    sys.exit(main())
