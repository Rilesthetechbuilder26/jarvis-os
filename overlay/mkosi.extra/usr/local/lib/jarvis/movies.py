# Movies tool — cinemas + Riley's Movie Library (Jarvis OS, Update 3)
#
# Status: WRITTEN, UNTESTED on a Dot. Standard library only.
#
# Cinema showtimes: API Cinéma (https://api-cinema.com/en/guides/
# cinema-showtimes-api-australia). Australian chains offer no open
# API; API Cinéma aggregates Hoyts / Event Cinemas / Palace session
# times with booking links. Free plan: 100 requests/week for trials
# and non-commercial projects, so answers are cached on the Dot for
# 6 hours. The API key lives only in /var/lib/jarvis/movies.json on
# the Dot (mode 600), never in this repo or an image.
#
# Movie Library: Riley's library is a Muse space (slug
# movie-library) with published actions listmovies (search, shelf,
# genre, watched, sort, limit/offset) and getlibrarymeta (counts,
# genres, collections). Those actions run through Muse; there is
# no public Dot-accessible endpoint or token today. So this tool
# supports two honest routes, configured on the Dot:
#   1. library_endpoint + library_token: a future HTTPS bridge that
#      accepts {"action": "listmovies", "args": {...}} and returns
#      the action result. Do not invent a URL; set it only when a
#      real bridge exists.
#   2. library_file: a JSON export on the Dot
#      (/var/lib/jarvis/library.json) shaped like
#      {"movies": [{"title": ..., "year": ..., "genre": ...,
#      "watched": false}, ...]} — search works offline.
# No pirated sources, no cineby clone: cinemas and Riley's own
# library only.
#
# Config: /var/lib/jarvis/movies.json on the Dot only. Example with
# placeholders: config/movies-example.json in this repo. Town and
# cinema are configurable; nothing assumes Riley's town.

"""Cinema showtimes + Movie Library search. Standard library only."""

import datetime
import hashlib
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

CONFIG_FILE = Path("/var/lib/jarvis/movies.json")
CACHE_DIR = Path("/var/lib/jarvis/cache")
CINEMA_API = "https://api.api-cinema.com/v1"
CACHE_SECONDS = 6 * 3600


def load_config(path=CONFIG_FILE):
    if not Path(path).is_file():
        raise ValueError(
            "Movies are not set up on the Dot yet, sir. "
            "Add /var/lib/jarvis/movies.json first.")
    cfg = json.loads(Path(path).read_text())
    if not isinstance(cfg, dict):
        raise ValueError("Movies config is not right, sir.")
    return cfg


def _get_json(url, headers=None, timeout=15):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode() or "{}")


def _post_json(url, body, headers=None, timeout=15):
    data = json.dumps(body).encode()
    req = urllib.request.Request(
        url, data=data, method="POST",
        headers=dict(headers or {}, **{"Content-Type": "application/json"}))
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode() or "{}")


def _cached(key, fetch):
    """Cache JSON answers on the Dot (free cinema plan is small)."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    name = hashlib.sha256(key.encode()).hexdigest()[:24] + ".json"
    path = CACHE_DIR / name
    if path.is_file() and time.time() - path.stat().st_mtime < CACHE_SECONDS:
        return json.loads(path.read_text())
    data = fetch()
    path.write_text(json.dumps(data))
    return data


def cinema_params(cfg, when="today", query=""):
    """Build API Cinéma showtimes params from Dot config."""
    day = datetime.date.today()
    if when == "tomorrow":
        day += datetime.timedelta(days=1)
    elif when not in ("today", "", None):
        # Allow an explicit YYYY-MM-DD date.
        day = datetime.date.fromisoformat(str(when))
    params = {"country": cfg.get("country", "AU"),
              "date": day.isoformat(), "limit": "200"}
    if cfg.get("cinema_id"):
        params["cinema_id"] = str(cfg["cinema_id"])
    elif cfg.get("lat") is not None and cfg.get("lng") is not None:
        params["near"] = "%s,%s" % (cfg["lat"], cfg["lng"])
        params["radius_km"] = str(cfg.get("radius_km", 25))
    elif cfg.get("town"):
        params["city"] = str(cfg["town"])
    else:
        raise ValueError(
            "Tell me your town or cinema in the movies config, sir.")
    if query:
        params["q"] = query
    return params


def fetch_showtimes(cfg, when="today", query=""):
    key = cfg.get("cinema_api_key")
    if not key:
        raise ValueError("No cinema API key on the Dot yet, sir.")
    params = cinema_params(cfg, when, query)
    url = CINEMA_API + "/showtimes?" + urllib.parse.urlencode(params)
    data = _cached(url, lambda: _get_json(
        url, {"Authorization": "Bearer " + key}))
    rows = data.get("data") or data.get("showtimes") or []
    return [normalise_showtime(r) for r in rows]


def normalise_showtime(row):
    movie = row.get("movie") or {}
    cinema = row.get("cinema") or {}
    starts = row.get("startsAt") or row.get("starts_at") or ""
    return {
        "title": movie.get("title") or row.get("title") or "Unknown film",
        "cinema": cinema.get("name") or row.get("cinema_name") or "",
        "starts_at": starts,
        "time": starts[11:16] if len(starts) >= 16 else starts,
        "format": row.get("format") or "",
        "booking_url": row.get("bookingUrl") or row.get("booking_url") or "",
    }


def spoken_showtimes(rows, when="today", query="", limit=5):
    """Short spoken answer: a few films, earliest times first."""
    rows = [r for r in rows if r["time"]]
    if query:
        q = query.lower()
        rows = [r for r in rows if q in r["title"].lower()] or rows
    rows.sort(key=lambda r: (r["starts_at"], r["title"]))
    if not rows:
        return "I could not find any cinema times %s, sir." % when
    by_title = {}
    for r in rows:
        by_title.setdefault(r["title"], []).append(r)
    parts = []
    for title in list(by_title)[:limit]:
        sessions = by_title[title][:3]
        times = ", ".join(s["time"] for s in sessions)
        cinema = sessions[0]["cinema"]
        parts.append("%s at %s%s" % (
            title, times, (" at " + cinema) if cinema else ""))
    return "At the cinemas %s, sir: %s." % (when, "; ".join(parts))


def library_movies(cfg, query="", limit=10):
    """Search Riley's Movie Library via bridge endpoint or export file."""
    endpoint = cfg.get("library_endpoint")
    if endpoint:
        headers = {}
        if cfg.get("library_token"):
            headers["Authorization"] = "Bearer " + cfg["library_token"]
        data = _post_json(endpoint, {
            "action": "listmovies",
            "args": {"search": query, "limit": limit, "sort": "title"},
        }, headers)
        movies = (data.get("movies") or data.get("results")
                  or (data.get("result") or {}).get("movies") or [])
        return [normalise_library_movie(m) for m in movies], data.get("total")
    path = Path(cfg.get("library_file") or "/var/lib/jarvis/library.json")
    if not path.is_file():
        raise ValueError(
            "Your Movie Library is not linked to Jarvis yet, sir. "
            "It needs the library bridge or an export file on the Dot.")
    data = json.loads(path.read_text())
    movies = data.get("movies") or data.get("results") or []
    q = (query or "").lower()
    if q:
        movies = [m for m in movies
                  if q in str(m.get("title", "")).lower()]
    return ([normalise_library_movie(m) for m in movies[:limit]],
            len(movies))


def normalise_library_movie(m):
    return {
        "title": m.get("title") or "Untitled",
        "year": m.get("year"),
        "genre": m.get("genre") or "",
        "watched": bool(m.get("watched")),
    }


def spoken_library(movies, total, query=""):
    if not movies:
        if query:
            return "I could not find %s in your library, sir." % query
        return "Your library looks empty to me, sir."
    names = []
    for m in movies[:5]:
        name = m["title"]
        if m.get("year"):
            name += " (%s)" % m["year"]
        if not m["watched"]:
            name += ", not watched yet"
        names.append(name)
    count = total if total is not None else len(movies)
    return "In your library, sir, %d match%s: %s." % (
        count, "" if count == 1 else "es", "; ".join(names))
