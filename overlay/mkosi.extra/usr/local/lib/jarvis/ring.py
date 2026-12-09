# Ring colour — presets, validation, persisted config (Jarvis OS, Update 4)
#
# Status: WRITTEN, UNTESTED on a Dot.
#
# The chosen colour lives in /var/lib/jarvis/ring.json on the Dot
# only, so it survives Jarvis Wi-Fi updates and restarts:
#
#   {"preset": "jarvis-orange", "rgb": [255, 77, 0]}
#
# pinnad (patched by scripts/apply-ring-picker.py) reads that file
# and renders the main ring states — listening, thinking (spinning),
# speaking, volume, boot, confirm-recording — in the chosen colour
# (Jarvis orange 255,77,0 by default). Mute and error
# always stay red; timer amber, notification yellow, pairing blue
# and confirm white keep their meanings. See docs/LED-RING.md.
#
# No secrets in this file. The optional LAN token for the phone app
# lives only in the Dot's ring.json (mode 600), never in this repo.

"""Ring colour presets and config. Standard library only."""

import json
import os
import tempfile

CONFIG_PATH = os.environ.get("JARVIS_RING_CONFIG", "/var/lib/jarvis/ring.json")

# Name -> (r, g, b). Jarvis orange is Riley's colour (255, 77, 0,
# matching his PC RGB) and the default.
PRESETS = {
    "jarvis-orange": (255, 77, 0),
    "pinna-blue": (72, 185, 255),
    "cyan": (90, 220, 230),
    "purple": (168, 115, 239),
    "green": (40, 220, 90),
    "pink": (255, 40, 110),
    "gold": (255, 190, 0),
    "white": (255, 255, 255),
}
DEFAULT_PRESET = "jarvis-orange"


def validate_rgb(value):
    """Return (r, g, b) ints 0..255, or raise ValueError plainly."""
    if isinstance(value, str):
        text = value.strip().lstrip("#")
        if len(text) != 6:
            raise ValueError("Colour must be #RRGGBB or [red, green, blue], sir.")
        try:
            value = [int(text[i:i + 2], 16) for i in (0, 2, 4)]
        except ValueError:
            raise ValueError("Colour must be #RRGGBB or [red, green, blue], sir.")
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise ValueError("Colour must be [red, green, blue], sir.")
    rgb = []
    for channel in value:
        if isinstance(channel, bool) or not isinstance(channel, int):
            raise ValueError("Red, green and blue must be whole numbers 0 to 255, sir.")
        if channel < 0 or channel > 255:
            raise ValueError("Red, green and blue must be 0 to 255, sir.")
        rgb.append(channel)
    return tuple(rgb)


def hex_of(rgb):
    return "#%02x%02x%02x" % validate_rgb(list(rgb))


def preset_name_for(rgb):
    rgb = validate_rgb(list(rgb))
    for name, value in PRESETS.items():
        if value == rgb:
            return name
    return "custom"


def default_config():
    return {"preset": DEFAULT_PRESET, "rgb": list(PRESETS[DEFAULT_PRESET])}


def load_config(path=None):
    """Chosen colour from the Dot; Jarvis orange if unset or unreadable."""
    path = path or CONFIG_PATH
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        rgb = validate_rgb(data["rgb"])
    except (OSError, ValueError, KeyError, TypeError):
        return default_config()
    return {"preset": preset_name_for(rgb), "rgb": list(rgb)}


def load_service_config(path=None):
    """Full Dot-only config: colour plus optional LAN token/host.

    The token is returned to the server only; it is never sent back
    to a caller. Example shape: config/ring-example.json.
    """
    path = path or CONFIG_PATH
    config = load_config(path)
    config["host"] = "127.0.0.1"
    config["token"] = ""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data.get("host"), str) and data["host"]:
            config["host"] = data["host"]
        if isinstance(data.get("token"), str):
            config["token"] = data["token"]
    except (OSError, ValueError):
        pass
    return config


def save_colour(rgb, path=None):
    """Persist the chosen colour atomically, keeping host/token."""
    path = path or CONFIG_PATH
    rgb = validate_rgb(list(rgb))
    data = {}
    try:
        with open(path, encoding="utf-8") as f:
            loaded = json.load(f)
        if isinstance(loaded, dict):
            data = loaded
    except (OSError, ValueError):
        data = {}
    data["preset"] = preset_name_for(rgb)
    data["rgb"] = list(rgb)
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".ring-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            f.write("\n")
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return {"preset": data["preset"], "rgb": list(rgb)}


def choose(body):
    """RGB from a request body: {"preset": name} or {"rgb": [...]} / {"hex": "#rrggbb"}."""
    if not isinstance(body, dict):
        raise ValueError("Send a preset name or a colour, sir.")
    if body.get("preset"):
        name = str(body["preset"]).strip().lower()
        if name not in PRESETS:
            raise ValueError(
                "Unknown preset, sir. Choose: " + ", ".join(sorted(PRESETS)) + "."
            )
        return PRESETS[name]
    if body.get("rgb") is not None:
        return validate_rgb(body["rgb"])
    if body.get("hex"):
        return validate_rgb(body["hex"])
    raise ValueError("Send a preset name or a colour, sir.")


def public_state(config=None):
    config = config or load_config()
    rgb = validate_rgb(config["rgb"])
    return {
        "ok": True,
        "preset": preset_name_for(rgb),
        "rgb": list(rgb),
        "hex": hex_of(rgb),
        "presets": [
            {"name": name, "rgb": list(value), "hex": hex_of(value)}
            for name, value in PRESETS.items()
        ],
        "message": "Ring colour is %s, sir." % preset_name_for(rgb),
    }
