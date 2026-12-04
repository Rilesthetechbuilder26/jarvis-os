# Attribution

Jarvis OS is a fork and customisation of Pinna. It is not written from
scratch, and it is not an official Pinna release.

- **Pinna** — https://github.com/elsbrock/pinna — MIT licence,
  Copyright (c) 2026 Simon Elsbrock. Version used: v0.5.0, commit
  `13f8c07a33aa1288a91c2d04b929f8f520e7784e`.
  Announcement: https://blog.iodev.org/blog/pinna-voice-satellite-os-echo/
  Docs: https://getpinna.dev
- **Pinna builds on LibreEcho's hardware work** — the kernel's MT8163
  board support, microphone beamformer and DSP, LED and button
  handling, wake word detection rules and the ESPHome entity set.
  See Pinna's `THIRD-PARTY-NOTICES.md`.
- **Jarvis customisations in this repo** (the Jarvis prompt and
  standalone config, the MP3 clips player, the music game, the
  librespot plan, the docs) — MIT licence, same terms as above.
  Written by Muse for Riley, December 2026.
- **Not in this repo:** the wake word models (openWakeWord, CC
  BY-NC-SA, and Okay Nabu, Apache-2.0), Amazon's Wi-Fi/Bluetooth
  firmware and the microphone FPGA bitstream (no licence; Pinna
  fetches them at build time, never committed), and the kernel
  patches under `kernel/patches/` in Pinna (GPL-2.0, like the code
  they patch).
- **Voice:** the Jarvis voice is a similar British male voice from a
  legal voice service, not a clone or sample of Paul Bettany and not
  film audio. See `docs/VOICE.md`.
- **Trademarks:** Echo, Echo Dot and Alexa are Amazon's trademarks.
  Jarvis / J.A.R.V.I.S. is Marvel's. This is a personal, non-commercial
  build for one Dot.
