# Weekend checklist — Saturday 5 – Sunday 6 December 2026

> Superseded in part 2026-12-06: unlock + stock Pinna 0.9.0 flash +
> Jarvis dashboard setup are already done and working. Build base is
> now Pinna v0.9.0. See `../../UPDATE-0.9.0.md`. No flashing without
> Riley's yes; flashing erases Dot settings.

Riley's plan: build Jarvis on the Dot over this weekend. Muse builds
one Jarvis OS (this repo), Riley builds his own with help, then they
compare them (`docs/COMPARE.md`).

## Before anything — Friday night

- [ ] Dot **unplugged / off Wi-Fi**. It is on Fire OS 6575.1 build
  8888, the last build firebreak 1.6.0 covers. If it updates past
  8888, it cannot go back, and the unlock may stop working.
- [ ] Vivo Y11s micro-USB cord ready — tested, it is a data cable.
- [ ] PC free for about 10 minutes for the unlock. No Apex Legends
  while it runs.

## Step 1 — Back up the Dot (do not skip)

On the PC, with the Dot on stock Fire OS and plugged in over USB:

```sh
adb devices   # the Dot must be listed
scripts/backup-gen2.sh ~/echo-backups/echodot2-2026-12-05
```

Needs about 8 GB free. It pulls the whole eMMC (~4 GB) and checks
every partition. Copy the backup somewhere safe. Flashing erases the
data partition, and recovery restores from this backup. See the Pinna
runbook (`docs/runbook-first-flash.md` in the Pinna repo).

## Step 2 — Unlock once with firebreak

```sh
uvx firebreak@latest unlock
```

About 10 minutes. Needs adb/fastboot and uv. PC free, no game
running. A lag or USB drop can fail the unlock and soft-brick the
Dot — that is why Apex waits until after.

## Step 3 — Build Muse's Jarvis OS (this repo)

On the PC (Windows 11 — use WSL / a Linux shell; Pinna's build is
Linux-first, see `BUILD.md`):

```sh
git clone https://github.com/elsbrock/pinna.git --branch v0.9.0 pinna
git clone https://github.com/<username>/jarvis-os.git
cd pinna
../jarvis-os/scripts/build-librespot.sh   # if Spotify Connect is wanted
../jarvis-os/scripts/apply-overlay.sh ../jarvis-os
just keygen   # once: your own signing key for your own images
just all      # kernel, wake word models, root image, boot image
```

Then flash (Pinna runbook steps 3–5):

```sh
fastboot devices
scripts/flash-gen2.sh check   # product must be BISCUIT
scripts/flash-gen2.sh root
scripts/flash-gen2.sh boot
```

Or flash the prebuilt Pinna 0.5.0 release first to prove the Dot
works, then build the custom image — safer, and it separates "the
Dot works" from "my build works".

## Step 4 — First boot and Wi-Fi

- The Dot opens a "Pinna setup" hotspot (password `pinnasetup`).
  Join it from a phone, pick Wi-Fi on the dashboard.
- Set a dashboard password (System > Password and tokens). The
  password travels over plain HTTP, so use one used nowhere else.
- Check: `pinnactl status`, ring test, volume, SSH over USB
  (`root@10.42.0.1`) if needed.

## Step 5 — Jarvis setup on the dashboard

- Assistant: Gemini preset, free API key from Riley's existing
  Google account (https://aistudio.google.com — make a key, paste
  it on the dashboard, never in the repo). Pick the current Gemini
  Flash model the dashboard lists.
- Speech: ElevenLabs preset for STT and TTS. Make / pick the British
  male Jarvis voice (docs/VOICE.md). Paste the voice id on the
  dashboard.
- Prompt: paste `config/jarvis-prompt.txt`, or use
  `config/standalone.toml` as the starting point.
- Spotify: librespot login (Premium), and the music-game OAuth token.
  See docs/SPOTIFY.md.
- MP3 clips: make the nine phrases in
  `overlay/mkosi.extra/usr/local/lib/jarvis/clips.toml` with the
  Jarvis voice, put them in `/var/lib/jarvis/clips/` on the Dot.

## Step 6 — Test Muse's build

- [ ] "Hey Jarvis" wakes it (ring, listening).
- [ ] "Hey Jarvis, what time is it?" — short spoken answer.
- [ ] "Hey Jarvis, tell me about Iron Man." — general question, no
  "I don't understand that".
- [ ] "Hey Jarvis, play Spotify." — music plays on the Dot.
- [ ] Pick a song in the Spotify app — it plays on the Dot.
- [ ] "Hey Jarvis, play the music game." — guess the song, score kept.
- [ ] "Hey Jarvis, set a timer for 1 minute." — timer works.

Write down what worked and what did not, for `docs/COMPARE.md`.

## Step 7 — Riley's build, then compare

Riley builds his own Jarvis OS with help, one tiny step at a time,
then both builds are compared with the same tests in
`docs/COMPARE.md`, one build at a time on the same Dot. Back up
before each flash.
