from woofix_installer.config import InstallConfig
from woofix_installer.layout import GiB, Disk, plan
from woofix_installer.steps import (
    TARGET, Ctx, fstab_text, grub_defaults, install_steps, sddm_autologin,
)


def cfg(**over):
    data = dict(disk="/dev/sda", login="lana", password="pw-secret-1", hostname="lana-pc",
                fullname="Лана", keymap="ru", timezone="Europe/Moscow")
    data.update(over)
    return InstallConfig(**data)


def ctx(uefi=64, ssd=True, **over):
    c = cfg(**over)
    disk = Disk(path=c.disk, size=100 * GiB, sector=512, label=None)
    return Ctx(cfg=c, layout=plan(disk, mode="erase", uefi=uefi is not None), uefi_bits=uefi,
               ssd=ssd, kernel="6.18.67_1")


def argvs(steps):
    return [s.argv for s in steps if s.argv]


def find(steps, *head):
    return [s for s in steps if s.argv and s.argv[:len(head)] == list(head)]


def test_no_secret_ever_lands_in_argv_or_title():
    c = ctx(encrypt=True, disk_password="disk-secret-9")
    for step in install_steps(c):
        text = " ".join(step.argv or []) + step.title
        assert "pw-secret-1" not in text and "disk-secret-9" not in text


def test_secrets_go_through_stdin_and_are_marked():
    steps = install_steps(ctx(encrypt=True, disk_password="disk-secret-9"))
    fed = [s for s in steps if s.input]
    assert fed and all(s.secret for s in fed if "secret" in s.input)
    chpasswd = [s for s in steps if s.argv and "chpasswd" in s.argv]
    assert chpasswd[0].input == "lana:pw-secret-1\n" and chpasswd[0].secret


def test_erase_wipes_then_partitions_with_the_layout_script():
    c = ctx()
    steps = install_steps(c)
    wipe = find(steps, "wipefs")
    part = find(steps, "sfdisk")
    assert wipe[0].argv == ["wipefs", "--all", "/dev/sda"]
    assert part[0].input == c.layout.script
    assert steps.index(wipe[0]) < steps.index(part[0])


def test_free_mode_never_wipes_and_appends():
    c = cfg(disk_mode="free")
    from woofix_installer.layout import ESP, Part
    disk = Disk(path="/dev/sda", size=500 * GiB, sector=512, label="gpt", first_lba=2048,
                last_lba=500 * GiB // 512 - 34,
                parts=[Part(number=1, start=2048, size=204800, type=ESP)])
    lay = plan(disk, mode="free", uefi=True)
    steps = install_steps(Ctx(cfg=c, layout=lay, uefi_bits=64, ssd=True, kernel="6.18.67_1"))
    assert not find(steps, "wipefs")
    assert "--append" in find(steps, "sfdisk")[0].argv


def test_encryption_formats_luks2_and_opens_it():
    steps = install_steps(ctx(encrypt=True, disk_password="disk-secret-9"))
    fmt = find(steps, "cryptsetup", "luksFormat")[0]
    assert "--type" in fmt.argv and fmt.argv[fmt.argv.index("--type") + 1] == "luks2"
    assert fmt.input == "disk-secret-9"
    opened = find(steps, "cryptsetup", "open")[0]
    assert opened.argv[-1] == "woofix"
    assert find(steps, "mkfs.btrfs")[0].argv[-1] == "/dev/mapper/woofix"


def test_btrfs_subvolumes_from_the_plan():
    steps = install_steps(ctx())
    made = [s.argv[-1] for s in find(steps, "btrfs", "subvolume", "create")]
    assert made == [f"{TARGET}/{v}" for v in ("@", "@home", "@snapshots", "@log", "@cache")]
    root_mount = [s for s in find(steps, "mount") if s.argv[-1] == TARGET and "-o" in s.argv][0]
    assert "subvol=@,compress=zstd:1,noatime,discard=async" in root_mount.argv


def test_hdd_gets_no_discard():
    steps = install_steps(ctx(ssd=False))
    assert not any("discard=async" in " ".join(a) for a in argvs(steps))


def test_grub_targets_follow_firmware():
    uefi = find(install_steps(ctx(uefi=64)), "chroot", TARGET, "grub-install")[0].argv
    assert "--target=x86_64-efi" in uefi and "--efi-directory=/boot" in uefi
    assert "--bootloader-id=Woofix" in uefi
    efi32 = find(install_steps(ctx(uefi=32)), "chroot", TARGET, "grub-install")[0].argv
    assert "--target=i386-efi" in efi32
    bios = find(install_steps(ctx(uefi=None)), "chroot", TARGET, "grub-install")[0].argv
    assert bios[-2:] == ["--target=i386-pc", "/dev/sda"]


def test_live_leftovers_are_removed():
    steps = install_steps(ctx())
    removed = {p for s in steps if s.kind == "remove" for p in s.paths}
    for path in ("/etc/sudoers.d/99-void-live", "/etc/polkit-1/rules.d/void-live.rules",
                 "/etc/xdg/kscreenlockerrc", "/etc/xdg/powerdevilrc", "/etc/default/live.conf",
                 "/etc/issue", "/etc/sddm.conf", "/etc/skel/Desktop/woofix-installer.desktop"):
        assert path in removed
    assert find(steps, "chroot", TARGET, "userdel", "-r", "anon")


def test_user_is_created_in_wheel_and_root_is_locked():
    steps = install_steps(ctx())
    add = find(steps, "chroot", TARGET, "useradd")[0].argv
    groups = add[add.index("-G") + 1].split(",")
    assert "wheel" in groups and add[-1] == "lana" and "Лана" in add
    assert find(steps, "chroot", TARGET, "passwd", "-l", "root")


def test_fstab_uses_uuids_and_subvolumes():
    text = fstab_text(root_uuid="R", boot_uuid="B", ssd=True)
    assert "UUID=R / btrfs subvol=@,compress=zstd:1,noatime,discard=async 0 0" in text
    assert "UUID=R /home btrfs subvol=@home," in text
    assert "UUID=R /.snapshots btrfs subvol=@snapshots," in text
    assert "UUID=B /boot vfat defaults,umask=0077 0 2" in text
    assert "tmpfs /tmp tmpfs defaults,nosuid,nodev 0 0" in text


def test_grub_defaults_brand_splash_and_luks():
    void = ('GRUB_DEFAULT=0\nGRUB_DISTRIBUTOR="Void"\n'
            'GRUB_CMDLINE_LINUX_DEFAULT="loglevel=4"\n')
    out = grub_defaults(void, luks_uuid="L")
    assert 'GRUB_DISTRIBUTOR="Woofix"' in out
    assert 'GRUB_CMDLINE_LINUX_DEFAULT="loglevel=4 quiet splash rd.luks.uuid=L"' in out
    assert grub_defaults(void, luks_uuid=None).count("rd.luks") == 0


def test_autologin_conf():
    assert sddm_autologin("lana", "kde") == "[Autologin]\nUser=lana\nSession=plasma.desktop\n"


def test_set_repositories_come_before_their_packages():
    c = ctx()
    c.repos, c.packages = ["void-repo-nonfree"], ["steam"]
    steps = install_steps(c)
    repo = find(steps, "chroot", TARGET, "xbps-install", "-Sy", "void-repo-nonfree")[0]
    pkg = find(steps, "chroot", TARGET, "xbps-install", "-Sy", "steam")[0]
    assert steps.index(repo) < steps.index(pkg)


def test_live_files_go_before_the_user_is_created():
    steps = install_steps(ctx())
    remove = next(i for i, s in enumerate(steps) if s.kind == "remove")
    useradd = steps.index(find(steps, "chroot", TARGET, "useradd")[0])
    assert remove < useradd


def rc_conf_edits(steps):
    return [s.argv[2] for s in find(steps, "sed", "-i") if s.argv[-1] == f"{TARGET}/etc/rc.conf"]


def test_russian_console_gets_a_cyrillic_font():
    edits = rc_conf_edits(install_steps(ctx(language="ru")))
    assert any('FONT="cyr-sun16"' in e for e in edits)


def test_english_console_keeps_the_default_font():
    edits = rc_conf_edits(install_steps(ctx(language="en")))
    assert not any("FONT=" in e for e in edits)


def test_every_install_gets_its_own_machine_id():
    # dbus writes machine-id when the ISO is built, so every copy shares it.
    steps = install_steps(ctx())
    remove = next(s for s in steps if s.kind == "remove")
    assert {"/etc/machine-id", "/var/lib/dbus/machine-id"} <= set(remove.paths)
    gen = steps.index(find(steps, "chroot", TARGET, "dbus-uuidgen", "--ensure")[0])
    assert steps.index(remove) < gen
