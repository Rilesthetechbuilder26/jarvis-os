#!/usr/bin/env python3
# Jarvis PC agent — PRIVATE, Riley only. Not in the buyer pack.
#
# A tiny standard-library-only agent that runs on Riley's Windows PC
# and lets his Jarvis Dot ask Steam / Epic to download or update
# games, and report progress. A few tens of KB of Python; no pip
# installs. It never sees or stores Steam/Epic passwords: it talks
# to the already-logged-in launchers on the PC through their own
# protocol links, and reads their local manifest files for status.
#
# Endpoints (JSON, header X-Jarvis-Token required on every call):
#   GET  /health
#   POST /download  {"platform": "steam"|"epic", "game": "name",
#                    "appid": "123" (steam, optional),
#                    "app_name": "..." (epic, optional)}
#   POST /update    same body; "game": "all" updates everything
#                   Steam flags as needing an update
#   POST /list      {"platform": "steam"|"epic"}
#   GET  /status    jobs + live manifest progress
#
# Config: pc-agent.json beside this file (copy
# pc-agent.example.json; the real file is gitignored). The agent
# refuses to start without a long random token. LAN only: bind
# stays on the home network, never port-forward this.
#
# Honest limits:
#   * Steam install uses steam://install/<appid>. If the game is
#     not owned, not logged in, or Steam wants a first-time
#     confirm, Steam shows that on the PC screen — the agent
#     cannot click it and does not pretend otherwise.
#   * A game name only resolves if it is already installed, or
#     Riley put name -> appid in the config aliases. There is no
#     store scraping and no credential use. Unknown name = plain
#     error asking for the appid / an alias.
#   * Epic has no silent remote-install API. The agent opens the
#     Epic launcher protocol link; Epic may need a click, a login,
#     or ownership on the PC. Epic progress is estimated from the
#     manifest + folder size and labelled an estimate.
#   * "Update" on Steam triggers steam://validate/<appid>, which
#     makes Steam check, repair and fetch any update. Steam also
#     auto-updates installed games while it runs.

"""Jarvis PC agent. Standard library only."""

import hmac
import json
import os
import re
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

HERE = Path(__file__).resolve().parent
CONFIG_PATH = Path(os.environ.get("JARVIS_PC_AGENT_CONFIG",
                                  HERE / "pc-agent.json"))
JOBS_PATH = Path(os.environ.get("JARVIS_PC_AGENT_JOBS",
                                HERE / "jobs.json"))

# Steam appmanifest StateFlags bits (best-effort decode; Steam does
# not publish this table, so labels are indicative, not gospel).
STATE_FLAGS = [
    (1, "uninstalled"),
    (2, "update required"),
    (4, "fully installed"),
    (8, "encrypted"),
    (16, "locked"),
    (32, "files missing"),
    (64, "running"),
    (128, "files corrupt"),
    (256, "update running"),
    (512, "update paused"),
    (1024, "update started"),
    (2048, "uninstalling"),
    (4096, "backup running"),
]

_lock = threading.Lock()
_jobs = []


# ---------------------------------------------------------------- config

def load_config(path=CONFIG_PATH):
    if not Path(path).is_file():
        raise ValueError(
            "No pc-agent.json yet. Copy pc-agent.example.json to "
            "pc-agent.json and set a long random token.")
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(cfg, dict):
        raise ValueError("pc-agent.json is not right.")
    token = str(cfg.get("token") or "")
    if len(token) < 16 or "REPLACE" in token:
        raise ValueError(
            "Set a long random token in pc-agent.json first "
            "(16+ characters). The agent will not run without one.")
    cfg.setdefault("host", "0.0.0.0")
    cfg.setdefault("port", 8770)
    cfg.setdefault("steam_path", "")
    cfg.setdefault("epic_manifests_dir", "")
    cfg.setdefault("steam_aliases", {})
    cfg.setdefault("epic_aliases", {})
    cfg.setdefault("dry_run", False)
    return cfg


# ---------------------------------------------------------------- jobs

def _load_jobs():
    global _jobs
    try:
        data = json.loads(JOBS_PATH.read_text(encoding="utf-8"))
        if isinstance(data, list):
            _jobs = data[-50:]
    except Exception:
        _jobs = []


def _save_jobs():
    try:
        JOBS_PATH.write_text(json.dumps(_jobs[-50:], indent=1),
                             encoding="utf-8")
    except Exception:
        pass


def record_job(platform, action, game, ident, state, message):
    job = {
        "platform": platform,
        "action": action,
        "game": game,
        "id": str(ident or ""),
        "state": state,
        "message": message,
        "started_at": int(time.time()),
    }
    with _lock:
        _jobs.append(job)
        _save_jobs()
    return job


# ---------------------------------------------------------------- launching

def open_protocol(url, cfg):
    """Open a steam:// or com.epicgames.launcher:// link on the PC."""
    if cfg.get("dry_run"):
        return "dry-run, nothing opened: " + url
    if sys.platform.startswith("win"):
        os.startfile(url)  # noqa: S606 - launcher protocol link
    elif sys.platform == "darwin":
        subprocess.Popen(["open", url])
    else:
        subprocess.Popen(["xdg-open", url])
    return "opened " + url


# ---------------------------------------------------------------- Steam

def steam_root(cfg):
    """Find the Steam install folder. Config wins, then registry,
    then the usual Windows paths. '' if not found."""
    if cfg.get("steam_path"):
        return Path(cfg["steam_path"])
    if sys.platform.startswith("win"):
        try:
            import winreg
            for hive, key in (
                    (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"),
                    (winreg.HKEY_LOCAL_MACHINE,
                     r"SOFTWARE\WOW6432Node\Valve\Steam")):
                try:
                    with winreg.OpenKey(hive, key) as k:
                        for name in ("SteamPath", "InstallPath"):
                            try:
                                val, _ = winreg.QueryValueEx(k, name)
                                if val and Path(val).is_dir():
                                    return Path(val)
                            except OSError:
                                pass
                except OSError:
                    pass
        except Exception:
            pass
        for cand in (r"C:\Program Files (x86)\Steam",
                     r"C:\Program Files\Steam"):
            if Path(cand).is_dir():
                return Path(cand)
    return Path("")


def steam_libraries(cfg):
    """All Steam library folders (steamapps dirs) from
    libraryfolders.vdf, plus the main one."""
    root = steam_root(cfg)
    libs = []
    if str(root):
        libs.append(root / "steamapps")
        vdf = root / "steamapps" / "libraryfolders.vdf"
        if vdf.is_file():
            text = vdf.read_text(encoding="utf-8", errors="ignore")
            for m in re.finditer(r'"path"\s*"([^"]+)"', text):
                p = Path(m.group(1).replace("\\\\", "\\")) / "steamapps"
                if p not in libs:
                    libs.append(p)
    return [p for p in libs if p.is_dir()]


def parse_acf(text):
    """Parse the flat key/value pairs of an appmanifest_*.acf.
    Nested blocks (InstalledDepots etc.) are ignored except that
    their keys may repeat; first occurrence wins, which is the
    top-level AppState block in practice."""
    out = {}
    for m in re.finditer(r'"([^"]+)"\s*"([^"]*)"', text):
        out.setdefault(m.group(1), m.group(2))
    return out


def _int(val):
    try:
        return int(float(val))
    except (TypeError, ValueError):
        return 0


def steam_game_from_acf(path):
    data = parse_acf(Path(path).read_text(encoding="utf-8",
                                          errors="ignore"))
    flags = _int(data.get("StateFlags"))
    to_download = _int(data.get("BytesToDownload"))
    downloaded = _int(data.get("BytesDownloaded"))
    percent = None
    if to_download > 0:
        percent = round(100.0 * downloaded / to_download, 1)
    elif flags & 4 and not flags & 2:
        percent = 100.0
    return {
        "platform": "steam",
        "appid": data.get("appid", ""),
        "game": data.get("name", "Unknown game"),
        "installdir": data.get("installdir", ""),
        "state_flags": flags,
        "states": [label for bit, label in STATE_FLAGS if flags & bit],
        "size_on_disk": _int(data.get("SizeOnDisk")),
        "bytes_to_download": to_download,
        "bytes_downloaded": downloaded,
        "percent": percent,
        "last_updated": _int(data.get("LastUpdated")),
    }


def steam_installed(cfg):
    games = []
    for lib in steam_libraries(cfg):
        for acf in sorted(lib.glob("appmanifest_*.acf")):
            try:
                games.append(steam_game_from_acf(acf))
            except Exception:
                continue
    return games


def resolve_steam(cfg, game, appid):
    """Name/appid -> (appid, display name) or raise plainly."""
    if appid:
        if not str(appid).isdigit():
            raise ValueError("That Steam appid is not a number, sir.")
        return str(appid), game or ("Steam game " + str(appid))
    wanted = (game or "").strip().lower()
    if not wanted:
        raise ValueError("Which Steam game, sir?")
    aliases = {str(k).lower(): str(v)
               for k, v in (cfg.get("steam_aliases") or {}).items()}
    if wanted in aliases:
        return aliases[wanted], game
    for g in steam_installed(cfg):
        if g["game"].lower() == wanted:
            return g["appid"], g["game"]
    for g in steam_installed(cfg):
        if wanted in g["game"].lower():
            return g["appid"], g["game"]
    raise ValueError(
        "I do not know the Steam appid for %s, sir. It is not "
        "installed and has no alias in pc-agent.json. Add "
        "\"%s\": \"<appid>\" to steam_aliases, or tell me the appid."
        % (game, wanted))


def steam_download(cfg, game, appid):
    appid, name = resolve_steam(cfg, game, appid)
    open_protocol("steam://install/" + appid, cfg)
    msg = ("Steam is installing %s on your PC, sir. If Steam asks "
           "anything on screen, it needs a click there." % name)
    record_job("steam", "download", name, appid, "installing", msg)
    return {"ok": True, "platform": "steam", "game": name,
            "appid": appid, "message": msg}


def steam_update(cfg, game, appid):
    if (game or "").strip().lower() == "all" and not appid:
        flagged = [g for g in steam_installed(cfg)
                   if g["state_flags"] & 2]
        if not flagged:
            msg = ("No installed Steam games are flagged as needing "
                   "an update, sir. Steam also updates them itself "
                   "while it runs.")
            record_job("steam", "update", "all", "", "checked", msg)
            return {"ok": True, "platform": "steam", "game": "all",
                    "updated": [], "message": msg}
        for g in flagged:
            open_protocol("steam://validate/" + g["appid"], cfg)
            record_job("steam", "update", g["game"], g["appid"],
                       "updating", "Update check started for %s."
                       % g["game"])
        names = ", ".join(g["game"] for g in flagged[:5])
        msg = ("Steam is checking updates for %d game%s, sir: %s."
               % (len(flagged), "" if len(flagged) == 1 else "s",
                  names))
        return {"ok": True, "platform": "steam", "game": "all",
                "updated": [g["game"] for g in flagged],
                "message": msg}
    appid, name = resolve_steam(cfg, game, appid)
    open_protocol("steam://validate/" + appid, cfg)
    msg = ("Steam is checking %s for updates on your PC, sir."
           % name)
    record_job("steam", "update", name, appid, "updating", msg)
    return {"ok": True, "platform": "steam", "game": name,
            "appid": appid, "message": msg}


# ---------------------------------------------------------------- Epic

def epic_manifests_dir(cfg):
    if cfg.get("epic_manifests_dir"):
        return Path(cfg["epic_manifests_dir"])
    program_data = os.environ.get("ProgramData", r"C:\ProgramData")
    return (Path(program_data) / "Epic" / "EpicGamesLauncher"
            / "Data" / "Manifests")


def epic_installed(cfg):
    games = []
    folder = epic_manifests_dir(cfg)
    if folder.is_dir():
        for item in sorted(folder.glob("*.item")):
            try:
                data = json.loads(item.read_text(encoding="utf-8",
                                                 errors="ignore"))
            except Exception:
                continue
            games.append({
                "platform": "epic",
                "game": data.get("DisplayName") or "Unknown game",
                "app_name": data.get("AppName", ""),
                "catalog_item_id": data.get("CatalogItemId", ""),
                "install_location": data.get("InstallLocation", ""),
                "install_size": _int(data.get("InstallSize")),
                # Epic gives no live progress file the agent can
                # trust; percent stays an estimate or unknown.
                "percent": None,
                "states": ["installed (manifest found)"],
            })
    return games


def resolve_epic(cfg, game, app_name):
    if app_name:
        return str(app_name), game or str(app_name)
    wanted = (game or "").strip().lower()
    if not wanted:
        raise ValueError("Which Epic game, sir?")
    aliases = {str(k).lower(): str(v)
               for k, v in (cfg.get("epic_aliases") or {}).items()}
    if wanted in aliases:
        return aliases[wanted], game
    for g in epic_installed(cfg):
        if g["game"].lower() == wanted or \
                g["app_name"].lower() == wanted:
            return g["app_name"], g["game"]
    for g in epic_installed(cfg):
        if wanted in g["game"].lower():
            return g["app_name"], g["game"]
    raise ValueError(
        "I do not know the Epic app name for %s, sir. It is not "
        "installed and has no alias in pc-agent.json. Add it to "
        "epic_aliases, or install it once in the Epic launcher."
        % game)


def epic_open(cfg, game, app_name, action):
    app_name, name = resolve_epic(cfg, game, app_name)
    url = ("com.epicgames.launcher://apps/%s?action=%s"
           % (app_name, action))
    open_protocol(url, cfg)
    if action == "install":
        msg = ("Epic launcher opened for %s, sir. Epic has no "
               "silent install, so it may need a click, a login, "
               "or ownership on the PC screen." % name)
        state = "launcher-opened-unverified"
    else:
        msg = ("Epic launcher opened for %s, sir, to check for "
               "updates. Epic updates on launch; it may need a "
               "click on the PC screen." % name)
        state = "launcher-opened-unverified"
    record_job("epic", "download" if action == "install"
               else "update", name, app_name, state, msg)
    return {"ok": True, "platform": "epic", "game": name,
            "app_name": app_name, "message": msg}


# ---------------------------------------------------------------- status

def status(cfg):
    steam = steam_installed(cfg)
    epic = epic_installed(cfg)
    with _lock:
        jobs = list(_jobs[-20:])
    # Refresh job percent from live Steam manifests where possible.
    by_appid = {g["appid"]: g for g in steam}
    for job in jobs:
        if job["platform"] == "steam" and job["id"] in by_appid:
            live = by_appid[job["id"]]
            job["percent"] = live["percent"]
            job["states"] = live["states"]
            if live["percent"] == 100.0 and \
                    not live["state_flags"] & (2 | 256 | 512 | 1024):
                job["state"] = "done"
    active = [g for g in steam
              if g["state_flags"] & (2 | 256 | 512 | 1024)
              or (g["percent"] is not None and g["percent"] < 100)]
    if active:
        first = active[0]
        pct = ("%.0f percent" % first["percent"]
               if first["percent"] is not None else "in progress")
        message = "%s is %s on your PC, sir." % (first["game"], pct)
        if len(active) > 1:
            message += " %d games are busy in Steam." % len(active)
    elif jobs:
        message = jobs[-1]["message"]
    else:
        message = "No game downloads are running on your PC, sir."
    return {"ok": True, "message": message, "jobs": jobs,
            "steam_active": active, "steam_installed": steam,
            "epic_installed": epic}


# ---------------------------------------------------------------- HTTP

def make_handler(cfg):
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

        def _authed(self):
            given = self.headers.get("X-Jarvis-Token") or ""
            return hmac.compare_digest(given, str(cfg["token"]))

        def _body(self):
            length = int(self.headers.get("Content-Length") or 0)
            if length > 8192:
                raise ValueError("That request is too big, sir.")
            return json.loads(self.rfile.read(length) or b"{}")

        def do_GET(self):
            path = urlparse(self.path).path
            if not self._authed():
                self._send(401, {"ok": False,
                                 "message": "Wrong PC agent token."})
                return
            try:
                if path == "/health":
                    self._send(200, {
                        "ok": True,
                        "message": "PC agent ready, sir.",
                        "steam_found": bool(steam_libraries(cfg)),
                        "epic_manifests_found":
                            epic_manifests_dir(cfg).is_dir(),
                    })
                elif path == "/status":
                    self._send(200, status(cfg))
                else:
                    self._send(404, {"ok": False,
                                     "message": "Unknown path."})
            except Exception as e:
                self._send(400, {"ok": False, "message": str(e)})

        def do_POST(self):
            path = urlparse(self.path).path
            if not self._authed():
                self._send(401, {"ok": False,
                                 "message": "Wrong PC agent token."})
                return
            try:
                body = self._body()
                platform = str(body.get("platform") or "").lower()
                game = str(body.get("game") or "")
                if path == "/download":
                    if platform == "steam":
                        self._send(200, steam_download(
                            cfg, game, body.get("appid")))
                    elif platform == "epic":
                        self._send(200, epic_open(
                            cfg, game, body.get("app_name"),
                            "install"))
                    else:
                        raise ValueError(
                            "Steam or Epic, sir? Say which one.")
                elif path == "/update":
                    if platform == "steam":
                        self._send(200, steam_update(
                            cfg, game, body.get("appid")))
                    elif platform == "epic":
                        if game.strip().lower() == "all":
                            raise ValueError(
                                "Epic cannot update everything "
                                "silently, sir. Name one Epic game.")
                        self._send(200, epic_open(
                            cfg, game, body.get("app_name"),
                            "launch"))
                    else:
                        raise ValueError(
                            "Steam or Epic, sir? Say which one.")
                elif path == "/list":
                    if platform == "steam":
                        games = steam_installed(cfg)
                    elif platform == "epic":
                        games = epic_installed(cfg)
                    else:
                        raise ValueError(
                            "Steam or Epic, sir? Say which one.")
                    names = ", ".join(g["game"] for g in games[:8])
                    self._send(200, {
                        "ok": True, "platform": platform,
                        "games": games,
                        "message": ("%d %s games installed, sir: %s"
                                    % (len(games), platform, names))
                        if games else
                        "No %s games found on your PC, sir."
                        % platform,
                    })
                else:
                    self._send(404, {"ok": False,
                                     "message": "Unknown path."})
            except Exception as e:
                self._send(400, {"ok": False, "message": str(e)})

    return Handler


def main():
    try:
        cfg = load_config()
    except Exception as e:
        print("jarvis-pc-agent: %s" % e, file=sys.stderr, flush=True)
        return 1
    _load_jobs()
    server = ThreadingHTTPServer((cfg["host"], int(cfg["port"])),
                                 make_handler(cfg))
    print("jarvis-pc-agent listening on %s:%d (LAN only, token "
          "required)" % (cfg["host"], int(cfg["port"])), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
