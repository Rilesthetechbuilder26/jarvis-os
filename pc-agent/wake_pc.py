#!/usr/bin/env python3
# Wake-on-LAN helper — PRIVATE, Riley only. Not in the buyer pack.
#
# Sends a Wake-on-LAN magic packet to Riley's PC. Normally the Dot
# does this (games.py) before a download; this copy is for testing
# from another computer on the home network.
#
#   python wake_pc.py AA:BB:CC:DD:EE:FF
#   python wake_pc.py            (reads pc_mac from pc-agent.json)
#
# Honest limit: Riley's PC is on Wi-Fi, not Ethernet. Waking from
# fully off over Wi-Fi is unreliable and usually does not work;
# an Ethernet cable is the reliable way. Waking from sleep may
# work and needs a test. The PC also needs Wake-on-LAN enabled
# in its BIOS/UEFI and network adapter settings.

"""Send a Wake-on-LAN magic packet. Standard library only."""

import json
import re
import socket
import sys
from pathlib import Path


def magic_packet(mac):
    cleaned = re.sub(r"[^0-9A-Fa-f]", "", mac or "")
    if len(cleaned) != 12:
        raise ValueError(
            "That MAC address is not right: expected 12 hex "
            "digits like AA:BB:CC:DD:EE:FF.")
    raw = bytes.fromhex(cleaned)
    return b"\xff" * 6 + raw * 16


def send_wake(mac, broadcast="255.255.255.255", port=9):
    packet = magic_packet(mac)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        try:
            sock.setsockopt(socket.SOL_SOCKET,
                            socket.SO_BROADCAST, 1)
        except OSError:
            pass  # unicast test targets do not need it
        sock.sendto(packet, (broadcast, int(port)))
    return packet


def main(argv):
    mac = argv[1] if len(argv) > 1 else ""
    broadcast = argv[2] if len(argv) > 2 else "255.255.255.255"
    if not mac:
        cfg_path = Path(__file__).resolve().parent / "pc-agent.json"
        if cfg_path.is_file():
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            mac = cfg.get("pc_mac") or ""
            broadcast = cfg.get("wol_broadcast") or broadcast
    if not mac or "REPLACE" in mac:
        print("Give the PC MAC address, or set pc_mac in "
              "pc-agent.json. Example: python wake_pc.py "
              "AA:BB:CC:DD:EE:FF", file=sys.stderr)
        return 1
    send_wake(mac, broadcast)
    print("Wake packet sent to %s via %s. Wi-Fi wake from fully "
          "off is unreliable; Ethernet is the reliable way."
          % (mac, broadcast))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
