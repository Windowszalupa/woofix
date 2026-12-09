"""What this computer has: disks, memory, firmware, power, network.

Parsers take the JSON of lsblk(8) and sfdisk(8) and a root path for /proc
and /sys, so the tests feed them recorded samples. The run_* helpers call
the real tools.
"""

from __future__ import annotations

import json
import socket
import subprocess
from pathlib import Path

from .layout import ESP, Disk, Part

LIVE_LABEL = "WOOFIX_LIVE"
LSBLK_COLUMNS = ("NAME,PATH,SIZE,TYPE,RO,ROTA,MODEL,FSTYPE,LABEL,MOUNTPOINTS,PTTYPE,LOG-SEC,"
                 "PARTN,PARTTYPE")
SECURE_BOOT_VAR = "SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c"


def _tree(dev: dict):
    yield dev
    for child in dev.get("children") or []:
        yield from _tree(child)


def candidate_disks(lsblk: dict) -> list[dict]:
    """Disks Woofix may be installed on, with what is on them now.

    Skipped: read-only and non-disk devices, zram, the live USB (any
    partition labelled WOOFIX_LIVE) and disks with something mounted.
    """
    out = []
    for dev in lsblk.get("blockdevices", []):
        if dev.get("type") != "disk" or dev.get("ro") or dev["name"].startswith(("zram", "loop")):
            continue
        nodes = list(_tree(dev))
        if any(n.get("label") == LIVE_LABEL for n in nodes):
            continue
        if any(m for n in nodes for m in (n.get("mountpoints") or []) if m):
            continue
        fstypes = {n.get("fstype") for n in nodes}
        systems = []
        if "ntfs" in fstypes or "BitLocker" in fstypes:
            systems.append("Windows")
        if fstypes & {"ext4", "btrfs", "xfs", "f2fs"}:
            systems.append("Linux")
        out.append({
            "path": dev["path"],
            "size": dev["size"],
            "model": (dev.get("model") or "").strip(),
            "sector": dev.get("log-sec") or 512,
            "ssd": not dev.get("rota"),
            "table": dev.get("pttype"),
            "systems": systems,
        })
    return out


def partitions(lsblk: dict, disk: str) -> list[dict]:
    """Partitions of one disk from lsblk: number, size, filesystem, ESP or not."""
    dev = next((d for d in lsblk.get("blockdevices", []) if d["path"] == disk), None)
    if dev is None:
        return []
    return [{"number": p["partn"], "path": p["path"], "size": p["size"],
             "fstype": p.get("fstype") or "", "label": p.get("label") or "",
             "esp": (p.get("parttype") or "").upper() == ESP}
            for p in dev.get("children") or [] if p.get("type") == "part"]


def disk_from_sfdisk(sfdisk: dict | None, size: int, path: str | None = None,
                     sector: int = 512) -> Disk:
    """Disk from `sfdisk -J` output; None means the disk has no table."""
    if sfdisk is None:
        return Disk(path=path or "", size=size, sector=sector, label=None)
    table = sfdisk["partitiontable"]
    parts = []
    for p in table.get("partitions", []):
        digits = ""
        for ch in reversed(p["node"]):
            if not ch.isdigit():
                break
            digits = ch + digits
        parts.append(Part(number=int(digits), start=p["start"], size=p["size"], type=p["type"]))
    return Disk(path=table["device"], size=size, sector=table.get("sectorsize", sector),
                label=table["label"], parts=parts,
                first_lba=table.get("firstlba"), last_lba=table.get("lastlba"))


def mem_total(root: Path = Path("/")) -> int:
    for line in (root / "proc/meminfo").read_text().splitlines():
        if line.startswith("MemTotal:"):
            return int(line.split()[1]) * 1024
    raise ValueError("no MemTotal in /proc/meminfo")


def uefi_bits(root: Path = Path("/")) -> int | None:
    """64 or 32 for UEFI firmware, None for legacy BIOS."""
    efi = root / "sys/firmware/efi"
    if not efi.is_dir():
        return None
    size = efi / "fw_platform_size"
    return int(size.read_text()) if size.exists() else 64


def secure_boot(root: Path = Path("/")) -> bool:
    # efivarfs: 4 bytes of attributes, then the value; 1 means enabled.
    var = root / "sys/firmware/efi/efivars" / SECURE_BOOT_VAR
    try:
        data = var.read_bytes()
    except OSError:
        return False
    return len(data) >= 5 and data[4] == 1


def on_battery(root: Path = Path("/")) -> bool:
    """True when there is a battery and no mains adapter is online."""
    supplies = root / "sys/class/power_supply"
    if not supplies.is_dir():
        return False
    battery = mains_online = False
    for dev in supplies.iterdir():
        kind = (dev / "type").read_text().strip() if (dev / "type").exists() else ""
        if kind == "Battery":
            battery = True
        elif kind == "Mains" and (dev / "online").exists():
            mains_online |= (dev / "online").read_text().strip() == "1"
    return battery and not mains_online


def timezones(zoneinfo: Path = Path("/usr/share/zoneinfo")) -> list[str]:
    """Zone names from tzdata's zone1970.tab, the list meant for choosing a zone."""
    zones = {line.split("\t")[2] for line in (zoneinfo / "zone1970.tab").read_text().splitlines()
             if line and not line.startswith("#")}
    return sorted(zones)


def online(host: str = "repo-default.voidlinux.org", port: int = 443, timeout: float = 3) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def run_lsblk() -> dict:
    out = subprocess.run(["lsblk", "-J", "-b", "-o", LSBLK_COLUMNS],
                         check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def run_sfdisk(path: str, size: int, sector: int) -> Disk:
    proc = subprocess.run(["sfdisk", "-J", path], capture_output=True, text=True)
    # sfdisk exits 1 with no output when the disk has no partition table.
    data = json.loads(proc.stdout) if proc.returncode == 0 and proc.stdout.strip() else None
    return disk_from_sfdisk(data, size=size, path=path, sector=sector)
