# Jarvis PC agent — private, Riley only

**Not in the buyer pack.** Buyers make their own app and their own
updates. This agent is how Riley's Jarvis Dot asks his PC to
download or update Steam / Epic games, and how progress gets back
to his phone app. Full design: `../docs/PRIVATE-GAME-DOWNLOADS.md`.

Tiny: one Python file, standard library only, no pip installs.
It never sees Steam/Epic passwords — it opens the launchers'
own protocol links (`steam://install/<appid>`,
`com.epicgames.launcher://apps/...`) and reads their local
manifest files for status.

## Set up on the PC (once, with Riley)

1. Install Python from python.org if it is not there
   (`python --version` in PowerShell).
2. Copy this `pc-agent/` folder somewhere stable, e.g.
   `C:\Jarvis\pc-agent\`.
3. Copy `pc-agent.example.json` to `pc-agent.json` beside
   `jarvis_pc_agent.py`. Set:
   - `token`: a long random string. In PowerShell:
     `[guid]::NewGuid().ToString() + [guid]::NewGuid().ToString()`
     The same value goes in `/var/lib/jarvis/games.json` on the
     Dot as `agent_token`. Never commit either file.
   - `steam_aliases`: game names Riley will say, to Steam appids
     (Apex Legends is already there as an example). Installed
     games resolve by name automatically; a new game needs an
     alias or its appid said out loud. No store scraping.
   - `epic_aliases`: name to Epic app name, if wanted.
   - `pc_mac`: the PC network adapter MAC, for the wake test
     helper. Wake itself is sent by the Dot.
4. Run it: `python jarvis_pc_agent.py`
   It refuses to start without a real token.
5. Windows Firewall will ask: allow it on **Private** networks
   only. Never port-forward port 8770; home LAN only.
6. Make it start with Windows: Task Scheduler > Create Basic
   Task > At log on > Start a program `python` with argument
   `C:\Jarvis\pc-agent\jarvis_pc_agent.py`, start in
   `C:\Jarvis\pc-agent`. (Or a shortcut in `shell:startup`.)
7. Keep Steam and Epic logged in on the PC. If a launcher wants
   a login, ownership check, or a click, it shows on the PC
   screen — the agent cannot click it and says so.

## Test from the PC itself

```powershell
$token = "paste-the-token"
Invoke-RestMethod http://127.0.0.1:8770/health -Headers @{"X-Jarvis-Token"=$token}
Invoke-RestMethod http://127.0.0.1:8770/status -Headers @{"X-Jarvis-Token"=$token}
```

Wake test from another computer on the home network:
`python wake_pc.py AA:BB:CC:DD:EE:FF` (the PC's MAC).
Wi-Fi wake from fully off is unreliable; Ethernet is the
reliable way, sleep wake may work and needs a test.

## Honest limits

- Steam install/update: real, via Steam itself. Progress comes
  from `appmanifest_*.acf` (bytes downloaded / to download).
- Epic: no silent remote install exists. The agent opens the
  Epic launcher link; Epic may need a click. Progress is an
  estimate at best and is labelled that way.
- "Update all" only covers Steam games Steam itself flags as
  needing an update, plus Steam's own auto-updates while it runs.
