"""woofix-update: a system update between two Snapper snapshots.

PLAN.md «Диск»: xbps has no pre-transaction hooks, so this program takes
the snapshots: `snapper create --type pre`, `xbps-install -u`, `snapper
create --type post`. Void's docs say xbps updates itself in a separate
transaction, so when xbps is among the updates it goes first. Kernels land
on /boot by themselves and Void's kernel hooks rebuild the GRUB menu.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

SNAPPER_CONFIG = Path("/etc/snapper/configs/root")
MIN_BATTERY = 30  # PLAN.md: no update on battery below 30 %


def pending(dry_run: str) -> list[tuple[str, str]]:
    """(pkgver, action) from `xbps-install -un`: one line per action,
    "<pkgver> <action> <arch> <repository> <installedsize> <downloadsize>"."""
    out = []
    for line in dry_run.splitlines():
        fields = line.split()
        if len(fields) == 6:
            out.append((fields[0], fields[1]))
    return out


def updates_xbps(packages: list[tuple[str, str]]) -> bool:
    return any(pkgver.rsplit("-", 1)[0] == "xbps" for pkgver, _ in packages)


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


def run(sh=sh, snapper_config: Path = SNAPPER_CONFIG, root: Path = Path("/")) -> int:
    if low_battery(root):
        print(f"Заряд ниже {MIN_BATTERY} %. Подключи зарядку и запусти обновление снова.")
        return 1
    if sh(["xbps-install", "-S"])[0] != 0:
        print("Не получилось скачать список пакетов. Проверь интернет.")
        return 1
    code, out = sh(["xbps-install", "-un"], capture=True)
    packages = pending(out)
    if code != 0:
        print("xbps не смог посчитать обновления, подробности выше.")
        return 1
    if not packages:
        print("Обновлений нет, система свежая.")
        return 0
    print(f"Обновлений: {len(packages)}.")

    pre = ""
    if snapper_config.exists():
        pre = snapshot(sh, "pre", f"woofix-update: {len(packages)} пакетов")
        if not pre:
            print("Не получилось сделать снимок, обновление отменено.")
            return 1
        print(f"Снимок до обновления: {pre}.")
    else:
        print("Снимки не настроены, обновляю без снимка.")

    code = 0
    if updates_xbps(packages):
        code = sh(["xbps-install", "-yu", "xbps"])[0]
    if code == 0:
        code = sh(["xbps-install", "-yu"])[0]
    if pre:
        snapshot(sh, "post", "woofix-update", pre=pre)
    if code != 0:
        print("Обновление не закончилось."
              + (f" Систему до него хранит снимок {pre}." if pre else ""))
        return code
    print("Готово.")
    return 0


def main() -> int:
    if os.geteuid() != 0:
        print("Нужны права администратора: sudo woofix-update")
        return 2
    return run()


if __name__ == "__main__":
    sys.exit(main())
