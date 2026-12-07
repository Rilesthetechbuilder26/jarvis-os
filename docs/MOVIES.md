# Movies in Jarvis — cinemas and your library (Update 3)

Riley asked Jarvis to check movies in the cinemas and in his Movie
Library. That arrives as **Jarvis Update 3 over Wi-Fi**, after
Update 2 (Spotify + music game). See `docs/JARVIS-UPDATES.md`.

Say, sir:

- "Hey Jarvis, what's on at the cinemas today?"
- "Hey Jarvis, what's on at the cinemas tomorrow?"
- "Hey Jarvis, is Venom in my library?"
- "Hey Jarvis, what movies have I not watched?"

Jarvis answers short, by voice: a few films and times, not a long
list. Booking links stay in the dashboard/app, not spoken aloud.

## Cinemas

Australian cinema chains offer no open API. Jarvis uses
[API Cinéma](https://api-cinema.com/en/guides/cinema-showtimes-api-australia),
which gathers Hoyts, Event Cinemas and Palace session times in
Australia with booking links to each chain. The free plan is
100 requests a week for trials and non-commercial projects, so
Jarvis caches answers on the Dot for 6 hours. Coverage is about
120 cinemas and growing; a small local cinema may not be listed
yet — then Jarvis says so plainly, and the town/cinema in the
config can be widened.

Setup, on the Dot only:

1. Make a free API Cinéma account and key (Riley's account).
2. Copy `config/movies-example.json` to
   `/var/lib/jarvis/movies.json` on the Dot, mode 600.
3. Fill in the key and Riley's town/suburb — or latitude/longitude
   plus radius, or one cinema id. Nothing in this repo assumes
   Riley's town.
4. Restart `jarvis-movies`, then test "what's on at the cinemas
   today" and check the times against the cinema's own site.

## Your Movie Library

Riley's Movie Library is a Muse space (slug `movie-library`).
It has published actions `listmovies` (search, shelf, genre,
watched, sort) and `getlibrarymeta` (counts, genres, shelves).
Those actions run through Muse today; there is no public
endpoint or token a Dot can call yet. Update 3 therefore supports,
in order:

1. **Library bridge (future):** an HTTPS endpoint that accepts
   `{"action": "listmovies", "args": {"search": "..."}}` and
   returns the action result. Set `library_endpoint` and
   `library_token` in the Dot config only when a real bridge
   exists. Do not invent a URL.
2. **Export file (works offline):** `/var/lib/jarvis/library.json`
   shaped like `{"movies": [{"title": "...", "year": 2024,
   "genre": "...", "watched": false}]}`. Search runs on the Dot.

Until one of those is set up, Jarvis says plainly that the library
is not linked yet. No library data, token or password is in this
repo or in any image. Jarvis only checks the library; he does not
download movies, and there is no pirated source or cineby clone.

## How it runs

- `jarvis-movies.service` runs `movies_server.py` on localhost
  port 8767: `POST /movies/cinema`, `POST /movies/library`,
  `GET /movies/health`. Every answer carries a short spoken
  `message`.
- The pinnad/Gemini tool wiring that calls it is a PC/Dot test
  step, same as the music game: verify Pinna v0.9.0 MCP/tools in
  the checkout on Riley's PC before relying on it.

## Test steps (PC/Dot)

1. `systemctl is-enabled jarvis-movies` and
   `curl -s http://127.0.0.1:8767/movies/health` on the Dot.
2. With a dummy export file, search the library by voice and by
   `curl -s -X POST http://127.0.0.1:8767/movies/library
   -d '{"query":"venom"}'`.
3. With a real cinema key and town, ask for today and tomorrow;
   check two session times against the cinema's own listing.
4. Ask for a film that is not on: Jarvis must say he could not
   find it, not invent times.
