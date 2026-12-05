# LED ring — orange main colour

Riley chose orange (Iron Man gold-orange, matching his PC RGB) as the
main ring colour instead of blue (2026-12-05).

## Where colours live in Pinna v0.9.0

Checked 2026-12-06 against tag `v0.9.0`
(`f028e0a218ffce2ee75377689289ad7465e59fa1`), read-only:

- `crates/pinna-hal/src/anim.rs`, top of file — colour constants:
  `LISTENING (72,185,255)` blue, `SPEAKING (90,220,230)` cyan,
  `THINKING (168,115,239)` purple, `ERROR (239,80,80)`,
  `MUTED (255,0,0)`, `AMBER (255,160,0)` (timer),
  `VOLUME (120,200,255)`, `NOTIFICATION (255,215,0)`,
  `PAIRING (0,90,255)`, `CONFIRM`/`SETUP` white.
  These values are unchanged from v0.5.0; v0.9.0 only added the
  white `SETUP` arc. Idle is ring-off.
- `design/ring.ts` — `LED` object mirrors `anim.rs`. Pinna's
  AGENTS.md says change both in the same commit, and
  `design/ring.test.ts` mirrors the tests.
- Brightness is a dashboard setting (`led_brightness`, 0–100);
  there is no colour picker in stock Pinna.

## Orange plan (patch, not applied)

`patches/0001-orange-ring.patch` changes, in both files:

- `LISTENING` → `(255,128,0)` orange. This also recolours the
  listening-direction cue and `ConfirmRecording`, which reuse it.
- `SPEAKING` → `(255,170,40)` lighter gold-orange, so speaking
  still reads differently from listening.
- `VOLUME` → `(255,140,0)`.

Kept as-is on purpose: `ERROR`/`MUTED` red (safety meaning),
`THINKING` purple (thinking still distinct), `AMBER` timer
`(255,160,0)` — note this is now close to speaking orange; if
timers get confusing on the device, move `AMBER` or speaking.
`PAIRING` stays Bluetooth blue, `CONFIRM`/`SETUP` stay white.

Apply on Riley's PC in the Pinna v0.9.0 checkout, then run
`just check` and `just web-check` (ring tests) before `just all`.
Untested on hardware until then.
