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
