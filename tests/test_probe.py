import json
from pathlib import Path

from woofix_installer.layout import ESP
from woofix_installer.probe import (
    candidate_disks, disk_from_sfdisk, mem_total, on_battery, secure_boot, timezones, uefi_bits,
)

DATA = Path(__file__).parent / "data"


def load(name):
    return json.loads((DATA / name).read_text())


def test_candidates_skip_cdrom_zram_and_mounted_disks():
    # In the VM sample the only disk holds the running system (vda1 on /).
    assert candidate_disks(load("lsblk-vm.json")) == []


def test_candidates_list_an_unmounted_disk():
    data = load("lsblk-vm.json")
    vda = data["blockdevices"][2]
    vda["children"][0]["mountpoints"] = []
    disks = candidate_disks(data)
    assert [d["path"] for d in disks] == ["/dev/vda"]
    assert disks[0]["size"] == 21474836480
    assert disks[0]["systems"] == ["Linux"]


def test_candidates_skip_the_live_usb():
    data = load("lsblk-vm.json")
    vda = data["blockdevices"][2]
    vda["children"][0].update(mountpoints=[], label="WOOFIX_LIVE")
    assert candidate_disks(data) == []


def test_windows_is_recognised_by_ntfs():
    data = load("lsblk-vm.json")
    vda = data["blockdevices"][2]
    vda["children"][0].update(mountpoints=[], fstype="ntfs")
    assert candidate_disks(data)[0]["systems"] == ["Windows"]


def test_gpt_sample_becomes_disk():
    d = disk_from_sfdisk(load("sfdisk-gpt.json"), size=60 * 1024 ** 3)
    assert (d.label, d.sector, d.first_lba, d.last_lba) == ("gpt", 512, 2048, 125829086)
    assert [p.number for p in d.parts] == [1, 2, 3]
    assert d.parts[0].type == ESP and d.parts[0].start == 2048 and d.parts[0].size == 204800


def test_dos_sample_has_no_gpt_bounds():
    d = disk_from_sfdisk(load("sfdisk-dos.json"), size=20 * 1024 ** 3)
    assert d.label == "dos" and d.first_lba is None and d.parts[0].type == "83"


def test_empty_disk_without_table():
    d = disk_from_sfdisk(None, size=10, path="/dev/sdb")
    assert d.label is None and d.parts == [] and d.path == "/dev/sdb"


def test_sysfs_readers(tmp_path):
    (tmp_path / "proc").mkdir()
    (tmp_path / "proc/meminfo").write_text("MemTotal:       16314712 kB\nMemFree: 1 kB\n")
    assert mem_total(tmp_path) == 16314712 * 1024

    assert uefi_bits(tmp_path) is None
    efi = tmp_path / "sys/firmware/efi"
    efi.mkdir(parents=True)
    (efi / "fw_platform_size").write_text("64\n")
    assert uefi_bits(tmp_path) == 64

    assert secure_boot(tmp_path) is False
    var = efi / "efivars"
    var.mkdir()
    (var / "SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c").write_bytes(b"\x06\x00\x00\x00\x01")
    assert secure_boot(tmp_path) is True

    ps = tmp_path / "sys/class/power_supply"
    (ps / "AC").mkdir(parents=True)
    (ps / "AC/type").write_text("Mains\n")
    (ps / "AC/online").write_text("0\n")
    (ps / "BAT0").mkdir()
    (ps / "BAT0/type").write_text("Battery\n")
    assert on_battery(tmp_path) is True
    (ps / "AC/online").write_text("1\n")
    assert on_battery(tmp_path) is False


def test_candidates_carry_the_logical_sector_size():
    data = load("lsblk-vm.json")
    vda = data["blockdevices"][2]
    vda["children"][0]["mountpoints"] = []
    vda["log-sec"] = 4096
    assert candidate_disks(data)[0]["sector"] == 4096


def test_empty_4k_disk_keeps_its_sector_size():
    assert disk_from_sfdisk(None, size=10, path="/dev/sdb", sector=4096).sector == 4096


def test_timezones_come_from_zone1970_tab(tmp_path):
    (tmp_path / "zone1970.tab").write_text(
        "# comment\nRU\t+5545+03735\tEurope/Moscow\tMSK+00\nDE,DK\t+5230+01322\tEurope/Berlin\n")
    assert timezones(tmp_path) == ["Europe/Berlin", "Europe/Moscow"]
