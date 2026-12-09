# Private game downloads — Riley only (Private Update G)

**Private. Not in the buyer pack, not in the buyer guide.**
Buyers make their own phone app and build their own updates;
this one is Riley's: "Hey Jarvis, download this game" to his PC
while he is out, with progress in his phone app. Wake-on-LAN is
his too. Public numbering does not change: Update 2 Spotify +
music game, Update 3 movies, Update 4 ring colour. This is
**Private Update G**, a Wi-Fi update for Riley's Dot only, after
Update 1 is flashed by USB.

Status: written and smoke-tested with fake manifests/endpoints,
**untested on the Dot and on Riley's PC**. Nothing pushed,
nothing flashed.

## How it works

```
Riley: "Hey Jarvis, download Apex Legends on Steam"
  Dot (jarvis-games, localhost 8769)
    -> PC asleep? Wake-on-LAN magic packet, wait for agent
    -> PC agent (pc-agent/, LAN 8770, token)
         -> steam://install/1172470  (Steam does the download)
         -> reads appmanifest_*.acf for progress
  Jarvis: "Steam is installing Apex Legends on your PC, sir."
Phone app: GET http://<dot>:8769/games/progress (app token)
  -> jobs, percent, Steam games busy, plain message
```

- **Dot side:** `overlay/.../jarvis/games.py` +
  `games_server.py` + `jarvis-games.service`, localhost 8769
  like the other tools. Config/secrets only in
  `/var/lib/jarvis/games.json` on the Dot (mode 600); example
  `config/games-example.json`, placeholders only.
- **PC side:** `pc-agent/jarvis_pc_agent.py`, one standard-
  library Python file (tens of KB, no pip installs), LAN 8770,
  token required on every call. Config `pc-agent.json` on the
  PC only (gitignored); example `pc-agent/pc-agent.example.json`.
  Setup: `pc-agent/README.md`.
- **Wake:** `games.py` sends the magic packet; `pc-agent/
  wake_pc.py` is the same sender for testing from another
  computer. MAC address is config, never in this repo.
- **No passwords anywhere.** Steam/Epic stay logged in on the
  PC; the agent opens their protocol links and reads local
  manifests. No store scraping, no Google Drive.

## What Riley can say (once tool wiring is verified on the Dot)

- "Hey Jarvis, download Apex Legends on Steam."
- "Hey Jarvis, update Apex Legends on Steam."
- "Hey Jarvis, update all my Steam games."
- "Hey Jarvis, download <game> on Epic." (launcher opens; may
  need a click — Jarvis says so)
- "Hey Jarvis, how is the download going?"
- "Hey Jarvis, wake my PC."

Endpoints behind the voice tool (localhost 8769):
`POST /games/download`, `POST /games/update`,
`POST /games/list`, `POST /games/wake`,
`GET /games/status`, `GET /games/progress`,
`GET /games/health`. Every answer carries a short spoken
`message`. The pinnad/Gemini tool wiring that calls these is
the same PC/Dot test step as the movies/ring tools — verify
the exact Pinna v0.9.0 mechanism before relying on it.

## Phone app progress contract (Riley's app only)

1. In `/var/lib/jarvis/games.json` set `"app_host": "0.0.0.0"`
   and a long random `"app_token"` (different from the PC agent
   token). The Dot service refuses LAN binding without it.
2. App polls `GET http://<dot>:8769/games/progress` with header
   `X-Jarvis-Token: <app_token>` (Riley pastes it once; a static
   app page may not store it durably — say so, do not fake it).
3. Show `message`, then `jobs[]` (platform, game, state,
   percent where known) and `steam_active[]` (game, percent,
   bytes). `pc_awake: false` means the PC did not answer —
   show that plainly instead of spinning forever.
4. The app never gets the PC agent token and never talks to
   the PC directly; the Dot is the only bridge.

## Steam — real, with two honest edges

- Install: `steam://install/<appid>`; update/check:
  `steam://validate/<appid>` (Steam checks, repairs, fetches
  any update). "Update all" validates every installed game
  Steam flags `update required`; Steam also auto-updates while
  it runs.
- Progress: parsed from `steamapps/appmanifest_*.acf`
  (`BytesDownloaded` / `BytesToDownload`, `StateFlags`) across
  every library in `libraryfolders.vdf`. Percent is real;
  state labels are best-effort (Steam does not publish the
  flag table).
- Name to appid: installed games by name, plus
  `steam_aliases` in `pc-agent.json` (Apex Legends 1172470 is
  the example). A brand-new game with no alias: Jarvis asks
  for the appid / an alias to be added. No scraping.
- If the game is not owned, Steam is logged out, or Steam
  wants a first-time confirm, that shows on the PC screen.
  The agent cannot click it and does not pretend it did.

## Epic — honest limits

Epic has no silent remote-install API. The agent opens
`com.epicgames.launcher://apps/<app_name>?action=install`
(or `action=launch` to check updates, since Epic updates on
launch). Epic may need a click, a login, or ownership on the
PC. Installed games are read from
`%ProgramData%\Epic\EpicGamesLauncher\Data\Manifests\*.item`;
there is no trustworthy live progress file, so Epic percent
is unknown/estimated and job state stays
`launcher-opened-unverified` until the manifest proves the
game is installed. "Update all" on Epic is refused plainly;
name one game.

## Wake-on-LAN — honest limits

Riley's PC is on Wi-Fi, not Ethernet. Waking from fully off
over Wi-Fi is unreliable and usually fails; an Ethernet cable
is the reliable way. Waking from sleep may work and needs a
test. The PC also needs Wake-on-LAN enabled in BIOS/UEFI and
in the network adapter settings, and the Dot needs the PC's
MAC in `games.json`. If the PC does not answer after the wake
wait (default 90 seconds), Jarvis says so and suggests
Ethernet or leaving the PC asleep instead of off. Status
checks never wake the PC just to ask.

## Security

- Two different long random tokens: Dot↔PC agent, phone↔Dot.
  Both live only in mode-600 config on the Dot / PC, never in
  this repo, an image, or chat.
- LAN only. Never port-forward 8769 or 8770. Windows Firewall:
  allow the agent on Private networks only.
- Reserve the PC's LAN address in the router if possible, so
  `pc_host` does not drift.
- Before any buyer pack is assembled, strip this feature:
  `pc-agent/`, `games.py`, `games_server.py`,
  `jarvis-games.service`, `config/games-example.json`, this
  doc, and the prompt sentence. The workflow already keeps
  the service disabled in buyer-safe profiles (below), but
  the code must not ship to buyers either.

## Build / profile

The systemd preset ships `jarvis-games` **disabled**. Only the
GitHub Actions workflow profile **`private`** enables it
(full + ring patch + games on) and verifies the preset;
`update1`, `update4` and `full` fail loudly if it is ever
enabled there. Private builds are signed with Riley's key and
delivered as his own Wi-Fi update, never published to buyers.

## Setup steps (with Riley, after Update 1)

1. PC: copy `pc-agent/` to the PC, make `pc-agent.json` from
   the example, set token + aliases + MAC, run the agent,
   allow Private-network firewall, add log-on start
   (`pc-agent/README.md`).
2. PC: Steam and Epic logged in; test `/health` and `/status`
   from the PC itself with the token.
3. Dot: write `/var/lib/jarvis/games.json` (PC address, agent
   token, MAC; app host/token if the phone app should read
   progress), mode 600.
4. Build Private Update G (workflow profile `private`), sign
   on Riley's PC, install over Wi-Fi manually, restart.
5. Verify on the Dot: `systemctl is-enabled jarvis-games`
   says enabled, `curl -s 127.0.0.1:8769/games/health` answers.
6. Voice tests below, one at a time.

## Test steps

1. PC on, agent running: "Hey Jarvis, how is the download
   going?" → plain status, no wake packet needed.
2. "Hey Jarvis, update Apex Legends on Steam." → Steam opens
   on the PC, checks/updates; progress percent moves in
   `/games/progress` and the phone app.
3. Small free Steam game by alias: download starts; unplug
   nothing; watch percent reach 100 and state become done.
4. Unknown game name → Jarvis asks for appid/alias, nothing
   fake-installed.
5. Epic installed game update → launcher opens, Jarvis says
   it may need a click; state stays unverified until manifest
   confirms.
6. PC asleep: "Hey Jarvis, wake my PC." → packet sent; note
   honestly whether Wi-Fi sleep-wake worked. PC fully off:
   expect failure over Wi-Fi; Ethernet test if a cable is run.
7. Wrong token from phone app → 401 plain message; LAN
   binding without app token → service refuses to start.
8. Rollback: previous slot has no games service enabled;
   Jarvis still answers normally.
