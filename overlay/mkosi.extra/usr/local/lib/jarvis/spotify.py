# Spotify control for the music game (Jarvis OS)
#
# Status: WRITTEN, UNTESTED. Written 2026-12-04.
#
# What it does: talks to the Spotify Web API so the music game can
# pick a track, play it on the Dot, play 10 seconds, and pause.
# The Dot is the player because librespot runs on it as a Spotify
# Connect device (docs/SPOTIFY.md). The Web API only tells that
# device what to play — the music itself streams to the Dot.
#
# What it needs (weekend, Riley's account, never in this repo):
#   - Spotify Premium (Riley has it).
#   - An OAuth access token for Riley's Spotify account, with the
#     scopes: user-read-playback-state, user-modify-playback-state,
#     playlist-read-private, user-library-read. The token is made at
#     the weekend in the Spotify developer dashboard, and it expires —
#     a refresh token is needed for a real game, which is a weekend job.
#   - The Dot's device id, from GET /v1/me/player/devices, once
#     librespot is running on it.
#
# Endpoints used (Spotify Web API, documented at
# developer.spotify.com/documentation/web-api):
#   GET  /v1/me/player/devices        list devices, find the Dot
#   GET  /v1/playlists/{id}/tracks    tracks of a named playlist
#   PUT  /v1/me/player/play           play a track on a device
#   PUT  /v1/me/player/pause          pause after the snippet
#
# Nothing here stores a token. Pass it in on each call. If the token
# is missing, every function raises ValueError and says so.

"""Spotify Web API calls for the music game. Standard library only."""

import json
import urllib.request

API = "https://api.spotify.com/v1"


def _call(token, method, path, body=None):
    if not token:
        raise ValueError("No Spotify token. Add one at the weekend — never commit it.")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        API + path, data=data, method=method,
        headers={"Authorization": "Bearer " + token,
                 "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        text = resp.read().decode()
        return json.loads(text) if text else {}


def list_devices(token):
    """Return Spotify's devices. Find the Dot by name in the result."""
    return _call(token, "GET", "/me/player/devices")


def playlist_tracks(token, playlist_id, limit=50):
    """Return (title, artist, uri) triples from a playlist.

    Local files and unavailable tracks are skipped: the game cannot
    play them on the Dot.
    """
    data = _call(token, "GET",
                 "/playlists/%s/tracks?limit=%d" % (playlist_id, limit))
    tracks = []
    for item in data.get("items", []):
        track = item.get("track") or {}
        if not track.get("uri") or track.get("is_local"):
            continue
        artists = ", ".join(a.get("name", "") for a in track.get("artists", []))
        tracks.append((track.get("name", ""), artists, track["uri"]))
    return tracks


def refresh_access_token(client_id, client_secret, refresh_token):
    """Trade a refresh token for a fresh access token.

    Client id/secret and tokens live only on the Dot
    (/var/lib/jarvis/, mode 600), never in this repo or an image.
    Returns the new access token string.
    """
    if not (client_id and client_secret and refresh_token):
        raise ValueError("Spotify login is not set up on the Dot yet.")
    import base64
    import urllib.parse
    body = urllib.parse.urlencode({
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
    }).encode()
    auth = base64.b64encode(
        ("%s:%s" % (client_id, client_secret)).encode()).decode()
    req = urllib.request.Request(
        "https://accounts.spotify.com/api/token", data=body,
        headers={"Authorization": "Basic " + auth,
                 "Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode())["access_token"]


def play_track(token, device_id, track_uri, position_ms=0):
    """Play one track on the Dot, from the start (or a position)."""
    return _call(token, "PUT", "/me/player/play?device_id=" + device_id,
                 {"uris": [track_uri], "position_ms": position_ms})


def pause(token, device_id):
    """Pause playback on the Dot."""
    return _call(token, "PUT", "/me/player/pause?device_id=" + device_id)


def find_device(token, name="JARVIS"):
    """Return the Spotify Connect device id for the Dot, or None."""
    for device in list_devices(token).get("devices", []):
        if device.get("name", "").lower() == name.lower():
            return device.get("id")
    return None


def resume(token, device_id):
    """Resume playback on the Dot ("Hey Jarvis, play Spotify")."""
    return _call(token, "PUT", "/me/player/play?device_id=" + device_id, {})


def search_tracks(token, query, limit=5):
    """Search Spotify; return (title, artist, uri) triples."""
    import urllib.parse
    path = "/search?type=track&limit=%d&q=%s" % (
        limit, urllib.parse.quote(query))
    data = _call(token, "GET", path)
    tracks = []
    for track in (data.get("tracks") or {}).get("items", []):
        if not track.get("uri") or track.get("is_local"):
            continue
        artists = ", ".join(a.get("name", "") for a in track.get("artists", []))
        tracks.append((track.get("name", ""), artists, track["uri"]))
    return tracks
