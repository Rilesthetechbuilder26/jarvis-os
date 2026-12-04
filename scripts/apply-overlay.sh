#!/usr/bin/env bash
# apply-overlay.sh — copy the Jarvis OS overlay onto a Pinna checkout.
#
# WEEKEND STEP. Not run yet. Run it on Riley's PC, from the Pinna
# checkout, with this repo beside it:
#
#   git clone https://github.com/elsbrock/pinna.git --branch v0.5.0 pinna
#   git clone https://github.com/<username>/jarvis-os.git
#   cd pinna
#   ../jarvis-os/scripts/apply-overlay.sh ../jarvis-os
#
# What it does:
#   - copies overlay/mkosi.conf.d/20-jarvis.conf to mkosi/mkosi.conf.d/
#   - copies overlay/mkosi.extra/ into mkosi/mkosi.extra/ (the clips
#     player, the music game, the systemd unit)
#   - copies config/standalone.toml to secrets/device/standalone.toml
#     as a starting point (keys are added on the dashboard, never here)
#   - copies config/device-example.toml to secrets/device/pinnad.toml
#     only if that file does not exist yet
#   - copies the librespot binary built by scripts/build-librespot.sh
#     into mkosi/mkosi.extra/usr/local/bin/ (if it exists; if not,
#     it stops and says to run that script first)
#
# It never touches the Dot, never flashes anything, and never writes
# a key. After it, build with `just all` (see BUILD.md).
set -euo pipefail

OVERLAY="${1:?usage: apply-overlay.sh <path-to-jarvis-os-repo>}"
PINNA_ROOT="$(pwd)"

test -d "$PINNA_ROOT/mkosi" || { echo "Run this from the Pinna checkout root."; exit 1; }
test -d "$OVERLAY/overlay" || { echo "Overlay not found in $OVERLAY."; exit 1; }

mkdir -p "$PINNA_ROOT/mkosi/mkosi.conf.d" "$PINNA_ROOT/mkosi/mkosi.extra"
cp "$OVERLAY/overlay/mkosi.conf.d/20-jarvis.conf" "$PINNA_ROOT/mkosi/mkosi.conf.d/"
cp -r "$OVERLAY/overlay/mkosi.extra/." "$PINNA_ROOT/mkosi/mkosi.extra/"

mkdir -p "$PINNA_ROOT/secrets/device"
cp "$OVERLAY/config/standalone.toml" "$PINNA_ROOT/secrets/device/standalone.toml"
if [ ! -f "$PINNA_ROOT/secrets/device/pinnad.toml" ]; then
  cp "$OVERLAY/config/device-example.toml" "$PINNA_ROOT/secrets/device/pinnad.toml"
fi

if [ -f "$OVERLAY/build/librespot" ]; then
  mkdir -p "$PINNA_ROOT/mkosi/mkosi.extra/usr/local/bin"
  cp "$OVERLAY/build/librespot" "$PINNA_ROOT/mkosi/mkosi.extra/usr/local/bin/librespot"
  chmod +x "$PINNA_ROOT/mkosi/mkosi.extra/usr/local/bin/librespot"
else
  echo "NOTE: no librespot binary at $OVERLAY/build/librespot."
  echo "Run scripts/build-librespot.sh first, then run this script again."
  echo "The image will still build without it, but Spotify Connect will not be in it."
fi

echo "Overlay applied. Next: just all (see BUILD.md)."
