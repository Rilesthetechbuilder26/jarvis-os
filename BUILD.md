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

## GitHub Actions build (chosen 2026-12-07)

WSL's mkosi sandbox cannot resolve `deb.debian.org` on Riley's PC
(host DNS works; sandbox apt fails with "Temporary failure
resolving", after pasta, mirrored networking, public DNS and
ForceIPv4 were tried). So the image is built on GitHub Actions
instead: `.github/workflows/build-jarvis.yml`, manual trigger only
(`workflow_dispatch`), Ubuntu runner, generous timeout. Nothing is
published as a release by the workflow, and the Dot is not touched.

Signing, the important part:

- Riley's **private** key (`~/pinna/secrets/release.key` on his PC)
  never goes to GitHub — not in the repo, not as a secret, not as a
  workflow input. There is no step that asks for it.
- The workflow takes Riley's **public** key as an input (the contents
  of `~/pinna/secrets/release.pub`, 64 hex characters) and writes it
  to `pinna/secrets/release.pub`. Pinna compiles that public key into
  `pinna-init`/`pinnactl`, so the boot image and root binaries trust
  Riley's key only.
- CI cannot seal the root: sealing needs the private key, and
  `pinna-image seal` refuses a key whose public half is not the
  compiled-in one. So CI patches `scripts/build-root.sh` in its own
  checkout to skip sealing (failing loudly if upstream changed) and
  uploads the **raw, unsealed** erofs root. Do not flash the raw
  root.
- Riley seals locally on his PC (Ubuntu, in `~/pinna`), then flashes
  root and boot together, only with his yes:

```sh
mkdir -p ~/jarvis-ci   # unzip the workflow artifact here first
cd ~/pinna
nix develop --cores 4 --max-jobs 2
# Must print the same public key given to the workflow,
# from secrets/release.pub:
cargo run -q --release -p pinna-image -- key
cargo run -q --release -p pinna-image -- seal \
  --key secrets/release.key --version 1.0.0 \
  ~/jarvis-ci/jarvis-1.0.0.root.raw build/pinna.root.img
cargo run -q --release -p pinna-image -- verify \
  --pubkey secrets/release.pub build/pinna.root.img
cp ~/jarvis-ci/pinna-boot.img build/pinna-boot.img
ls -l build/pinna.root.img build/pinna-boot.img
```

The `--version` must equal the workflow's version input (it is the
image's `IMAGE_VERSION`). Check `SHA256SUMS` in the artifact before
sealing. Flashing erases the Dot's settings; re-enter Wi-Fi,
dashboard password, Gemini/ElevenLabs keys, prompt and Hey Jarvis,
then confirm Notes off, statistics off, Install updates Manually.

What the workflow does: clones Pinna `v0.9.0` and verifies the commit
`f028e0a218ffce2ee75377689289ad7465e59fa1`; applies the exact orange
ring (255,77,0 listening/thinking/volume, 255,128,0 speaking;
error/muted red and timer amber verified unchanged) to
`crates/pinna-hal/src/anim.rs` and `design/ring.ts`, failing if the
stock colours are not found; applies the Jarvis overlay; writes the
device config with the Jarvis update address
(`[update] manifest`, verified accepted on Riley's PC 2026-12-07);
profile `update1` (default) disables the librespot/game/movies
services, since Update 1 has no Spotify Connect and those arrive in
Updates 2 and 3; installs Nix; caches cargo/dashboard builds; builds
kernel, models, firmware, Rust, dashboard, raw root and boot image;
uploads `jarvis-<version>.root.raw`, `pinna-boot.img`, `build.log`,
`VERSION.txt`, `SHA256SUMS` and a do-not-flash-yet readme as a
workflow artifact (30 days).

Uncertainties vs Pinna v0.9.0: the seal-skip patch and build steps
were checked against the v0.5.0 upstream reference beside this repo
plus the v0.9.0 facts checked on Riley's PC (overlay paths, orange
colour constants, `[update] manifest`). If v0.9.0 changed
`build-root.sh`, the justfile recipes or the raw output name
(`mkosi/mkosi.output/pinna.root-arm.raw`), the workflow fails loudly
at that step rather than producing a wrong image. First run is a
test of the workflow as much as of the image; read `build.log`.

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

## Jarvis Wi-Fi updates (after first flash)

Jarvis updates, not Pinna updates. See `docs/JARVIS-UPDATES.md` and
`../OTA-UPDATE-PLAN.md`. Before the first image: verify in the
Pinna v0.9.0 checkout that `pinnad.toml` accepts `[update] manifest`
(see `config/device-example.toml`), decide the version scheme
(first flashed version below the first OTA version), and back up
`secrets/release.key` offline — same key for every Jarvis release,
never committed. Releases: `just release` with `PINNA_SUMMARY`,
`PINNA_NOTES_URL`, `PINNA_MODELS="echo-dot-2"`; publish root/boot
images to a GitHub Release first, then the signed
`manifest.json` + `manifest.json.sig` to GitHub Pages last
(`scripts/make-jarvis-manifest.py` helps and checks). Update 2 over
Wi-Fi adds Spotify (librespot) and the music game; Update 3 adds
the movies tool (cinemas + Movie Library, `docs/MOVIES.md`); the
first build has neither. Jarvis services are enabled in-image by
`overlay/mkosi.extra/usr/lib/systemd/system-preset/50-jarvis.preset`
— verify `systemctl is-enabled` on the Dot after flashing.
Boot-level changes may still need a cable day.
