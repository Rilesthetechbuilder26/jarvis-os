#!/usr/bin/env bash
# build-librespot.sh — build librespot for the Echo Dot (2nd gen) from source.
#
# WEEKEND STEP. Not run yet. Run it on Riley's PC, from this repo:
#
#   ./scripts/build-librespot.sh
#
# What it does:
#   - clones https://github.com/librespot-org/librespot.git (shallow)
#     into build/librespot-src/ (not committed)
#   - cross-compiles it for armv7 with cargo, for the Dot's MT8163
#     (armv7-unknown-linux-gnueabihf), with the default features
#     (audio backend: rodio/alsa — check the librespot README at the
#     time; the Dot's audio goes through PipeWire, so the backend
#     choice is a weekend check, see docs/SPOTIFY.md)
#   - puts the binary at build/librespot, which
#     scripts/apply-overlay.sh copies into the image
#
# Needs: cargo + rustc with the armv7-unknown-linux-gnueabihf target,
# and a cross linker. Pinna's dev shell (`nix develop` in the Pinna
# checkout) provides the toolchains Pinna uses; add the target there
# or install it with rustup, and say which one you used.
#
# Why from source: librespot is not in Debian trixie main, so it
# cannot be added as a package in mkosi. Raspotify is a Debian
# package that wraps librespot and runs it as a systemd daemon for
# headless systems, targeting Debian trixie with armhf/arm64
# packages — check at the weekend whether installing Raspotify's
# package is simpler than this build, and use whichever one works.
# Either way, the result is the same: a Spotify Connect player on
# the Dot. See docs/SPOTIFY.md.
#
# Honest note: connecting librespot to Spotify's API is probably
# forbidden by Spotify's terms. Personal, private use only, at your
# own risk. Riley has Spotify Premium, which librespot needs.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$REPO_ROOT/build"

if [ ! -d "$REPO_ROOT/build/librespot-src" ]; then
  git clone --depth 1 https://github.com/librespot-org/librespot.git \
    "$REPO_ROOT/build/librespot-src"
fi

command -v cargo >/dev/null || { echo "cargo not found. Run inside nix develop (Pinna checkout) or install Rust first."; exit 1; }
if command -v rustup >/dev/null && ! rustup target list --installed | grep -qx armv7-unknown-linux-gnueabihf; then
  echo "Rust target armv7-unknown-linux-gnueabihf is not installed."
  echo "Add it (rustup target add armv7-unknown-linux-gnueabihf) or use"
  echo "Pinna's nix develop shell, then run this script again."
  exit 1
fi

cd "$REPO_ROOT/build/librespot-src"
echo "librespot source commit: $(git rev-parse --short HEAD)"
# Audio backend: default features for now. Verify on the Dot that
# playback goes through PipeWire and Hey Jarvis still wakes over
# music; if not, rebuild with the backend Pinna's audio needs and
# record the exact feature flags here. See docs/SPOTIFY.md.
cargo build --release --locked --target armv7-unknown-linux-gnueabihf
cp "target/armv7-unknown-linux-gnueabihf/release/librespot" "$REPO_ROOT/build/librespot"
chmod +x "$REPO_ROOT/build/librespot"
file "$REPO_ROOT/build/librespot"
file "$REPO_ROOT/build/librespot" | grep -qi 'ARM' || {
  echo "Built binary does not look like ARM; do not ship it in an update."
  exit 1
}
echo "Built: $REPO_ROOT/build/librespot"
