# LED ring — orange default, colour picker in Update 4

Riley chose orange (255, 77, 0, matching his PC RGB) as the main
ring colour instead of blue (2026-12-05, exact RGB confirmed
2026-12-06). On 2026-12-07 he asked to change settings and the
ring light colour from his phone: OS colour picker first, then
the phone app. That is **Update 4**, over Wi-Fi after Update 1.
On 2026-12-08 Riley said "Change the purple ring light": the
thinking ring is orange too in future builds, and follows the
chosen colour in Update 4.

## Where colours live in Pinna

Checked against the v0.5.0 upstream reference read 2026-12-04 and
colour constants verified unchanged in v0.9.0 on 2026-12-06
(tag `v0.9.0`, `f028e0a218ffce2ee75377689289ad7465e59fa1`):

- `crates/pinna-hal/src/anim.rs` — colour constants
  `LISTENING (72,185,255)` blue, `SPEAKING (90,220,230)` cyan,
  `THINKING (168,115,239)` purple, `ERROR (239,80,80)`,
  `MUTED (255,0,0)`, `AMBER (255,160,0)` timer,
  `VOLUME (120,200,255)`, `NOTIFICATION (255,215,0)`,
  `PAIRING (0,90,255)`, `CONFIRM` white; v0.9.0 added a white
  `SETUP` arc. Idle is ring-off. `render(effect, t)` is a pure
  function of these constants — stock Pinna has no runtime colour.
- `crates/pinnad/src/leds.rs` — `LedState` (base/overlay effect,
  idle light, timer, notification, `brightness` 0–100) rendered
  at ~30 fps. Brightness is a persisted dashboard setting
  (`led_brightness` in settings); there is no colour setting.
- `design/ring.ts` mirrors `anim.rs` for the dashboard legend.
- The dashboard Ring page (`#/voice/ring`) already has brightness,
  listening direction, Identify, and a colour row — but that
  colour is only the **idle light** (`SetRingLight`), which goes
  off at restart. It does not recolour listening/speaking.

## Update 1 — orange compiled in (built, run #8)

As built in run #8, the workflow sed set `LISTENING` and
`VOLUME` → `(255,77,0)` and `SPEAKING` → `(255,128,0)`, while
thinking stayed purple `(168,115,239)`. **That already-built
`jarvis-1.0.0-update1` artifact still has purple thinking; this
change does not alter it.**

For future builds, the workflow's orange step also seds
`THINKING` → `(255,77,0)` in both `anim.rs` and `design/ring.ts`,
fail-loud, and verifies error/muted red and timer amber are
unchanged. So the next image built with any profile — including a
rebuilt `update1` profile — has an orange spinning thinking ring.
Pairing blue and confirm white stay. (`patches/0001-orange-ring.patch`
is the older plan and is superseded by the workflow sed; do not
apply both.)

## Update 4 — colour picker from the phone

Prepared locally 2026-12-07, nothing pushed or flashed, untested
on a Dot. Three parts:

### 1. On the Dot: `jarvis-ring.service`

Overlay `ring.py` + `ring_server.py`, enabled by the systemd
preset (dormant in the Update 1 profile). The chosen colour is
persisted in `/var/lib/jarvis/ring.json` (mode 600), so it
survives Wi-Fi updates and restarts:

```json
{"preset": "jarvis-orange", "rgb": [255, 77, 0]}
```

Presets: `jarvis-orange` 255,77,0 (default), `pinna-blue`
72,185,255, `cyan`, `purple`, `green`, `pink`, `gold`, `white`,
plus any custom RGB. Every channel is validated as a whole
number 0–255; bad values are refused with a plain message and
the old colour stays.

Endpoints (JSON):

- `GET /ring/health` — ready check + current colour
- `GET /ring` — current colour, hex and the preset list
- `POST /ring` — `{"preset": "pinna-blue"}`,
  `{"rgb": [255, 77, 0]}` or `{"hex": "#ff4d00"}`

Binding is **localhost only by default** (127.0.0.1:8768), like
the game/movies servers. For the phone app, Riley sets
`"host": "0.0.0.0"` **and** a long random `"token"` in the Dot's
`ring.json` (example: `config/ring-example.json`); POST then
requires header `X-Jarvis-Token`. The server refuses LAN binding
without a token. The token lives only on the Dot and in the
phone app after Riley pastes it once — never in this repo.

### 2. In pinnad: `scripts/apply-ring-picker.py`

A fail-loud patcher (exact anchors; if Pinna v0.9.0 differs it
stops and says which anchor moved — verify against the v0.9.0
checkout before trusting a build). It changes:

- `anim.rs`: adds `Palette { listening, thinking, speaking, volume }`,
  `Palette::from_base(rgb)` (thinking = the exact chosen base
  colour, so Jarvis orange 255,77,0 by default; speaking = base
  lightened a quarter toward white; the compiled default keeps
  the exact orange speaking colour), `render_with(effect, t, palette)` and
  `speaking_with(level, colour)`. Apart from the compiled
  `THINKING` constant becoming orange, `render()`/`speaking()`
  keep their old behaviour, so existing tests still mean the same.
- `leds.rs`: `LedState.ring_colour` (default 255,77,0); frames
  render through the palette; the LED loop re-reads
  `/var/lib/jarvis/ring.json` about once a second and applies a
  new colour live, no restart. Missing/invalid file keeps the
  current colour.

Recoloured states: listening, listening-direction, thinking,
speaking, volume, boot, confirm-recording. Thinking keeps its
existing spinning-head motion, so it still reads as thinking even
in the same colour as listening. **Never recoloured:** muted
and error stay red (safety meaning), timer amber, notification
yellow, pairing blue, calibration green, confirm white.

Not runtime-patched, honestly: proto/dashboard (a native dashboard
colour row needs proto + generated Rust/TS + `api.rs` changes —
a later, bigger patch) and `design/ring.ts` beyond the workflow
sed (the dashboard legend shows the compiled orange defaults,
including thinking, not a live custom choice). The phone app is
the picker surface for Update 4.

The workflow applies the patcher for profiles `update4`, `full`
and `private`, after the orange sed and overlay, and verifies
the marker in both files, `palette.thinking`, orange compiled
`THINKING`, plus untouched muted-red and timer-amber constants.
A future `update1`-profile rebuild keeps the ring service
disabled but gets compiled orange thinking from the sed; only
the run #8 artifact already built keeps purple thinking.

### 3. Phone app (next step, after this package)

The Jarvis Dashboard app should add a Ring colour card:

1. Read the Dot address it already keeps (e.g. 192.168.68.114).
2. `GET http://<dot>:8768/ring` → show current colour + presets
   as tappable swatches, plus a colour input for custom RGB.
3. On tap, `POST http://<dot>:8768/ring` with
   `{"preset": name}` or `{"rgb": [r, g, b]}` and header
   `X-Jarvis-Token: <token Riley pasted once>`.
4. Show the returned `message` ("Ring colour set to …, sir.").
5. Keep the existing deep link to the real dashboard Ring page
   (`http://<dot>/#/voice/ring`) for brightness — brightness
   stays a Pinna dashboard setting; the picker changes colour
   only. Note the dashboard's own Colour row there is the idle
   light, a different thing; label the app card "Jarvis ring
   colour" so the two are not confused.

CORS is open on the ring service for the app page; the token is
what protects POST. If the app cannot store the token durably
(static page), Riley pastes it per session until the app gets
storage — say so in the app, do not fake it.

## Test steps (PC, then Dot)

1. Patcher on a clean Pinna v0.9.0 checkout (after orange sed):
   applies, second run says already applied, `just check` and
   `just web-check` pass. If an anchor fails, fix the anchor
   against v0.9.0 — do not weaken the check.
2. Build profile `update4`, seal locally, install over Wi-Fi as
   a Jarvis update (manual), slot marked Good.
3. On the Dot: `systemctl is-enabled jarvis-ring`,
   `curl 127.0.0.1:8768/ring/health` shows jarvis-orange.
4. `curl -X POST 127.0.0.1:8768/ring -d '{"preset":"pinna-blue"}'`
   → "Hey Jarvis" ring is blue within a second; ask a question
   and the spinning thinking ring is blue too; speaking is a
   lighter blue; volume arc blue. Back on jarvis-orange, thinking
   is exact 255,77,0. Mute the mics: ring is red. Force an
   error: red flashes. Timer arc stays amber.
5. Custom: `{"rgb":[0,255,128]}` works; `{"rgb":[0,256,0]}`,
   `{"rgb":["red",0,0]}` and unknown presets are refused and
   the colour does not change.
6. Restart the Dot: chosen colour is still there. Install the
   next Jarvis update: colour survives.
7. LAN mode: set host + token in `ring.json`, restart
   `jarvis-ring`, POST from the phone with the token works,
   without it returns 401, and removing the token while host is
   LAN makes the service refuse to start.
8. Rollback: previous slot still boots with its compiled colours
   (purple thinking if that slot is the run #8 Update 1 image);
   `ring.json` on /var is ignored by the old pinnad, harmless.
