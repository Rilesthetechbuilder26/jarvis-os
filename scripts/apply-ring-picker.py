#!/usr/bin/env python3
"""Apply the Jarvis ring colour picker patch to a Pinna checkout.

Update 4. Run from anywhere, pointing at the Pinna v0.9.0 checkout:

    python3 ../jarvis-os/scripts/apply-ring-picker.py .

(after the orange-ring sed in the GitHub workflow, so the compiled
default stays Jarvis orange 255,77,0 for listening/thinking/volume
and 255,128,0 for speaking. Riley asked on 2026-12-08 to change
the purple thinking ring; the already-built Update 1 artifact
(run #8) still has purple thinking and is not changed by this).

What it changes, with exact-anchor checks that fail loudly if
Pinna v0.9.0 differs from the reference this was written against
(v0.5.0 upstream read 2026-12-04; colour constants verified
unchanged in v0.9.0 on 2026-12-06 — VERIFY the leds.rs anchors
against the v0.9.0 checkout on Riley's PC / in CI before trusting
a build):

  crates/pinna-hal/src/anim.rs
    - adds `Palette { listening, thinking, speaking, volume }`,
      `Palette::from_base(rgb)` (speaking = base lightened toward
      white; the compiled default palette is unchanged), and
      `render_with(effect, t, palette)` / `speaking_with(level,
      colour)`. `render()` and `speaking()` keep their old
      behaviour exactly, so existing tests still mean the same.
    - listening, listening-direction, thinking, speaking, volume,
      boot and confirm-recording use the palette. Thinking is the
      exact chosen base colour (Jarvis orange 255,77,0 by default);
      its existing spinning-head motion, not a different hue, tells
      it apart from listening. Error/muted red, timer amber,
      notification yellow, pairing blue, calibration and confirm
      white are NOT recoloured: their meanings stay.

  crates/pinnad/src/leds.rs
    - `LedState` gains `ring_colour: Rgb` (default Jarvis orange
      255,77,0); frames render through `Palette::from_base`.
    - the LED loop re-reads /var/lib/jarvis/ring.json about once a
      second (the file jarvis-ring.service writes; see
      overlay/.../jarvis/ring.py) and applies a new colour live,
      no restart. A missing/unreadable/invalid file keeps the
      current colour. No new dependencies: the small JSON shape
      is scanned directly and every channel is range-checked.

Not patched: proto/dashboard (the dashboard Ring page still shows
brightness + the idle light colour; the phone app talks to
jarvis-ring.service instead — see docs/LED-RING.md), and
design/ring.ts (dashboard legend keeps showing the default
colours). A native dashboard colour row is a later, bigger patch
(proto + generated code + api.rs); do not claim it exists.

Idempotent: if the marker is already present it says so and
changes nothing. Never touches secrets, never flashes anything.
"""

import pathlib
import sys

MARKER = "Jarvis ring colour picker (Update 4)"


def replace_once(text, old, new, where):
    count = text.count(old)
    if count != 1:
        sys.exit(
            "%s: anchor found %d times, expected 1; Pinna changed, "
            "review before building:\n  %s" % (where, count, old.splitlines()[0])
        )
    return text.replace(old, new, 1)


def ensure_thinking_orange(text, where):
    """Compiled thinking colour: Riley's orange, never stock purple."""
    orange = "pub const THINKING: Rgb = Rgb::new(255, 77, 0);"
    purple = "pub const THINKING: Rgb = Rgb::new(168, 115, 239);"
    if orange in text and purple not in text:
        return text
    return replace_once(text, purple, orange, where)


def check_safety_colours(text, where):
    for anchor in [
        "pub const ERROR: Rgb = Rgb::new(239, 80, 80);",
        "pub const MUTED: Rgb = Rgb::new(255, 0, 0);",
        "pub const AMBER: Rgb = Rgb::new(255, 160, 0);",
    ]:
        if anchor not in text:
            sys.exit("%s: safety colour %s changed; refusing" % (where, anchor))


def patch_anim(path):
    text = path.read_text()
    where = "crates/pinna-hal/src/anim.rs"
    if MARKER in text:
        if "pub thinking: Rgb" in text and "spin(palette.thinking" in text:
            text = ensure_thinking_orange(text, where)
            check_safety_colours(text, where)
            path.write_text(text)
            print("anim.rs: ring picker + orange thinking already applied")
            return
        # Upgrade a checkout patched before orange thinking (2026-12-08).
        text = ensure_thinking_orange(text, where)
        for old, new in [
            ("pub struct Palette {\n    pub listening: Rgb,\n    pub speaking: Rgb,",
             "pub struct Palette {\n    pub listening: Rgb,\n    pub thinking: Rgb,\n    pub speaking: Rgb,"),
            ("        Self {\n            listening: base,\n            speaking:",
             "        Self {\n            listening: base,\n            thinking: base,\n            speaking:"),
            ("        Self {\n            listening: LISTENING,\n            speaking: SPEAKING,",
             "        Self {\n            listening: LISTENING,\n            thinking: THINKING,\n            speaking: SPEAKING,"),
            ("Effect::Thinking => spin(THINKING, t, 1.2, 5.0),",
             "Effect::Thinking => spin(palette.thinking, t, 1.2, 5.0),"),
        ]:
            text = replace_once(text, old, new, where)
        check_safety_colours(text, where)
        path.write_text(text)
        print("anim.rs: upgraded picker to orange/chosen thinking")
        return
    text = ensure_thinking_orange(text, where)

    palette = '''
/// %s: the main ring colours, chosen by Riley
/// from his phone and persisted in /var/lib/jarvis/ring.json.
/// Listening, thinking, speaking and volume follow the choice;
/// thinking keeps its spinning motion. Error/muted red, timer
/// amber and the other state colours keep their meanings.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Palette {
    pub listening: Rgb,
    pub thinking: Rgb,
    pub speaking: Rgb,
    pub volume: Rgb,
}

impl Palette {
    /// The palette for a chosen base colour. Speaking is the base
    /// lightened a quarter of the way to white, so it still reads
    /// differently from listening. The compiled default colour
    /// keeps the exact stock/Jarvis speaking colour.
    pub fn from_base(base: Rgb) -> Self {
        if base == LISTENING {
            return Self::default();
        }
        let lighten = |c: u8| c + (255 - c) / 4;
        Self {
            listening: base,
            thinking: base,
            speaking: Rgb::new(lighten(base.r), lighten(base.g), lighten(base.b)),
            volume: base,
        }
    }
}

impl Default for Palette {
    fn default() -> Self {
        Self {
            listening: LISTENING,
            thinking: THINKING,
            speaking: SPEAKING,
            volume: VOLUME,
        }
    }
}
''' % MARKER
    text = replace_once(
        text,
        "pub const CONFIRM: Rgb = Rgb::new(255, 255, 255);\n",
        "pub const CONFIRM: Rgb = Rgb::new(255, 255, 255);\n" + palette,
        where,
    )
    text = replace_once(
        text,
        "pub fn render(effect: Effect, t: Duration) -> Frame {\n    match effect {",
        "pub fn render(effect: Effect, t: Duration) -> Frame {\n"
        "    render_with(effect, t, Palette::default())\n"
        "}\n\n"
        "pub fn render_with(effect: Effect, t: Duration, palette: Palette) -> Frame {\n"
        "    match effect {",
        where,
    )
    for old, new in [
        ("Effect::Listening => solid(LISTENING.scaled(",
         "Effect::Listening => solid(palette.listening.scaled("),
        ("Effect::ListeningAt(azimuth) => direction(LISTENING,",
         "Effect::ListeningAt(azimuth) => direction(palette.listening,"),
        ("Effect::Thinking => spin(THINKING, t, 1.2, 5.0),",
         "Effect::Thinking => spin(palette.thinking, t, 1.2, 5.0),"),
        ("Effect::Speaking => solid(SPEAKING.scaled(",
         "Effect::Speaking => solid(palette.speaking.scaled("),
        ("arc(VOLUME, f32::from(level.min(100)) / 100.0)",
         "arc(palette.volume, f32::from(level.min(100)) / 100.0)"),
        ("spin(LISTENING, t, 0.6, 6.0)",
         "spin(palette.listening, t, 0.6, 6.0)"),
        ("Effect::ConfirmRecording => spin(LISTENING, t, 3.0, 4.0),",
         "Effect::ConfirmRecording => spin(palette.listening, t, 3.0, 4.0),"),
    ]:
        text = replace_once(text, old, new, where)
    text = replace_once(
        text,
        "pub fn speaking(level: f32) -> Frame {\n"
        "    solid(SPEAKING.scaled(0.25 + 0.75 * level.clamp(0.0, 1.0)))\n"
        "}",
        "pub fn speaking(level: f32) -> Frame {\n"
        "    speaking_with(level, SPEAKING)\n"
        "}\n\n"
        "/// The speaking ring in a chosen colour (Update 4 palette).\n"
        "pub fn speaking_with(level: f32, colour: Rgb) -> Frame {\n"
        "    solid(colour.scaled(0.25 + 0.75 * level.clamp(0.0, 1.0)))\n"
        "}",
        where,
    )
    # Safety colours must be untouched.
    check_safety_colours(text, where)
    path.write_text(text)
    print("anim.rs: palette + render_with applied; orange thinking; "
          "error/muted red and timer amber untouched")


def patch_leds(path):
    text = path.read_text()
    if MARKER in text:
        print("leds.rs: ring picker already applied")
        return
    where = "crates/pinnad/src/leds.rs"

    text = replace_once(
        text,
        "use pinna_hal::anim::{Effect, render, speaking, speech_level};",
        "use pinna_hal::anim::{\n"
        "    Effect, Palette, render, render_with, speaking, speaking_with, speech_level,\n"
        "};",
        where,
    )
    text = replace_once(
        text,
        "    /// Overall ring brightness 0..=100 (\"LED brightness\" number).\n"
        "    pub brightness: u8,\n"
        "}",
        "    /// Overall ring brightness 0..=100 (\"LED brightness\" number).\n"
        "    pub brightness: u8,\n"
        "    /// %s: main ring colour chosen from the\n"
        "    /// phone, persisted in /var/lib/jarvis/ring.json.\n"
        "    pub ring_colour: Rgb,\n"
        "}" % MARKER,
        where,
    )
    text = replace_once(
        text,
        "            notification: false,\n            brightness: 100,\n        }",
        "            notification: false,\n"
        "            brightness: 100,\n"
        "            ring_colour: Rgb::new(255, 77, 0),\n"
        "        }",
        where,
    )
    # Every frame renders through the chosen palette. The speaking
    # shortcut first, then the generic render calls in
    # unscaled_frame only (tests below keep using render()).
    text = replace_once(
        text,
        ") -> Frame {\n    if let Some((effect, since)) = state.overlay {",
        ") -> Frame {\n"
        "    let palette = Palette::from_base(state.ring_colour);\n"
        "    if let Some((effect, since)) = state.overlay {",
        where,
    )
    text = replace_once(
        text,
        "    if let (Effect::Speaking, Some(level)) = (state.base, speech) {\n"
        "        return speaking(level);\n"
        "    }",
        "    if let (Effect::Speaking, Some(level)) = (state.base, speech) {\n"
        "        return speaking_with(level, palette.speaking);\n"
        "    }",
        where,
    )
    head, sep, tail = text.partition("#[cfg(test)]")
    if not sep:
        sys.exit("%s: test module marker not found; review" % where)
    for old, new in [
        ("return render(effect, t);", "return render_with(effect, t, palette);"),
        ("render(Effect::Boot, t)", "render_with(Effect::Boot, t, palette)"),
        ("render(Effect::Timer(frac), t)",
         "render_with(Effect::Timer(frac), t, palette)"),
        ("render(Effect::Notification, t)",
         "render_with(Effect::Notification, t, palette)"),
        ("render(Effect::Equalizer(*bands), t)",
         "render_with(Effect::Equalizer(*bands), t, palette)"),
        ("render(Effect::Idle, t)", "render_with(Effect::Idle, t, palette)"),
        ("other => render(other, t),",
         "other => render_with(other, t, palette),"),
    ]:
        head = replace_once(head, old, new, where)
    text = head + sep + tail

    reader = '''
/// %s: the colour Riley chose, from the file
/// jarvis-ring.service writes. Scanned directly (no new
/// dependencies); every channel must be 0..=255. `None` keeps the
/// current colour: missing file, bad shape, out of range.
fn read_ring_colour() -> Option<Rgb> {
    let text = std::fs::read_to_string("/var/lib/jarvis/ring.json").ok()?;
    let after = text.split("\\"rgb\\"").nth(1)?;
    let inside = after.split('[').nth(1)?.split(']').next()?;
    let mut channels = [0u8; 3];
    let mut parts = inside.split(',');
    for channel in &mut channels {
        let value: u16 = parts.next()?.trim().parse().ok()?;
        *channel = u8::try_from(value).ok()?;
    }
    if parts.next().is_some() {
        return None;
    }
    Some(Rgb::new(channels[0], channels[1], channels[2]))
}

''' % MARKER
    text = replace_once(
        text,
        "/// Drive the ring from `state`",
        reader + "/// Drive the ring from `state`",
        where,
    )
    text = replace_once(
        text,
        "    let mut tick = tokio::time::interval(Duration::from_millis(33));",
        "    let mut tick = tokio::time::interval(Duration::from_millis(33));\n"
        "    let mut ticks: u32 = 0;",
        where,
    )
    text = replace_once(
        text,
        "        let now = Instant::now();\n"
        "        let bands = music.as_ref().and_then(|m| m.at(now));",
        "        // Update 4: pick up a colour chosen on the phone, about\n"
        "        // once a second, without restarting pinnad.\n"
        "        ticks = ticks.wrapping_add(1);\n"
        "        if ticks % 30 == 0 {\n"
        "            if let Some(colour) = read_ring_colour() {\n"
        "                current.ring_colour = colour;\n"
        "            }\n"
        "        }\n"
        "        let now = Instant::now();\n"
        "        let bands = music.as_ref().and_then(|m| m.at(now));",
        where,
    )
    path.write_text(text)
    print("leds.rs: ring_colour state + ring.json polling applied")


def main(argv):
    if len(argv) != 2:
        print("usage: apply-ring-picker.py <pinna-checkout>", file=sys.stderr)
        return 2
    root = pathlib.Path(argv[1])
    anim = root / "crates/pinna-hal/src/anim.rs"
    leds = root / "crates/pinnad/src/leds.rs"
    for path in (anim, leds):
        if not path.is_file():
            print("not found: %s (run against a Pinna checkout)" % path,
                  file=sys.stderr)
            return 1
    patch_anim(anim)
    patch_leds(leds)
    print("Ring colour picker patch applied. Next: just check, then build.")
    print("Verify against Pinna v0.9.0 before trusting the image.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
