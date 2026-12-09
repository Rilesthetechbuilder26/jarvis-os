# Status — Muse's Jarvis OS build, night of 2026-12-04

Built overnight while Riley sleeps, for the weekend build-off
(Saturday 5 – Sunday 6 December 2026): Muse builds one Jarvis OS,
Riley builds his own with help, then they compare them
(`docs/COMPARE.md`).

## Done tonight

- **Pinna upstream fetched (read-only):** `elsbrock/pinna`, v0.5.0,
  tag `v0.5.0`, commit `13f8c07a33aa1288a91c2d04b929f8f520e7784e`,
  MIT. Kept beside this repo as `pinna-upstream/` (not in this
  repo, not published). Its layout, `justfile`, `mkosi/mkosi.conf`,
  `crates/pinna-assist` (prompt, presets, config) and the first-flash
  runbook were read to ground the customisations below.
- **Jarvis config written:** `config/standalone.toml` — Gemini chat
  (`https://generativelanguage.googleapis.com`), ElevenLabs STT/TTS,
  language `en`, ack phrase "One moment, sir.", placeholders only,
  no keys. `config/jarvis-prompt.txt` — the Jarvis system prompt,
  about 1,100 characters, under Pinna's 4,000 limit. It calls Riley
  "Mr Stark" / "sir", answers every question except dangerous or
  illegal things, plays Spotify, and runs the music game.
- **MP3 clips player written:** `overlay/mkosi.extra/usr/local/lib/jarvis/clips.py`
  + `clips.toml` (9 fixed phrases) + a systemd unit. Standard
  library Python only. No MP3 files exist yet.
- **Music game written:** `overlay/mkosi.extra/usr/local/lib/jarvis/game.py`
  (scoring, 5 rounds, 2 tries per round, 10-second snippet) +
  `spotify.py` (Spotify Web API: devices, playlist tracks, play,
  pause). Standard library Python only. No token, no login.
- **Spotify plan written:** `docs/SPOTIFY.md` — librespot from
  source (`scripts/build-librespot.sh`) or Raspotify's Debian
  package, systemd daemon, Premium needed, terms note.
- **Voice plan written:** `docs/VOICE.md` — similar British male
  voice via ElevenLabs Voice Design, not a Paul Bettany clone or
  sample, no Fish Audio MCU clips, no film audio.
- **Weekend + build-off docs:** `docs/WEEKEND.md` (unlock, backup,
  flash, Wi-Fi, keys, tests), `docs/COMPARE.md` (15-test scorecard).
- **GitHub-ready:** this folder is a git repo (branch `main`, one
  commit), with README, LICENSE (MIT), ATTRIBUTION, .gitignore
  (secrets, blobs, build, *.img, *.key), and `GITHUB.md` with the
  exact push commands. **Not published:** `gh` is installed but
  not logged in (`gh auth status`: "You are not logged into any
  GitHub hosts"), and no repo was created. Publishing is a weekend
  step on Riley's PC.

## Checked tonight (this repo only)

- `python3 -m py_compile` on `clips.py`, `game.py`, `spotify.py` — passed.
- TOML parse of `config/standalone.toml` and `clips.toml` — passed.
- Prompt length — about 1,100 chars, under the 4,000 limit.
- `bash -n` on both scripts — syntax only, not run.

## NOT done — and not claimed

- **No flashable image.** No `pinna.root.img`, no `pinna-boot.img`.
  Nothing was built with mkosi / cargo / just.
- **No Dot touched.** Nothing unlocked, flashed, or contacted.
- **No keys or logins.** No Gemini key, no ElevenLabs key, no
  Spotify login or OAuth token, no signing key.
- **No voice made.** No ElevenLabs voice id exists yet.
- **No MP3 clips.** No audio files exist.
- **No librespot binary.** Not built, no systemd unit for it yet.
- **Nothing tested on hardware** (or under QEMU).

## Why no image tonight

1. This VM has no build toolchain (`mkosi`, `cargo`, `just`, `nix`,
   `docker`, `qemu` all absent), and Pinna's own rules say not to
   install tools globally to work around a missing one.
2. The Pinna checkout failed an execution-risk check in this
   environment, so its scripts and build tooling were read only and
   never run. A `just all` / mkosi run here was therefore not done.
3. There is no Dot and no Riley PC here, and the build belongs on
   Riley's PC at the weekend, where it can be flashed and tested.

## What remains (weekend, with Riley)

1. Back up the Dot, keep it off Wi-Fi, unlock with firebreak.
2. Build on the PC: `scripts/build-librespot.sh`,
   `scripts/apply-overlay.sh`, `just keygen`, `just all`.
3. Flash, join the "Pinna setup" hotspot, set a dashboard password.
4. Dashboard: Gemini key, ElevenLabs voice, Jarvis prompt, Spotify
   login, music-game token, MP3 clips.
5. Test (docs/WEEKEND.md), then Riley builds his, then compare
   (docs/COMPARE.md).


## Update check 2026-12-06 — Pinna v0.9.0

Check only, no image built, nothing flashed, nothing pushed.
Full report: `../UPDATE-0.9.0.md`.

- Riley's Dot already runs stock Pinna 0.9.0 standalone as Jarvis
  (Hey Jarvis, Gemini `gemini-3.8-flash`, ElevenLabs `scribe_v2`,
  Daniel voice). This repo's base was updated in docs/config from
  v0.5.0 to v0.9.0 (`f028e0a218ffce2ee75377689289ad7465e59fa1`).
- Overlay paths still exist in 0.9.0 (`mkosi/mkosi.conf.d/`,
  `mkosi/mkosi.extra/`); `standalone.toml` fields used here are
  unchanged in shape. New in 0.6–0.9: better mic/echo handling,
  Echo Dot 5th gen, speaker recognition/People, notes, calendars,
  optional web search (Anthropic/OpenRouter only), wake/timer sounds.
- Orange ring: colours are constants in
  `crates/pinna-hal/src/anim.rs`, mirrored in `design/ring.ts`.
  Patch plan in `docs/LED-RING.md` and
  `patches/0001-orange-ring.patch` (not applied to upstream).
- Still untested: librespot, MP3 clips, music game, orange patch,
  and the whole custom image. Flashing erases the Dot's settings;
  copy keys/prompt/password/Wi-Fi down first. No flashing without
  Riley's yes.

## Jarvis Wi-Fi updates + Update 2 package — 2026-12-07

Prepared locally, nothing pushed, nothing flashed, Dot not contacted.
Plan: `../OTA-UPDATE-PLAN.md`; plain version: `docs/JARVIS-UPDATES.md`.

- `config/device-example.toml` now carries the `[update]` manifest
  address (GitHub Pages), clearly marked: verify Pinna v0.9.0
  accepts it in `pinnad.toml` on Riley's PC before baking it into
  the first image. Notes off, statistics off, manual updates.
- `updates/manifest.template.json` + `scripts/make-jarvis-manifest.py`:
  builds the manifest from release images with version-up, absolute
  HTTPS, no-secrets and no-overwrite checks. Signing delegates to
  Pinna tooling with the key on Riley's PC only; exact sign command
  still to verify in the v0.9.0 checkout.
- Update 2 (Wi-Fi): Spotify + music game. `jarvis-librespot.service`
  and `jarvis-game.service` units added to the overlay;
  `game_server.py` localhost score server written;
  `spotify.py` now returns track URIs and can refresh a token;
  `game.py` guess matching tightened. All untested on a Dot:
  librespot build/audio backend, service enabling, Spotify login,
  pinnad tool wiring and the snippet flow are PC/Dot test steps.
- First build still has no Spotify Connect. Spotify login/tokens
  live only on the Dot (`/var/lib/jarvis/`), never in this repo.

## Update 2 verified + Update 3 movies package — 2026-12-07

Prepared locally, nothing pushed, nothing flashed, Dot not contacted.

- Update 2 (Wi-Fi, Spotify + music game) verified and gaps fixed:
  `spotify.py` gained resume, search and JARVIS device discovery;
  `game_server.py` gained `/spotify/play|resume|pause`,
  `/game/next`, `/game/health`, shuffled rounds, self-pausing
  10-second snippets and Spotify token refresh from the Dot-only
  config. Jarvis units are enabled in-image by
  `system-preset/50-jarvis.preset` (verify on Dot). Test steps in
  `docs/SPOTIFY.md`. Still untested on hardware: librespot build,
  PipeWire backend, login, pinnad tool wiring, wake over music.
- Update 3 (Wi-Fi, movies) written: `movies.py` +
  `movies_server.py` (localhost 8767) + `jarvis-movies.service` +
  `config/movies-example.json` + `docs/MOVIES.md`. Cinemas via
  API Cinéma (AU Hoyts/Event/Palace, free tier, 6-hour Dot cache,
  town/cinema configurable, key Dot-only). Movie Library: space
  `movie-library` actions `listmovies`/`getlibrarymeta` inspected;
  no Dot-accessible endpoint/token exists today, so the tool
  supports a future HTTPS bridge or an offline export file and
  says plainly when unlinked. No pirated sources.
- Weather/timers documented as settings now in
  `docs/JARVIS-UPDATES.md` (Conversation Place, Tools; Notes off).
- Prompt updated (movies, weather/timers, shorter answers);
  standalone brain model noted as `gemini-3.5-flash-lite` after
  `gemini-3.8-flash` timeouts on 2026-12-07.

## Update 4 ring colour picker package — 2026-12-07

Prepared locally, nothing pushed, nothing flashed, Dot not contacted.
Riley asked to change settings and ring light colour from his phone;
OS picker first, then the phone app. Design: `docs/LED-RING.md`.

- Overlay `ring.py` + `ring_server.py` + `jarvis-ring.service`
  (preset-enabled; dormant in Update 1 profile): presets incl.
  Jarvis orange 255,77,0 default and Pinna blue, custom RGB
  validated 0–255, persisted atomically in
  `/var/lib/jarvis/ring.json` (mode 600) so it survives updates.
  Localhost 8768 by default; LAN binding for the phone app
  requires a Dot-only token (`X-Jarvis-Token` on POST), refused
  without one. Example: `config/ring-example.json`.
- `scripts/apply-ring-picker.py`: fail-loud anchored patch —
  `anim.rs` Palette/render_with/speaking_with (render() unchanged),
  `leds.rs` LedState.ring_colour + ~1s ring.json polling, live
  recolour of listening/thinking/speaking/volume/boot/
  confirm-recording. Riley 2026-12-08: "Change the purple ring
  light" — thinking is the exact chosen base colour (orange
  255,77,0 default) and keeps its spinning motion. Mute/error red,
  timer amber, notification, pairing, calibration, confirm
  untouched. Written against the v0.5.0
  reference + v0.9.0 colour constants; leds.rs anchors MUST be
  verified against the v0.9.0 checkout (CI profile update4/full
  runs the patcher and fails loudly on drift).
- Workflow: `update4`/`full`/`private` profiles apply the patcher
  after the orange sed + overlay and verify markers, palette
  thinking, orange compiled THINKING, muted red and timer amber.
  Future builds of any profile sed THINKING to 255,77,0 in
  anim.rs + ring.ts; `update1` still disables jarvis-ring. The
  already-built run #8 Update 1 artifact keeps purple thinking.
- Not done: native dashboard colour row (proto/generated/api —
  later), design/ring.ts legend mirror, phone app card (next
  step; endpoint contract in docs/LED-RING.md), hardware test.
  Update 1 image itself was built on GitHub Actions run #8
  (jarvis-1.0.0-update1) and awaits download/seal/flash tomorrow.

## Private Update G game downloads package — 2026-12-08

Prepared locally, nothing pushed, nothing flashed, Dot/PC not
contacted. Riley asked to build the Steam/Epic download update;
it is his private feature (see the private-vs-buyer rules), not
buyer pack, and public numbering 2/3/4 is unchanged.

- Dot: `games.py` + `games_server.py` (localhost 8769) +
  `jarvis-games.service`; download/update/list/wake/status/
  progress endpoints, short spoken messages, Wake-on-LAN magic
  packet + wait-for-agent, config/secrets Dot-only
  `/var/lib/jarvis/games.json` (example
  `config/games-example.json`). Phone-app progress needs LAN
  binding + a separate app token, refused without one.
- PC: `pc-agent/jarvis_pc_agent.py` (stdlib only, LAN 8770,
  token required, refuses to start without one) +
  `pc-agent/wake_pc.py` + example config + README. Steam via
  `steam://install` / `steam://validate`, progress parsed from
  `appmanifest_*.acf` across `libraryfolders.vdf` libraries,
  name resolution from installed games + config aliases only
  (no scraping, no passwords). Epic via launcher protocol +
  `.item` manifests, honestly unverified/click-may-be-needed,
  no silent install, no fake progress.
- Preset ships `jarvis-games` DISABLED; workflow profile
  `private` enables + verifies it, buyer-safe profiles
  (update1/update4/full) fail loudly if it is enabled.
  `docs/PRIVATE-GAME-DOWNLOADS.md` carries setup, security,
  buyer-strip list and test steps.
- Untested on hardware: Dot service, PC agent against real
  Steam/Epic, pinnad tool wiring, phone-app progress, and
  Wake-on-LAN (PC on Wi-Fi: off-wake unreliable, Ethernet
  reliable, sleep-wake to test).
