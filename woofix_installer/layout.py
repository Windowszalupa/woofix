"""Partition plans as sfdisk(8) scripts.

Woofix layout (PLAN.md, «Диск»): a 1 GiB FAT32 partition for the kernels
and the bootloader, mounted at /boot, and the rest as Btrfs (optionally in
LUKS2). On UEFI the FAT partition is the ESP. On legacy BIOS it is an
XBOOTLDR partition and a 1 MiB BIOS boot partition for GRUB comes first.

Every start and size is in the disk's logical sectors and aligned to 1 MiB,
so the script is the exact layout and the tests can check it.
"""

from __future__ import annotations

from dataclasses import dataclass, field

ESP = "C12A7328-F81F-11D2-BA4B-00A0C93EC93B"
BIOS_BOOT = "21686148-6449-6E6F-744E-656564454649"
XBOOTLDR = "BC13C2FF-59E6-4262-A352-B275FD6F7172"
LINUX = "0FC63DAF-8483-4772-8E79-3D69D8477DE4"

MiB = 1024 ** 2
GiB = 1024 ** 3
BOOT_SIZE = 1 * GiB
MIN_ROOT = 20 * GiB


class LayoutError(Exception):
    """The disk cannot take this layout; the message is for the person."""


@dataclass
class Part:
    number: int
    start: int
    size: int
    type: str


@dataclass
class Disk:
    path: str
    size: int
    sector: int
    label: str | None  # "gpt", "dos" or None for an empty disk
    parts: list[Part] = field(default_factory=list)
    first_lba: int | None = None
    last_lba: int | None = None


@dataclass
class Layout:
    script: str
    append: bool
    boot: int
    root: int
    boot_start: int
    root_start: int
    bios_boot: int | None = None
    home: int | None = None
    home_start: int | None = None


def part_path(disk: str, number: int) -> str:
    """/dev/sda + 2 -> /dev/sda2; /dev/nvme0n1 + 2 -> /dev/nvme0n1p2."""
    sep = "p" if disk[-1].isdigit() else ""
    return f"{disk}{sep}{number}"


def _line(start: int, typ: str, name: str, size: int | None = None) -> str:
    size_part = f", size={size}" if size is not None else ""
    return f'start={start}{size_part}, type={typ}, name="{name}"'


def free_regions(disk: Disk) -> list[tuple[int, int]]:
    """Unpartitioned (first, last) sector ranges of a GPT disk, in order."""
    if disk.first_lba is None or disk.last_lba is None:
        return []
    regions = []
    cursor = disk.first_lba
    for part in sorted(disk.parts, key=lambda p: p.start):
        if part.start > cursor:
            regions.append((cursor, part.start - 1))
        cursor = max(cursor, part.start + part.size)
    if cursor <= disk.last_lba:
        regions.append((cursor, disk.last_lba))
    return regions


def plan(disk: Disk, mode: str, uefi: bool, picks: tuple[int, int, int] = (0, 0, 0)) -> Layout:
    """picks: (boot, root, home) partition numbers for mode "manual"."""
    align = MiB // disk.sector
    boot = BOOT_SIZE // disk.sector
    if mode == "erase":
        return _erase(disk, uefi, align, boot)
    if mode == "free":
        return _free(disk, uefi, align, boot)
    if mode == "manual":
        return _manual(disk, uefi, *picks)
    raise LayoutError(f"Неизвестный способ установки: {mode}")


def _erase(disk: Disk, uefi: bool, align: int, boot: int) -> Layout:
    if disk.size < BOOT_SIZE + MIN_ROOT + 2 * MiB:
        raise LayoutError("Диск меньше 22 ГБ, Woofix на него не поместится.")
    lines = ["label: gpt"]
    start = align
    bios_boot = None
    if not uefi:
        lines.append(_line(start, BIOS_BOOT, "BIOS boot", align))
        bios_boot = 1
        start += align
    boot_start = start
    lines.append(_line(start, ESP if uefi else XBOOTLDR, "Woofix boot", boot))
    start += boot
    lines.append(_line(start, LINUX, "Woofix"))
    first = 1 if uefi else 2
    return Layout(script="\n".join(lines) + "\n", append=False, boot=first, root=first + 1,
                  boot_start=boot_start, root_start=start, bios_boot=bios_boot)


def _free(disk: Disk, uefi: bool, align: int, boot: int) -> Layout:
    if not uefi:
        raise LayoutError("Рядом с другой системой Woofix ставится только в режиме UEFI.")
    if disk.label != "gpt":
        raise LayoutError("На диске таблица разделов MBR. Рядом с другой системой "
                          "Woofix ставится только на диск GPT.")
    need = boot + MIN_ROOT // disk.sector
    best = None
    for first, last in free_regions(disk):
        start = -(-first // align) * align
        end = (last + 1) // align * align  # exclusive, aligned down
        if end - start >= need and (best is None or end - start > best[1] - best[0]):
            best = (start, end)
    if best is None:
        raise LayoutError("На диске нет 21 ГБ свободного места одним куском. "
                          "Освободи место в другой системе и запусти установку снова.")
    start, end = best
    root_start = start + boot
    script = (_line(start, ESP, "Woofix boot", boot) + "\n"
              + _line(root_start, LINUX, "Woofix", end - root_start) + "\n")
    taken = {p.number for p in disk.parts}
    free_numbers = [n for n in range(1, 129) if n not in taken]
    return Layout(script=script, append=True, boot=free_numbers[0], root=free_numbers[1],
                  boot_start=start, root_start=root_start)


def _manual(disk: Disk, uefi: bool, boot: int, root: int, home: int) -> Layout:
    """Partitions the person made; nothing is written to the table."""
    if not uefi:
        raise LayoutError("Свои разделы можно выбрать только в режиме UEFI.")
    if disk.label != "gpt":
        raise LayoutError("Свои разделы можно выбрать только на диске GPT.")
    starts = {p.number: p.start for p in disk.parts}
    for number in (boot, root, home):
        if number and number not in starts:
            raise LayoutError(f"Раздела {number} больше нет на диске. "
                              "Нажми «Обновить список» и выбери разделы снова.")
    return Layout(script="", append=True, boot=boot, root=root,
                  boot_start=starts[boot], root_start=starts[root],
                  home=home or None, home_start=starts[home] if home else None)
