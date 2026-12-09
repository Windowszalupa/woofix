"""woofix-update: a system update between two Snapper snapshots.

PLAN.md «Диск»: xbps has no pre-transaction hooks, so this program takes
the snapshots: `snapper create --type pre`, `xbps-install -u`, `snapper
create --type post`. Void's docs say xbps updates itself in a separate
transaction, so when xbps is among the updates it goes first. Kernels land
on /boot by themselves and Void's kernel hooks rebuild the GRUB menu.

`woofix-update --json` prints one JSON object per line for the window:
{"step": "pre", "state": "done", "number": "42"}, then {"done": true, ...}
or {"error": "..."}.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

SNAPPER_CONFIG = Path("/etc/snapper/configs/root")
MIN_BATTERY = 30  # PLAN.md: no update on battery below 30 %
KERNEL_RE = re.compile(r"linux\d+\.\d+")


def pending(dry_run: str) -> list[tuple[str, str, int]]:
    """(pkgver, action, download size) from `xbps-install -un`: one line per action,
    "<pkgver> <action> <arch> <repository> <installedsize> <downloadsize>"."""
    out = []
    for line in dry_run.splitlines():
        fields = line.split()
        if len(fields) == 6 and fields[5].isdigit():
            out.append((fields[0], fields[1], int(fields[5])))
    return out


def name_version(pkgver: str) -> tuple[str, str]:
    name, _, version = pkgver.rpartition("-")
    return name, version


def updates_xbps(packages: list[tuple[str, str, int]]) -> bool:
    return any(name_version(p[0])[0] == "xbps" for p in packages)


def summary(packages: list[tuple[str, str, int]]) -> dict:
    """What the window shows before the update."""
    rows = []
    for pkgver, _, _ in packages:
        name, version = name_version(pkgver)
        rows.append({"name": name, "version": version, "first": name == "xbps",
                     "kernel": bool(KERNEL_RE.fullmatch(name))})
    rows.sort(key=lambda r: (not r["first"], not r["kernel"], r["name"]))
    return {"packages": rows, "download": sum(p[2] for p in packages),
            "kernel": any(r["kernel"] for r in rows)}


def low_battery(root: Path = Path("/")) -> bool:
    """On battery, not charging, and below MIN_BATTERY percent."""
    supplies = root / "sys/class/power_supply"
    if not supplies.is_dir():
        return False
    mains = False
    low = False
    for dev in supplies.iterdir():
        kind = (dev / "type").read_text().strip() if (dev / "type").exists() else ""
        if kind == "Mains" and (dev / "online").exists():
            mains |= (dev / "online").read_text().strip() == "1"
        elif kind == "Battery" and (dev / "capacity").exists():
            charging = (dev / "status").exists() and (dev / "status").read_text().strip() == "Charging"
            low |= not charging and int((dev / "capacity").read_text()) < MIN_BATTERY
    return low and not mains


def sh(argv: list[str], capture: bool = False) -> tuple[int, str]:
    """Run a command with the terminal attached; capture=True collects stdout."""
    proc = subprocess.run(argv, stdout=subprocess.PIPE if capture else None, text=True)
    return proc.returncode, proc.stdout or ""


def snapshot(sh, kind: str, description: str, pre: str | None = None) -> str:
    argv = ["snapper", "-c", "root", "create", "-t", kind]
    if pre:
        argv += ["--pre-number", pre]
    argv += ["-p", "-c", "number", "-d", description]
    code, out = sh(argv, capture=True)
    return out.strip() if code == 0 else ""


def text(event: dict) -> None:
    """Console form of the events."""
    lines = {("sync", "start"): "Скачиваю список пакетов...",
             ("pre", "done"): "Снимок до обновления: {number}.",
             ("xbps", "start"): "Сначала обновляю xbps...",
             ("packages", "start"): "Обновляю пакеты...",
             ("post", "done"): "Снимок после обновления: {number}."}
    if "step" in event:
        line = lines.get((event["step"], event["state"]))
        if line:
            print(line.format(**event))
    elif "error" in event:
        print(event["error"])
    elif "done" in event:
        print("Обновлений нет, система свежая." if not event["count"] else "Готово.")
    elif "note" in event:
        print(event["note"])


def run(sh=sh, snapper_config: Path = SNAPPER_CONFIG, root: Path = Path("/"), say=text) -> int:
    def fail(message: str, code: int = 1) -> int:
        say({"error": message})
        return code

    if low_battery(root):
        return fail(f"Заряд ниже {MIN_BATTERY} %. Подключи зарядку и запусти обновление снова.")
    say({"step": "sync", "state": "start"})
    if sh(["xbps-install", "-S"])[0] != 0:
        return fail("Не получилось скачать список пакетов. Проверь интернет.")
    code, out = sh(["xbps-install", "-un"], capture=True)
    if code != 0:
        return fail("xbps не смог посчитать обновления.")
    packages = pending(out)
    say({"step": "sync", "state": "done", "count": len(packages)})
    if not packages:
        say({"done": True, "count": 0})
        return 0

    pre = ""
    if snapper_config.exists():
        say({"step": "pre", "state": "start"})
        pre = snapshot(sh, "pre", f"woofix-update: {len(packages)} пакетов")
        if not pre:
            return fail("Не получилось сделать снимок, обновление отменено.")
        say({"step": "pre", "state": "done", "number": pre})
    else:
        say({"note": "Снимки не настроены, обновляю без снимка."})

    code = 0
    if updates_xbps(packages):
        say({"step": "xbps", "state": "start"})
        code = sh(["xbps-install", "-yu", "xbps"])[0]
        if code == 0:
            say({"step": "xbps", "state": "done"})
    if code == 0:
        say({"step": "packages", "state": "start"})
        code = sh(["xbps-install", "-yu"])[0]
        if code == 0:
            say({"step": "packages", "state": "done"})
    if pre:
        say({"step": "post", "state": "start"})
        post = snapshot(sh, "post", "woofix-update", pre=pre)
        say({"step": "post", "state": "done", "number": post})
    if code != 0:
        return fail("Обновление не закончилось."
                    + (f" Систему до него хранит снимок {pre}." if pre else ""), code)
    say({"done": True, "count": len(packages)})
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if os.geteuid() != 0:
        print("Нужны права администратора: sudo woofix-update")
        return 2
    if "--json" in argv:
        # xbps and snapper write their own output to stdout; keep it off the JSON stream.
        out = os.fdopen(os.dup(1), "w", buffering=1)
        os.dup2(2, 1)
        return run(say=lambda e: print(json.dumps(e, ensure_ascii=False), file=out))
    return run()


if __name__ == "__main__":
    sys.exit(main())
