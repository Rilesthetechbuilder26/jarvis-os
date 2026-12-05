# Build — Jarvis OS (Muse's build)

## What this build is

A customisation of Pinna v0.9.0, not a build from scratch. The
overlay in this repo (config, clips player, music game, mkosi
fragment, scripts) is applied to a Pinna checkout, then Pinna's own
build makes the image.

- Pinna: https://github.com/elsbrock/pinna, v0.9.0, commit
  `f028e0a218ffce2ee75377689289ad7465e59fa1` (released 2026-12-05)
- Image: Debian trixie, 32-bit ARM (`arm`), read-only erofs root in
  signed A/B slots (768 MiB each), kernel Debian 6.12 with
  LibreEcho MT8163 board support, Rust `pinnad` daemon.
- Outputs of a successful build: `build/pinna-boot.img` and
  `build/pinna.root.img` (then `just release` makes
  `build/release/` with the signed manifest).

## Build machine

Pinna's recommended way is Nix: `nix develop` gives every tool
`flake.nix` lists. Without Nix, install the same tools yourself.
Pinna's AGENTS.md says: if `just`, `cargo` or `mkosi` is not on
PATH and `nix` is, run it through the dev shell
(`nix develop -c just check`); do not install tools globally to
work around a missing one.

Tools the build needs (from Pinna's `justfile`, `flake.nix` and
`rust-toolchain.toml`):

- `nix` (recommended) or, without it: `just`, `cargo` + `rustc`
  1.95.0, `cargo zigbuild`, `mkosi`, `zig`, `node` + `npm`
  (dashboard), `uv` (some conformance tests), `fastboot`, `adb`,
  `sha256sum`, `python3`, `git`
- Rust targets: `armv7-unknown-linux-musleabihf`,
  `x86_64-unknown-linux-musl`, `armv7-unknown-linux-gnueabihf`,
  `x86_64-unknown-linux-gnu`
- Owner inputs in `secrets/` (gitignored, never committed):
  `secrets/release.key` + `secrets/release.pub` (`just keygen`),
  `secrets/authorized_keys` (SSH), `secrets/device/pinnad.toml`,
  `secrets/device/esphome-key`, `secrets/wifi/` (optional).
  Wake word models and firmware are fetched into `blobs/` by
  `just models` and `just firmware` — never committed.

## Exact build commands (on Riley's Windows PC, in WSL2 Ubuntu x86_64)

Pinna builds on x86_64 Linux. On Windows use WSL2, clone into the
Linux home folder (not /mnt/c), install Nix with flakes inside WSL,
then run the commands below inside `nix develop`. Flashing a
self-signed build is a key change: flash root and boot together;
project OTA updates will be off for that build.

```sh
# 1. Pinna upstream (read-only reference beside this repo)
git clone https://github.com/elsbrock/pinna.git --branch v0.9.0 pinna
cd pinna

# 2. Dev shell (recommended)
nix develop

# 3. Jarvis overlay (from this repo, beside the Pinna checkout)
../jarvis-os/scripts/build-librespot.sh
../jarvis-os/scripts/apply-overlay.sh ../jarvis-os

# 4. Signing key (once — your own images are signed with it)
just keygen

# 5. Full build: kernel, wake word models, root image, boot image
just all
ls -l build/pinna-boot.img build/pinna.root.img

# 6. Release artifacts (optional, for updates)
just release
```

Useful checks from Pinna (run `just check` on every change, per
Pinna's AGENTS.md):

```sh
just check            # fmt, clippy, cargo test
just web-check        # dashboard / design checks
just kernel-config    # kernel config assertions, no build
just vm-test-x86      # boot the x86_64 image under KVM (needs kernel-x86, image-x86)
just e2e              # end-to-end voice flow (needs wake word models)
```

## What was NOT built tonight — blockers

No image was built on the build machine on 2026-12-04, and none is
claimed. Three separate reasons, all honest:

1. **No toolchain on this VM.** Checked: `mkosi`, `cargo`, `rustc`,
   `just`, `nix`, `docker`, `qemu` are all absent; only `git` and
   `python3` are present. `gh` is present but not logged in.
   Installing a full cross-build toolchain here was not attempted:
   Pinna's own rules say not to install tools globally to work
   around a missing one, and the build belongs on Riley's PC at
   the weekend, where it can be flashed and tested on the real Dot.
2. **Upstream code was not executed.** The Pinna checkout fetched
   tonight failed an execution-risk check in this environment, so
   its scripts, `justfile` recipes and build tooling were read only
   (plain file viewing) and never run, built, tested or installed.
   That rules out a `just all` / mkosi run here even if the tools
   existed. The custom code in *this* repo (the clips player and
   the music game, written here) was syntax-checked only.
3. **No Dot, no secrets.** There is no Echo Dot and no Riley PC in
   this environment, and no Gemini key, ElevenLabs key, Spotify
   login or signing key exists here. Those are weekend inputs, on
   the dashboard and in `secrets/`, never in git.

## What was checked tonight (this repo only)

- `python3 -m py_compile` on
  `overlay/mkosi.extra/usr/local/lib/jarvis/clips.py`,
  `game.py`, `spotify.py` — passed (see STATUS.md).
- `python3 -c "import tomllib"` on `config/standalone.toml` and
  `overlay/mkosi.extra/usr/local/lib/jarvis/clips.toml` — parsed.
- Prompt length: `config/jarvis-prompt.txt` is about 1,100
  characters, under Pinna's 4,000-character prompt limit.
- `bash -n` on `scripts/apply-overlay.sh` and
  `scripts/build-librespot.sh` — syntax only, not run.
- No Pinna code was run, no image was produced, no Dot was touched.

## Known untested parts (weekend work)

- librespot: binary not built, systemd unit not written, login
  method not decided, audio backend not checked against PipeWire.
- MP3 clips: no MP3 files exist; `mpg123` vs PipeWire not checked;
  the pinnad MCP-tool wiring is not done; the systemd unit is not
  enabled or tested.
- Music game: scoring logic is written; the Spotify Web API calls
  are untested; no OAuth token exists; the "play 10 seconds, pause"
  flow is untested on a Dot.
- Voice: no voice id exists yet; the ElevenLabs voice is made at
  the weekend.
- The whole image: not built, not booted (not even under QEMU),
  not flashed, not tested on hardware.
