# Jarvis OS — Muse's build

Jarvis OS is a custom voice-assistant operating system for the Amazon
Echo Dot (2nd gen), built for Riley (Mr Stark). It is a fork and
customisation of [Pinna](https://github.com/elsbrock/pinna) v0.9.0, not
an operating system written from scratch.

Say "Hey Jarvis" to the Dot, and Jarvis answers in a formal British
butler manner, calls you Mr Stark, plays Spotify by voice, plays music
games, and answers your questions.

## What it is

- **Base:** Pinna v0.9.0 (`elsbrock/pinna`, commit
  `f028e0a218ffce2ee75377689289ad7465e59fa1`, tag `v0.9.0`), MIT licence.
  Debian trixie for 32-bit ARM, built with mkosi, Rust daemon `pinnad`.
- **Device:** Echo Dot (2nd gen), model RS03QR, codename `biscuit`,
  512 MB RAM, 4 GB storage. Fire OS 6575.1 build 8888 is the last stock
  build the unlock covers.
- **Mode:** Pinna standalone. No Home Assistant, no Raspberry Pi, no PC
  left on. The Dot listens and speaks; the thinking happens in the
  cloud (Gemini) or, later, on a home server.

## What Jarvis does

- **Wake word:** "Hey Jarvis". It ships with Pinna.
- **Voice:** a British male text-to-speech voice, formal and calm, in
  the manner of the MCU Jarvis. It is a similar voice, made with a
  legal voice service. It is not a clone or a sample of Paul Bettany,
  and no film audio is used. See `docs/VOICE.md`.
- **Manner:** formal butler. He calls Riley "Mr Stark" or "sir".
- **Brain:** Gemini, through Pinna's Gemini adapter
  (`https://generativelanguage.googleapis.com`), with a free API key
  from Riley's existing Google account. General questions, not just
  timers and music. He answers every question Riley asks, except
  dangerous or illegal things.
- **MP3 voice clips:** fixed Jarvis phrases ("Yes, Mr Stark",
  "At your service, sir") can play from MP3 files stored on the Dot,
  made with the same legal British male voice. Live TTS still answers
  new questions. See `overlay/mkosi.extra/usr/local/lib/jarvis/clips.py`.
- **Spotify:** Spotify Connect is built into the OS with librespot, so
  the Dot shows up in the Spotify app as a device. "Hey Jarvis, play
  Spotify" works by voice. Needs Spotify Premium, which Riley has.
  See `docs/SPOTIFY.md`.
- **Music games:** guess the song / music quiz. Jarvis plays a short
  part of a song from Spotify, Riley guesses the name or the singer,
  Jarvis keeps score. See `overlay/mkosi.extra/usr/local/lib/jarvis/game.py`.
- **Movies:** Update 3 adds checking cinema session times for
  Riley's town and searching his own Movie Library by voice.
  See `docs/MOVIES.md`.
- **Weather and timers:** Pinna settings now (Conversation Place,
  Tools), not an update.
- **Ring colour:** orange 255,77,0 compiled in; future builds
  include orange thinking (the already-built Update 1 artifact
  still has purple thinking). Update 4 adds a colour picker from
  Riley's phone (presets + custom RGB; thinking follows the
  chosen colour and still spins; mute/error stay red, timer
  amber). See `docs/LED-RING.md`.
- **Private game downloads (Riley only):** Private Update G adds
  "Hey Jarvis, download this game" to Riley's PC (Steam/Epic),
  updates, Wake-on-LAN and progress in his phone app. Never in
  the buyer pack; service disabled in buyer-safe profiles.
  See `docs/PRIVATE-GAME-DOWNLOADS.md`.
- **Jarvis updates over Wi-Fi:** after the first USB flash, new
  Jarvis versions install over Wi-Fi from Riley's own GitHub, signed
  with his key — Jarvis updates, not Pinna updates. Update 2 adds
  Spotify and the music game this way; Update 3 adds movies;
  Update 4 adds the ring colour picker.
  See `docs/JARVIS-UPDATES.md`.

## Status — honest

Updated 2026-12-06 for Pinna v0.9.0 (check only; see
`../UPDATE-0.9.0.md`). Riley's Dot already runs stock Pinna 0.9.0
standalone as Jarvis. No custom image has been built or flashed.
See `STATUS.md`
for exactly what is done, what is prepared but untested, and what
still needs Riley's PC and Dot at the weekend.

**No flashable image was built tonight.** There is no
`pinna.root.img` or `pinna-boot.img` in this repo, and none is claimed.
The build needs Riley's PC (or a machine with Nix / mkosi / cargo /
`just`), the Dot unlocked, and the owner secrets. See `BUILD.md`.

Nothing in this repo was tested on a Dot. No Dot was flashed, unlocked,
or contacted. The custom code here (the clips player and the music
game) was only syntax-checked on the build machine.

## Layout

| Path | What |
| --- | --- |
| `config/standalone.toml` | Pinna standalone config for Jarvis: Gemini chat, ElevenLabs / OpenAI speech, the Jarvis prompt, "One moment, sir." Placeholders only — no keys. |
| `config/jarvis-prompt.txt` | The system prompt, under Pinna's 4,000-character limit. |
| `config/device-example.toml` | Example device identity + Jarvis update address (`[device]`, `[update]`; verify `[update]` against Pinna v0.9.0 before baking in). |
| `overlay/mkosi.conf.d/20-jarvis.conf` | mkosi fragment: extra packages for Jarvis (MP3 playback). |
| `overlay/mkosi.extra/` | Files copied into the image: the clips player, the music game, its systemd unit. |
| `scripts/apply-overlay.sh` | Copies this overlay onto a Pinna checkout. Weekend step, not run yet. |
| `scripts/build-librespot.sh` | Builds librespot for the Dot from source. Weekend step, not run yet. |
| `overlay/mkosi.extra/usr/local/lib/jarvis/clips.py` | MP3 voice clips player, with `clips.toml` for the fixed phrases. |
| `overlay/mkosi.extra/usr/local/lib/jarvis/game.py` | Guess the song / music quiz, with `spotify.py` for Spotify. |
| `docs/VOICE.md` | The voice choice and the legal line. |
| `docs/SPOTIFY.md` | How Spotify Connect and the game use Spotify. |
| `docs/JARVIS-UPDATES.md` | Jarvis Wi-Fi updates (not Pinna updates), Update 1 USB, Update 2 Spotify + music game, Update 3 movies, weather/timers settings. |
| `docs/MOVIES.md` | Update 3: cinema session times + Movie Library search, setup and tests. |
| `docs/LED-RING.md` | Orange ring incl. thinking in future builds; Update 4 colour picker from the phone (thinking follows chosen colour; mute/error red, timer amber). |
| `scripts/apply-ring-picker.py` | Fail-loud Pinna patch for Update 4: palette in `anim.rs`, `ring_colour` + `ring.json` polling in `leds.rs`. Verify against v0.9.0. |
| `config/ring-example.json` | Example Dot-only ring config (colour, LAN host/token for the phone app). Placeholders only. |
| `docs/PRIVATE-GAME-DOWNLOADS.md` | Private Update G (Riley only): Steam/Epic downloads to his PC, Wake-on-LAN, phone-app progress. Never in the buyer pack. |
| `pc-agent/` | Tiny PC agent for Private Update G (Riley's PC only, stdlib Python, token, LAN only). |
| `config/games-example.json` | Example Dot-only private games config (PC address, tokens, MAC). Placeholders only. |
| `config/movies-example.json` | Example Dot-only movies config (town/cinema, keys, library bridge/export). Placeholders only. |
| `updates/manifest.template.json` | GitHub Pages update manifest shape. |
| `scripts/make-jarvis-manifest.py` | Builds/checks a signed Jarvis update manifest on Riley's PC. |
| `docs/WEEKEND.md` | The weekend checklist: unlock, flash, Wi-Fi, keys, tests. |
| `docs/COMPARE.md` | The build-off scorecard for comparing the two builds. |
| `BUILD.md` | Exact build commands, dependencies, blockers. |
| `STATUS.md` | What is done, what is not, what remains. |
| `GITHUB.md` | How to publish this repo to GitHub. |

## Build and flash (weekend)

Short version. Full version: `BUILD.md` and `docs/WEEKEND.md`.

1. Back up the Dot first. Flashing erases the data partition.
   Keep the Dot off Wi-Fi until it is unlocked, or it may update past
   build 8888 and the unlock may stop working.
2. Unlock once with firebreak, on the PC, with a micro-USB data cable
   (the Vivo Y11s cord works). About 10 minutes, PC free, no Apex
   Legends while it runs.
3. On the PC, clone Pinna v0.9.0, copy this overlay in with
   `scripts/apply-overlay.sh`, build with `just all`, flash with
   `scripts/flash-gen2.sh` (see the Pinna runbook
   `docs/runbook-first-flash.md` in the Pinna repo).
4. First boot opens the "Pinna setup" hotspot. Join it from a phone,
   pick Wi-Fi, set a dashboard password.
5. On the dashboard, add the Gemini API key (free key, existing
   Google account), pick the speech voices, add the Spotify login,
   and test: "Hey Jarvis", "Hey Jarvis, play Spotify", and a music
   game.

## Licence

MIT, like Pinna. See `LICENSE` and `ATTRIBUTION.md`. Pinna is
Copyright (c) 2026 Simon Elsbrock. The Jarvis customisations in this
repo are also MIT. The wake word models, Amazon Wi-Fi firmware and
microphone bitstream are not in this repo and are not covered by
this licence — Pinna fetches them at build time.

## Safety

No API keys, no Spotify login, no passwords, no serial numbers, no
private data in this repo. Keys go in `secrets.toml` on the device
and in `secrets/` on the build machine, both gitignored. Never commit
them.
