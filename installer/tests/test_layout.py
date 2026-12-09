import pytest

from woofix_installer.layout import (
    BIOS_BOOT, ESP, LINUX, XBOOTLDR, Disk, LayoutError, Part, free_regions, part_path, plan,
)

GiB = 1024 ** 3
MiB = 1024 ** 2


def disk(size=100 * GiB, sector=512, label="gpt", parts=()):
    return Disk(path="/dev/sda", size=size, sector=sector, label=label, parts=list(parts),
                first_lba=2048 if label == "gpt" else None,
                last_lba=size // sector - 34 if label == "gpt" else None)


def test_part_path_handles_nvme_and_sata():
    assert part_path("/dev/sda", 2) == "/dev/sda2"
    assert part_path("/dev/nvme0n1", 2) == "/dev/nvme0n1p2"
    assert part_path("/dev/mmcblk0", 1) == "/dev/mmcblk0p1"


def test_erase_uefi_makes_esp_and_root():
    lay = plan(disk(), mode="erase", uefi=True)
    assert lay.script == (
        "label: gpt\n"
        f"start=2048, size={GiB // 512}, type={ESP}, name=\"Woofix boot\"\n"
        f"start={2048 + GiB // 512}, type={LINUX}, name=\"Woofix\"\n"
    )
    assert (lay.boot, lay.root, lay.bios_boot) == (1, 2, None)
    assert lay.append is False


def test_erase_bios_adds_bios_boot_and_xbootldr():
    lay = plan(disk(), mode="erase", uefi=False)
    one_mib = MiB // 512
    assert lay.script.splitlines() == [
        "label: gpt",
        f"start=2048, size={one_mib}, type={BIOS_BOOT}, name=\"BIOS boot\"",
        f"start={2048 + one_mib}, size={GiB // 512}, type={XBOOTLDR}, name=\"Woofix boot\"",
        f"start={2048 + one_mib + GiB // 512}, type={LINUX}, name=\"Woofix\"",
    ]
    assert (lay.bios_boot, lay.boot, lay.root) == (1, 2, 3)


def test_4k_sectors_keep_1mib_alignment():
    lay = plan(disk(sector=4096), mode="erase", uefi=True)
    first = lay.script.splitlines()[1]
    assert first.startswith(f"start=256, size={GiB // 4096},")


def test_erase_refuses_small_disk():
    with pytest.raises(LayoutError):
        plan(disk(size=16 * GiB), mode="erase", uefi=True)


def windows_disk():
    s = 512
    esp = Part(number=1, start=2048, size=100 * MiB // s, type=ESP)
    msr = Part(number=2, start=esp.start + esp.size, size=16 * MiB // s, type="E3C9E316-0B5C-4DB8-817D-F92DF00215AE")
    win = Part(number=3, start=msr.start + msr.size, size=150 * GiB // s, type="EBD0A0A2-B9E5-4433-87C0-68B6B72699C7")
    return disk(size=500 * GiB, parts=[esp, msr, win]), win


def test_free_regions_finds_space_after_windows():
    d, win = windows_disk()
    regions = free_regions(d)
    assert regions[-1][0] == win.start + win.size
    assert regions[-1][1] == d.last_lba


def test_free_mode_appends_into_largest_gap():
    d, win = windows_disk()
    lay = plan(d, mode="free", uefi=True)
    assert lay.append is True
    lines = lay.script.splitlines()
    assert len(lines) == 2
    boot_start = int(lines[0].split(",")[0].split("=")[1])
    assert boot_start >= win.start + win.size and boot_start % 2048 == 0
    assert f"type={ESP}" in lines[0] and f"type={LINUX}" in lines[1]
    root_start = int(lines[1].split(",")[0].split("=")[1])
    root_size = int(lines[1].split(",")[1].split("=")[1])
    assert root_start + root_size - 1 <= d.last_lba
    assert root_size % 2048 == 0
    assert (lay.boot, lay.root) == (4, 5)


def test_free_mode_needs_uefi_gpt_and_enough_space():
    d, _ = windows_disk()
    with pytest.raises(LayoutError):
        plan(d, mode="free", uefi=False)
    with pytest.raises(LayoutError):
        plan(disk(label="dos"), mode="free", uefi=True)
    full = disk(size=40 * GiB, parts=[Part(number=1, start=2048, size=30 * GiB // 512, type=LINUX)])
    with pytest.raises(LayoutError):
        plan(full, mode="free", uefi=True)


def test_free_mode_skips_numbers_already_taken():
    d, _ = windows_disk()
    d.parts.append(Part(number=7, start=d.last_lba - 1000, size=1000, type=LINUX))
    lay = plan(d, mode="free", uefi=True)
    assert (lay.boot, lay.root) == (4, 5)


def manual_disk():
    return disk(parts=[Part(1, 2048, 204800, ESP), Part(5, 4_000_000, 2_097_152, ESP),
                       Part(6, 7_000_000, 40_000_000, LINUX), Part(7, 50_000_000, 60_000_000, LINUX)])


def test_manual_uses_the_chosen_partitions_and_writes_no_table():
    lay = plan(manual_disk(), mode="manual", uefi=True, picks=(5, 7, 6))
    assert lay.script == ""
    assert (lay.boot, lay.root, lay.home) == (5, 7, 6)
    assert (lay.boot_start, lay.root_start, lay.home_start) == (4_000_000, 50_000_000, 7_000_000)


def test_manual_without_home():
    lay = plan(manual_disk(), mode="manual", uefi=True, picks=(5, 7, 0))
    assert lay.home is None


def test_manual_needs_uefi_and_gpt():
    with pytest.raises(LayoutError):
        plan(manual_disk(), mode="manual", uefi=False, picks=(5, 7, 0))
    with pytest.raises(LayoutError):
        plan(disk(label="dos"), mode="manual", uefi=True, picks=(1, 2, 0))


def test_manual_partition_that_vanished_stops_the_install():
    with pytest.raises(LayoutError):
        plan(manual_disk(), mode="manual", uefi=True, picks=(5, 9, 0))
