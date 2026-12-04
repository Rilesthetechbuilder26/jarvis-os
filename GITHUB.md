# Publishing this repo to GitHub

Status: **not published yet.** Checked 2026-12-04 (UTC) on the build
machine: `gh` is installed, but `gh auth status` says "You are not
logged into any GitHub hosts." No repo was created, nothing was
pushed. Do not publish until Riley says to, and do not put any keys,
logins, passwords or serial numbers in the repo (see README.md).

## 1. Log in (on Riley's PC, at the weekend)

```sh
gh auth login
```

Pick GitHub.com, HTTPS, and log in with Riley's GitHub account in the
browser. If there is no GitHub account yet, make one first at
https://github.com/signup — it is free.

## 2. Create the repo (from this folder)

```sh
cd jarvis-os
gh repo create jarvis-os --public --source=. --remote=origin \
  --description "Jarvis OS: a custom voice-assistant OS for the Echo Dot (2nd gen), built on Pinna v0.5.0 — Hey Jarvis, British voice, Spotify, music games, Gemini brain"
```

Or, without `gh`, create an empty public repo called `jarvis-os` on
https://github.com/new (no README, no .gitignore, no licence — this
repo already has all three), then:

```sh
cd jarvis-os
git remote add origin https://github.com/<username>/jarvis-os.git
```

Replace `<username>` with Riley's GitHub username.

## 3. Push

```sh
git push -u origin main
```

## 4. Check

Open https://github.com/<username>/jarvis-os and check:

- README.md renders, and says "No flashable image was built" honestly.
- No file contains an API key, a Spotify login, a password, a serial
  number or a MAC address. Search the repo for `key`, `secret`,
  `password` and `token` before pushing if in doubt.
- The repo does not include the Pinna source tree. It only links to
  Pinna and carries the Jarvis overlay. The Pinna checkout lives
  beside this repo, not in it (see `.gitignore`).

## 5. Riley's build

Riley builds his own Jarvis OS in his own folder / repo. To compare
them at the weekend, use `docs/COMPARE.md` — the same tests, on the
same Dot, one build at a time. Do not flash both at once: there is
one Dot, and flashing erases the data partition each time, so back
up before each flash.

## Local git state

This folder is already a git repo (`git init`, one commit, branch
`main`), ready to push. There is no remote yet — that is deliberate.
Adding the remote and pushing is step 2–3 above.
