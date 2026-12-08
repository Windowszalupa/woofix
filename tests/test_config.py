import pytest

from woofix_installer.config import InstallConfig, validate


def good(**over):
    data = dict(disk="/dev/sda", login="lana", password="secret1", hostname="lana-pc",
                fullname="Лана", accepted_terms=True)
    data.update(over)
    return InstallConfig(**data)


def test_good_config_has_no_errors():
    assert validate(good()) == {}


@pytest.mark.parametrize("login", ["", "Lana", "1lana", "la na", "лана", "a" * 33, "root", "anon"])
def test_bad_logins_are_rejected(login):
    assert "login" in validate(good(login=login))


@pytest.mark.parametrize("login", ["lana", "_svc", "a-b_c9", "a" * 32])
def test_good_logins_pass(login):
    assert "login" not in validate(good(login=login))


@pytest.mark.parametrize("host", ["", "-pc", "pc-", "Lana", "lana.pc", "a" * 64, "пк"])
def test_bad_hostnames_are_rejected(host):
    assert "hostname" in validate(good(hostname=host))


def test_short_password_is_rejected():
    assert "password" in validate(good(password="abc"))


def test_fullname_cannot_break_passwd_file():
    assert "fullname" in validate(good(fullname="a:b"))
    assert "fullname" in validate(good(fullname="a\nb"))


def test_encryption_needs_a_long_disk_password():
    assert "disk_password" in validate(good(encrypt=True, disk_password="short"))
    assert "disk_password" not in validate(good(encrypt=True, disk_password="long enough"))


def test_disk_must_be_one_the_helper_offers():
    assert "disk" in validate(good(disk="/dev/sdb"), disks={"/dev/sda"})
    assert "disk" not in validate(good(), disks={"/dev/sda"})


def test_unknown_timezone_and_set_are_rejected():
    errors = validate(good(timezone="Mars/Base", sets=["games", "nope"]),
                      timezones={"Europe/Moscow"}, sets={"games"})
    assert set(errors) >= {"timezone", "sets"}


def test_from_dict_refuses_unknown_fields():
    with pytest.raises(ValueError):
        InstallConfig.from_dict({"login": "lana", "shell_command": "rm -rf /"})


def test_round_trip():
    cfg = good(sets=["games"], encrypt=True, disk_password="long enough")
    assert InstallConfig.from_dict(cfg.to_dict()) == cfg


@pytest.mark.parametrize("keymap", ["de", "", "ru/;e touch /pwn;#", "us\n"])
def test_only_offered_keymaps_pass(keymap):
    assert "keymap" in validate(good(keymap=keymap))


@pytest.mark.parametrize("pw", ["secret\nroot:owned", "secret\r1", "sec\x00ret", "sec\x7fret"])
def test_user_password_cannot_carry_control_characters(pw):
    assert "password" in validate(good(password=pw))


def test_colon_is_fine_in_a_password():
    # chpasswd splits only at the first colon, the one after the login.
    assert "password" not in validate(good(password="a:b:c:d"))


@pytest.mark.parametrize("pw", ["longsecret\n2", "longsecret\t2"])
def test_disk_password_cannot_carry_control_characters(pw):
    assert "disk_password" in validate(good(encrypt=True, disk_password=pw))


@pytest.mark.parametrize("field, value", [
    ("sets", "games"), ("sets", [1]), ("encrypt", "false"), ("autologin", 1),
    ("login", ["lana"]), ("disk", None), ("password", 1234),
])
def test_from_dict_refuses_wrong_types(field, value):
    data = good().to_dict()
    data[field] = value
    with pytest.raises(ValueError):
        InstallConfig.from_dict(data)


def test_install_needs_accepted_terms():
    assert "accepted_terms" in validate(good(accepted_terms=False))


PARTS = {
    1: {"size": 100 * 1024 ** 2, "fstype": "vfat", "esp": True},
    5: {"size": 1024 ** 3, "fstype": "", "esp": True},
    6: {"size": 150 * 1024 ** 3, "fstype": "ext4", "esp": False},
    7: {"size": 68 * 1024 ** 3, "fstype": "", "esp": False},
    8: {"size": 10 * 1024 ** 3, "fstype": "", "esp": False},
}


def manual(**over):
    return good(**{"disk_mode": "manual", "boot_part": 5, "root_part": 7, **over})


def test_manual_with_root_and_boot_passes():
    assert validate(manual(), parts=PARTS) == {}
    assert validate(manual(home_part=6), parts=PARTS) == {}


def test_manual_needs_root_and_boot():
    errors = validate(good(disk_mode="manual"), parts=PARTS)
    assert "root_part" in errors and "boot_part" in errors


def test_manual_partition_cannot_serve_twice():
    assert "home_part" in validate(manual(home_part=7), parts=PARTS)
    assert "boot_part" in validate(manual(boot_part=7), parts=PARTS)


def test_manual_partitions_must_exist():
    assert "root_part" in validate(manual(root_part=9), parts=PARTS)


def test_manual_root_needs_20_gb():
    assert "root_part" in validate(manual(root_part=8), parts=PARTS)


def test_manual_boot_must_be_a_big_enough_efi_partition():
    assert "boot_part" in validate(manual(boot_part=1), parts=PARTS)   # 100 MB
    assert "boot_part" in validate(manual(boot_part=8, root_part=7), parts=PARTS)  # not EFI


def test_kept_home_needs_a_linux_filesystem():
    assert "home_part" in validate(manual(home_part=8), parts=PARTS)
    assert "home_part" not in validate(manual(home_part=8, keep_home=False), parts=PARTS)


def test_partition_numbers_must_be_integers():
    data = manual().to_dict()
    data["root_part"] = "7; rm -rf /"
    with pytest.raises(ValueError):
        InstallConfig.from_dict(data)
