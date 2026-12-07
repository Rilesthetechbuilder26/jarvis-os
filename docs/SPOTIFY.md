# Spotify in Jarvis OS

Riley wants "Hey Jarvis, play Spotify" as a voice command on the Dot,
not just picking music on his phone. Stock Pinna has no Spotify app:
its music is AirPlay, Bluetooth, and Sendspin for Music Assistant.
This build adds Spotify Connect to the OS itself.

## How it works

1. **librespot** runs on the Dot as a background service
   (`librespot` daemon, like Raspotify does on a Raspberry Pi).
   It logs in as Riley and makes the Dot show up in the Spotify app
   as a device ("jarvis-dot"). Music streams over Wi-Fi straight to
   the Dot. No Amazon, no phone in the middle.
2. **Voice:** the Gemini brain hears "Hey Jarvis, play Spotify" and
   tells librespot to play / resume. The exact voice-to-playback
   wiring is a weekend job: Pinna's standalone brain has its own
   tools (timers, weather, radio), and Spotify playback is a new
   tool on top of them. The v1 test is simpler and still counts:
   say "Hey Jarvis, play Spotify", Jarvis starts the music, and
   picking a song in the Spotify app plays it on the Dot.
3. **Music game:** the game picks a track, plays 10 seconds on the
   Dot, pauses, and asks Riley to guess. It uses the Spotify Web API
   to tell the Dot what to play (see
   `overlay/mkosi.extra/usr/local/lib/jarvis/spotify.py`).
   That needs an OAuth token for Riley's account, made at the
   weekend, and the Dot visible as a device.

## What is needed

- Spotify Premium. Riley confirmed he has it. librespot needs Premium.
- Riley's Spotify login, entered at the weekend. It is not in this
  repo, and it must never be committed. Where it lives (librespot's
  credentials file / the systemd unit's environment) is decided when
  the binary is built — see below.
- A Spotify developer app + OAuth token for the music game only
  (scopes: `user-read-playback-state`, `user-modify-playback-state`,
  `playlist-read-private`, `user-library-read`). Weekend job.

## How librespot gets into the image (untested)

librespot is **not** in Debian trixie main, so it cannot be added as
a package in mkosi. Two ways, pick whichever works at the weekend:

- **A. Build from source** — `scripts/build-librespot.sh` clones
  librespot and cross-compiles it for armv7
  (`armv7-unknown-linux-gnueabihf`). Then `scripts/apply-overlay.sh`
  copies the binary into the image. A systemd unit to run it is
  still to be written at the weekend, once the login method is known.
- **B. Raspotify's Debian package** — Raspotify is a Debian package
  that wraps librespot and runs it as a systemd daemon for headless
  systems, targeting Debian trixie with armhf/arm64 packages. Check
  at the weekend whether installing it is simpler than (A).

Either way, check on the device:

- The Dot appears in the Spotify app as a device, and music plays.
- The audio backend is right for the Dot. The Dot's audio goes
  through PipeWire (Pinna ADR 0004); librespot's backend must play
  through it, not fight it.
- The wake word still works over music (Pinna says echo
  cancellation lowers its own music by 23–31 dB in what the
  microphones hear — check it in practice, not just on paper).

## Honest notes

- Connecting librespot to Spotify's API is probably forbidden by
  Spotify's terms. Personal, private use only, at your own risk.
- This whole part is **prepared, not built or tested**. No librespot
  binary is in this repo, no login is in it, and nothing here has
  played a song on a Dot. See `BUILD.md` and `STATUS.md`.

## Update 2 package (Wi-Fi)

Spotify and the music game arrive as Jarvis Update 2 over Wi-Fi,
after the first USB image (orange ring, Notes off, update address).
See `docs/JARVIS-UPDATES.md`. In the overlay now, all untested:

- `jarvis-librespot.service` — runs librespot as JARVIS, login by
  Spotify app discovery on home Wi-Fi, cached credentials in
  `/var/lib/jarvis/librespot` on the Dot only. No password/token in
  the unit, image or repo.
- `jarvis-game.service` + `game_server.py` — localhost guess-the-song
  score server; Spotify token in `/var/lib/jarvis/spotify.json`
  (mode 600) on the Dot only.
- Still to test on PC/Dot: librespot cross-build and PipeWire audio
  backend, wake word over music, Spotify login, pinnad tool wiring
  for "Hey Jarvis, play Spotify" and the game, and the 10-second
  snippet pause flow. Units are enabled by
  `overlay/.../system-preset/50-jarvis.preset`; verify with
  `systemctl is-enabled jarvis-librespot jarvis-game`.

## Update 2 test steps (PC/Dot)

1. PC: `scripts/build-librespot.sh` in `nix develop`; confirm the
   binary is ARM, then `scripts/apply-overlay.sh`, `git add` the
   overlay in the Pinna checkout, build the Update 2 image.
2. Dot after Wi-Fi install: `systemctl is-enabled jarvis-librespot
   jarvis-game`, `curl -s http://127.0.0.1:8766/game/health`.
3. Spotify app: JARVIS appears as a device; play a song to it.
4. Voice: "Hey Jarvis, play Spotify", "play Venom by Eminem",
   "pause". Wake word must still work over music.
5. Game: "Hey Jarvis, play the music game" — snippet plays about
   10 seconds, pauses, guess by name or singer, score after
   5 rounds. Wrong twice reveals the answer.
6. Token expiry: leave it a day; the game server refreshes the
   Spotify token from the Dot-only config, or says plainly that
   Spotify is not set up.
