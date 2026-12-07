#!/usr/bin/env python3
"""Build (and optionally sign) a Jarvis Wi-Fi update manifest.

Jarvis updates, not Pinna updates: the Dot checks
https://rilesthetechbuilder26.github.io/jarvis-os/manifest.json
(GitHub Pages) and downloads the root/boot images from GitHub
Releases at the absolute HTTPS URLs inside the manifest.

Example, on Riley's PC after `just release`:

  python3 scripts/make-jarvis-manifest.py \
      --version 0.9.2 \
      --summary "Jarvis update 2: Spotify and the music game, Mr Stark." \
      --notes-url https://github.com/Rilesthetechbuilder26/jarvis-os/releases/tag/jarvis-v0.9.2 \
      --root-file ~/pinna/build/release/pinna-0.9.2.root.img \
      --root-url https://github.com/Rilesthetechbuilder26/jarvis-os/releases/download/jarvis-v0.9.2/pinna-0.9.2.root.img \
      --boot-file ~/pinna/build/release/pinna-boot.img \
      --boot-url https://github.com/Rilesthetechbuilder26/jarvis-os/releases/download/jarvis-v0.9.2/pinna-boot.img \
      --previous updates/manifest.json \
      --out updates/out/manifest.json

Safety checks: version must be newer than --previous (if given),
image/notes URLs must be absolute HTTPS, summary <= 255 chars,
no secret-looking values, and an existing --out file is never
overwritten without --force-overwrite-published.

Signing: this script never embeds or reads a key itself. Pass
--sign-cmd with Pinna's own signing command from the v0.9.0
checkout, using {manifest}, {sig} and {key} placeholders, e.g.
  --key ~/pinna/secrets/release.key \
  --sign-cmd '<verified pinna-image sign command> {manifest} {sig} {key}'
Verify that exact command on Riley's PC before the first release.
Never hand-edit manifest.json after signing.
"""

import argparse
import hashlib
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

SECRET_HINTS = ("release.key", "api_key", "apikey", "password", "token=", "secret")


def fail(msg):
    print("ERROR: " + msg, file=sys.stderr)
    return 1


def version_key(version):
    """Sort key for 0.9.2 and 0.9.1-dev.202612071200.g1a2b3c4 alike."""
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?", version)
    if not m:
        raise ValueError("not a version like 0.9.2: %r" % version)
    major, minor, patch, pre = m.groups()
    # A plain release sorts after its own -dev prereleases.
    return (int(major), int(minor), int(patch), pre is None, pre or "")


def check_https(url, what):
    p = urlparse(url)
    if p.scheme != "https" or not p.netloc:
        raise ValueError("%s must be an absolute HTTPS URL: %r" % (what, url))
    if any(h in url.lower() for h in SECRET_HINTS):
        raise ValueError("%s looks like it carries a secret; refusing" % what)


def file_entry(path, url):
    data = Path(path).expanduser()
    if not data.is_file() or data.stat().st_size == 0:
        raise ValueError("image file missing or empty: %s" % data)
    h = hashlib.sha256()
    with open(data, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return {"url": url, "size": data.stat().st_size, "sha256": h.hexdigest()}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--version", required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--notes-url", required=True)
    ap.add_argument("--root-file", required=True)
    ap.add_argument("--root-url", required=True)
    ap.add_argument("--boot-file", required=True)
    ap.add_argument("--boot-url", required=True)
    ap.add_argument("--boot-level", type=int, default=1)
    ap.add_argument("--previous", help="published manifest.json; new version must be newer")
    ap.add_argument("--out", default="updates/out/manifest.json")
    ap.add_argument("--force-overwrite-published", action="store_true",
                    help="allow replacing an existing --out manifest")
    ap.add_argument("--key", default="~/pinna/secrets/release.key",
                    help="signing key path on Riley's PC (never in this repo)")
    ap.add_argument("--sign-cmd",
                    help="verified Pinna signing command with {manifest} {sig} {key}")
    args = ap.parse_args(argv)

    try:
        if len(args.summary) > 255:
            raise ValueError("summary is over 255 characters")
        if any(h in args.summary.lower() for h in SECRET_HINTS):
            raise ValueError("summary looks like it carries a secret; refusing")
        check_https(args.notes_url, "notes-url")
        check_https(args.root_url, "root-url")
        check_https(args.boot_url, "boot-url")
        new_key = version_key(args.version)
        if args.previous:
            prev = json.loads(Path(args.previous).expanduser().read_text())
            if new_key <= version_key(prev["version"]):
                raise ValueError(
                    "version %s is not newer than published %s; versions always go up"
                    % (args.version, prev["version"]))
        manifest = {
            "version": args.version,
            "channel": "stable",
            "summary": args.summary,
            "notes_url": args.notes_url,
            "requires": {"boot_level": args.boot_level, "models": ["echo-dot-2"]},
            "root": file_entry(args.root_file, args.root_url),
            "boot": file_entry(args.boot_file, args.boot_url),
        }
    except (ValueError, KeyError, json.JSONDecodeError) as e:
        return fail(str(e))

    out = Path(args.out).expanduser()
    if out.exists() and not args.force_overwrite_published:
        return fail("%s already exists; refusing to overwrite a published "
                    "manifest without --force-overwrite-published" % out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print("Wrote %s (Jarvis %s)" % (out, args.version))

    if args.sign_cmd:
        sig = out.with_name(out.name + ".sig")
        cmd = args.sign_cmd.format(manifest=str(out), sig=str(sig),
                                   key=str(Path(args.key).expanduser()))
        print("Signing with Pinna tooling on this PC; key stays on this PC.")
        result = subprocess.run(shlex.split(cmd))
        if result.returncode != 0 or not sig.is_file():
            return fail("signing failed; do not publish an unsigned manifest")
        print("Wrote %s" % sig)
    else:
        print("Not signed: pass --sign-cmd with the verified Pinna signing "
              "command and --key ~/pinna/secrets/release.key on Riley's PC. "
              "Do not publish until manifest.json.sig exists beside it.")
    print("Publish order: GitHub Release images first, Pages manifest + .sig last.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
