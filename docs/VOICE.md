# The Jarvis voice

Riley wants Jarvis on the Dot to sound like the Jarvis in the Marvel
films — Paul Bettany, British male, formal and calm.

## The legal line

There is no official MCU Jarvis voice, and no legal way to copy it:

- Do not sample Jarvis lines from the films. A short clip, a
  wallpaper MP4, or any other use is still sampling MCU audio.
- Do not clone Paul Bettany's voice from recordings. Cloning a real,
  identifiable person without consent is not allowed, and a
  community voice model that imitates him is not a licence.
  Riley shared one on Fish Audio
  (`fish.audio/m/612b878b113047d9a770c069c8b4fdfe`, "Jarvis (MCU)").
  It is a community clone, not official or licensed, and it only
  makes pre-recorded MP3/WAV clips — it cannot be Pinna's live voice.
  Do not use it in this build.

## What this build does instead

A similar British male voice, made new, in the same manner:

- **Live voice (answering questions):** ElevenLabs text-to-speech,
  speech model `eleven_multilingual_v2`, through Pinna's ElevenLabs
  preset. The voice itself is made on ElevenLabs at the weekend, one
  of two ways:
  1. **Voice Design (preferred):** describe the voice in words —
     British male, formal butler, calm, mid-range, unhurried — and
     ElevenLabs builds a new voice from the description. No
     recording of anyone is used.
  2. **A stock British male voice** from ElevenLabs' voice library,
     picked on the dashboard.
- **MP3 clips (fixed phrases):** the same voice, used to record the
  nine phrases in `overlay/mkosi.extra/usr/local/lib/jarvis/clips.toml`
  ("Yes, Mr Stark", "At your service, sir", and so on). The MP3s are
  made at the weekend and put in `/var/lib/jarvis/clips/` on the Dot.
  They are not in this repo.
- **Fallback:** if ElevenLabs is not set up at the weekend, Pinna's
  OpenAI preset can speak instead (model `tts-1`, voice picked on
  the dashboard). It is a different voice, and it needs an OpenAI key.

## What to check at the weekend

- The voice is British, male, formal and calm, and Riley likes it.
- It calls him "Mr Stark" / "sir" (that is the prompt, not the voice).
- It speaks at a calm pace. If it rushes, slow it down in the voice
  settings, or pick a slower voice.
- The voice id is written in the dashboard, not in this repo, and
  never committed with a key.
