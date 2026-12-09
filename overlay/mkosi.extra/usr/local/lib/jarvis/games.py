# Game downloads tool — PRIVATE, Riley only (Private Update G).
#
# "Hey Jarvis, download this game" to Riley's PC while he is out,
# progress in his phone app. This is Riley's private feature:
# never in the buyer pack or buyer guide (buyers make their own
# app and their own updates). See docs/PRIVATE-GAME-DOWNLOADS.md.
#
# Status: WRITTEN, UNTESTED on a Dot or Riley's PC.
#
# How it works: the Dot service (games_server.py, localhost 8769)
# forwards download/update/status to the small PC agent
# (pc-agent/jarvis_pc_agent.py) over the home LAN with a token.
# If the PC does not answer and wake is enabled, the Dot sends a
# Wake-on-LAN magic packet first, then waits for the agent.
#
# Honest limits:
#   * Riley's PC is on Wi-Fi, not Ethernet. Wake from fully off
#     over Wi-Fi is unreliable; Ethernet is the reliable way.
#     Wake from sleep may work and needs a test.
#   * Steam/Epic logins live in the launchers on the PC. No
#     passwords, no store scraping, nothing secret in this repo.
#   * Epic has no silent remote install; the PC agent opens the
#     launcher and says so plainly.
#
# Config: /var/lib/jarvis/games.json on the Dot only, mode 600.
# Example with placeholders: config/games-example.json.

"""Private Steam/Epic download tool for the Dot. Stdlib only."""

import json
import os
import re
import socket
import time
import urllib.error
import urllib.request
from pathlib import Path

CONFIG_PATH = Path(os.environ.get("JARVIS_GAMES_CONFIG",
                                  "/var/lib/jarvis/games.json"))


def load_config(path=CONFIG_PATH):
    if not Path(path).is_file():
        raise ValueError(
            "Game downloads are not set up yet, sir. Add "
            "/var/lib/jarvis/games.json on the Dot first.")
    cfg = json.loads(Path(path).read_text())
    if not isinstance(cfg, dict):
        raise ValueError("Games config is not right, sir.")
    cfg.setdefault("pc_host", "")
    cfg.setdefault("pc_port", 8770)
    cfg.setdefault("agent_token", "")
    cfg.setdefault("app_host", "127.0.0.1")
    cfg.setdefault("app_token", "")
    cfg.setdefault("pc_mac", "")
    cfg.setdefault("wol_broadcast", "255.255.255.255")
    cfg.setdefault("wol_port", 9)
    cfg.setdefault("wake_before_download", True)
    cfg.setdefault("wake_wait_seconds", 90)
    return cfg


# ------------------------------------------------------------- Wake-on-LAN

def magic_packet(mac):
    cleaned = re.sub(r"[^0-9A-Fa-f]", "", mac or "")
    if len(cleaned) != 12:
        raise ValueError(
            "The PC MAC address in games.json is not right, sir.")
    raw = bytes.fromhex(cleaned)
    return b"\xff" * 6 + raw * 16


def send_wake(cfg):
    packet = magic_packet(cfg.get("pc_mac"))
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        try:
            sock.setsockopt(socket.SOL_SOCKET,
                            socket.SO_BROADCAST, 1)
        except OSError:
            pass  # unicast test targets do not need it
        sock.sendto(packet, (cfg.get("wol_broadcast")
                             or "255.255.255.255",
                             int(cfg.get("wol_port") or 9)))
    return ("Wake packet sent to your PC, sir. Wi-Fi wake from "
            "fully off is unreliable; Ethernet is the reliable "
            "way, and sleep wake needs a test.")


# ------------------------------------------------------------- PC agent

def _agent(cfg, method, path, body=None, timeout=10):
    host = str(cfg.get("pc_host") or "").strip()
    if not host or "REPLACE" in host:
        raise ValueError(
            "Your PC address is not set in games.json yet, sir.")
    token = str(cfg.get("agent_token") or "")
    if len(token) < 16 or "REPLACE" in token:
        raise ValueError(
            "The PC agent token is not set in games.json yet, sir.")
    url = "http://%s:%d%s" % (host, int(cfg.get("pc_port") or 8770),
                              path)
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        url, data=data, method=method,
        headers={"Content-Type": "application/json",
                 "X-Jarvis-Token": token})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try:
            payload = json.loads(e.read().decode() or "{}")
        except Exception:
            payload = {}
        raise ValueError(payload.get("message")
                         or "Your PC agent said no, sir (%d)."
                         % e.code)
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ConnectionError("pc-unreachable")


def agent_health(cfg, timeout=3):
    try:
        return _agent(cfg, "GET", "/health", timeout=timeout)
    except ConnectionError:
        return None


def ensure_pc_awake(cfg):
    """Health-check the PC agent; wake the PC and wait if needed.
    Returns a note string ('' if it was already awake)."""
    if agent_health(cfg):
        return ""
    if not cfg.get("wake_before_download"):
        raise ValueError(
            "Your PC agent is not answering, sir. Is the PC on "
            "and the agent running?")
    if not cfg.get("pc_mac") or "REPLACE" in str(cfg["pc_mac"]):
        raise ValueError(
            "Your PC is not answering and no MAC address is set "
            "for waking it, sir.")
    send_wake(cfg)
    wait = max(5, int(cfg.get("wake_wait_seconds") or 90))
    deadline = time.time() + wait
    while time.time() < deadline:
        time.sleep(3)
        if agent_health(cfg):
            return "Your PC woke up, sir. "
    raise ValueError(
        "I sent the wake packet but your PC did not answer, sir. "
        "Wi-Fi wake from fully off is unreliable; Ethernet is "
        "the reliable way, or leave the PC asleep instead of off.")


def _with_wake(cfg, call):
    note = ensure_pc_awake(cfg)
    result = call()
    if note and result.get("message"):
        result = dict(result)
        result["message"] = note + result["message"]
    return result


def download(cfg, platform, game, appid=None, app_name=None):
    platform = str(platform or "").lower()
    if platform not in ("steam", "epic"):
        raise ValueError("Steam or Epic, sir? Say which one.")
    if not str(game or "").strip() and not appid and not app_name:
        raise ValueError("Which game, sir?")
    return _with_wake(cfg, lambda: _agent(cfg, "POST", "/download", {
        "platform": platform, "game": game or "",
        "appid": appid, "app_name": app_name}))


def update(cfg, platform, game, appid=None, app_name=None):
    platform = str(platform or "").lower()
    if platform not in ("steam", "epic"):
        raise ValueError("Steam or Epic, sir? Say which one.")
    return _with_wake(cfg, lambda: _agent(cfg, "POST", "/update", {
        "platform": platform, "game": game or "all",
        "appid": appid, "app_name": app_name}))


def list_games(cfg, platform):
    platform = str(platform or "").lower()
    if platform not in ("steam", "epic"):
        raise ValueError("Steam or Epic, sir? Say which one.")
    return _with_wake(cfg, lambda: _agent(cfg, "POST", "/list",
                                          {"platform": platform}))


def status(cfg):
    """Progress for voice + Riley's phone app. Does not wake the
    PC just to ask: if it is off, say so plainly."""
    try:
        return _agent(cfg, "GET", "/status", timeout=5)
    except ConnectionError:
        return {
            "ok": True,
            "pc_awake": False,
            "jobs": [],
            "message": ("Your PC is not answering, sir, so no "
                        "downloads are running that I can see."),
        }


def wake(cfg):
    if agent_health(cfg):
        return {"ok": True,
                "message": "Your PC is already awake, sir."}
    message = send_wake(cfg)
    return {"ok": True, "message": message}
