# Jarvis updates over Wi-Fi

These are **Jarvis updates, not Pinna updates**, Mr Stark.

Your Dot checks your own GitHub, signed with your own key, for new
Jarvis versions. It does not install Pinna's updates. Pinna is the
base inside Jarvis; the updates are yours.

## The updates

### Update 1 — by USB cable, once

The first custom Jarvis image goes on with the cable, root and boot
together, only with Riley's yes. It has:

- the orange ring, 255, 77, 0
- Notes **off** (more private, nothing sent to Gemini)
- statistics **off**
- Install updates: **Manually**
- the Jarvis update address baked in:
  `https://rilesthetechbuilder26.github.io/jarvis-os/manifest.json`

Flashing erases the Dot, so Wi-Fi, dashboard password, Gemini and
ElevenLabs keys, the Jarvis prompt and Hey Jarvis are put back in
afterwards. That erase happens once, on cable day.

### Update 2 — over Wi-Fi, no cable

Spotify and the music game, rolled into one Jarvis update:

- **Spotify in Jarvis** — librespot makes the Dot a Spotify Connect
  device. "Hey Jarvis, play Spotify." Needs Spotify Premium, which
  Riley has. Login happens on the Dot, never in this repo.
- **Music game** — guess the song. Jarvis plays a short part of a
  song from Spotify, Riley guesses the name or the singer, Jarvis
  keeps score.

### Update 3 — over Wi-Fi, no cable

Check movies, sir:

- **Cinemas** — "Hey Jarvis, what's on at the cinemas today?"
  Session times for Riley's town/cinema (set on the Dot), from a
  lawful listings API, cached on the Dot. See `docs/MOVIES.md`.
- **Your Movie Library** — "Hey Jarvis, is Venom in my library?"
  Search of Riley's own library, once the library bridge or an
  export file is set up on the Dot. No downloads, no pirated
  sources.

Later Jarvis updates work the same way.

## Weather and timers — settings now, not an update

Weather and timers do not wait for an update, Mr Stark:

1. Dashboard **Assistant > Conversation**: set **Place** to
   Riley's town (weather uses it) and confirm time zone
   Australia/Adelaide.
2. Dashboard **Assistant > Tools**: keep weather and timers on;
   Notes stays **off** (Riley's choice); voice install of updates
   stays off until he turns it on.
3. Test: "Hey Jarvis, what's the weather today?" and
   "Hey Jarvis, set a timer for 5 minutes."

## How an update installs

1. In the Jarvis app / dashboard: **System > Updates > Check now**.
2. The new Jarvis version shows with a short summary. Tap **Install**.
3. Tap **Restart now** when it asks.
4. Jarvis restarts on trial in the spare slot. If it comes up well,
   the slot is marked **Good**. Settings, keys, Wi-Fi and the prompt
   stay — an update does not erase them.
5. If the new version fails, the Dot rolls back by itself to the old
   Jarvis. Nothing is lost.

Keep **Install updates: Manually** until two Wi-Fi updates have
worked. Then Riley can choose Automatic night updates if he wants.

## Honest limits

- A big boot-level change may still need a cable day. The dashboard
  will say "Needs a new boot image: install it over USB" instead of
  installing over Wi-Fi. That is a planned cable day, not a brick.
- The signing key on Riley's PC (`~/pinna/secrets/release.key`) is
  the house key for updates. Back it up offline. Never commit it,
  never post it, never send it in chat. Losing it means no more
  Wi-Fi updates until a cable reflash with a new key.
- Versions always go up. A version that is not newer than the one
  running is never offered.

## Building Update 1 on GitHub Actions

Update 1 is built on GitHub Actions (chosen 2026-12-07, because
WSL's image sandbox cannot do DNS on Riley's PC). The workflow
`.github/workflows/build-jarvis.yml` runs only when Riley starts it
by hand. It builds the orange Jarvis image with the Jarvis update
address inside, and uploads it as a workflow artifact. It does not
publish a release and does not touch the Dot.

Riley's private signing key never goes to GitHub. The workflow takes
only his public key, which is compiled into the image so the Dot
trusts Jarvis updates signed by Riley. GitHub therefore uploads the
root image unsealed; Riley seals it on his own PC with his key
(exact commands in `BUILD.md`, "GitHub Actions build"), checks it,
and only then flashes root and boot together by USB, with his yes.
Later Jarvis updates are signed the same way, on his PC, before the
manifest is published — GitHub hosts the files, Riley's key signs
them.

## For the builder (Riley's PC)

Full plan: `../OTA-UPDATE-PLAN.md` beside this repo.

- Hosting: GitHub Pages serves `manifest.json` + `manifest.json.sig`
  (small, stable address); GitHub Releases serve the big root and
  boot images, with absolute HTTPS URLs inside the manifest.
  Publish images first, manifest last.
- `updates/manifest.template.json` shows the manifest shape.
  `scripts/make-jarvis-manifest.py` builds a real manifest from the
  release image files, checks the version goes up, and refuses to
  overwrite a published manifest without an explicit flag.
- Signing uses Pinna's own tooling with Riley's key on his PC.
  Verify the exact sign command in the Pinna v0.9.0 checkout before
  the first release; never hand-edit a signed manifest.
- Before baking the `[update]` address into the first image, verify
  in the Pinna v0.9.0 checkout that `pinnad.toml` accepts it
  (see `config/device-example.toml`).
