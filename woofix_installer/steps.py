"""The installation as a list of steps.

install_steps() turns a checked config and a partition plan into data:
commands, files to write and a few actions the helper carries out itself
(copying the live system, mounting the API filesystems for chroot, values
known only after formatting such as UUIDs). Nothing here touches a disk,
so the tests read the whole installation.

The order follows void-installer's Local install (copy the live image,
remove live leftovers, configure, bootloader), with Woofix's disk layout:
Btrfs subvolumes, an optional LUKS2 container and the kernels on the FAT
boot partition at /boot (PLAN.md, «Диск»).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .config import USER_GROUPS, InstallConfig
from .layout import Layout, part_path
from .terms import INSTALLED as TERMS_PATH, TEXT as TERMS

TARGET = "/mnt/woofix"
MAPPER = "woofix"
SUBVOLUMES = {"@": "", "@home": "home", "@snapshots": ".snapshots", "@log": "var/log",
              "@cache": "var/cache"}
# PLAN.md «Диск»: 10 snapshots around updates and 5 daily ones. The timeline
# runs from snapper's /etc/cron.hourly script, so cronie must be running.
SNAPPER_LIMITS = (
    "NUMBER_LIMIT=10", "NUMBER_LIMIT_IMPORTANT=10", "TIMELINE_CREATE=yes",
    "TIMELINE_LIMIT_HOURLY=0", "TIMELINE_LIMIT_DAILY=5", "TIMELINE_LIMIT_WEEKLY=0",
    "TIMELINE_LIMIT_MONTHLY=0", "TIMELINE_LIMIT_QUARTERLY=0", "TIMELINE_LIMIT_YEARLY=0",
)
LOCALES = {"ru": "ru_RU.UTF-8", "en": "en_US.UTF-8"}
SESSIONS = {"kde": "plasma.desktop"}

# Files the live system adds (void-mklive's adduser.sh, mkiso.sh and our
# rootfs/) that must not reach the installed system.
LIVE_FILES = (
    "/etc/motd", "/etc/issue", "/etc/sddm.conf", "/etc/default/live.conf",
    "/etc/sudoers.d/99-void-live", "/etc/polkit-1/rules.d/void-live.rules",
    "/etc/xdg/kscreenlockerrc", "/etc/xdg/powerdevilrc",
    "/usr/bin/void-installer", "/usr/sbin/void-installer",
    "/etc/skel/Desktop/woofix-installer.desktop",
    # dbus writes machine-id while the ISO is built, so every copy would share
    # it; dbus-uuidgen(1) says two systems must never have the same one.
    "/etc/machine-id", "/var/lib/dbus/machine-id",
)
LIVE_PACKAGES = ("dialog", "xtools-minimal", "xmirror", "woofix-installer")


@dataclass
class Step:
    title: str
    kind: str = "run"            # run, write, remove, copy_rootfs, bind, unbind, fstab, grub
    argv: list[str] | None = None
    input: str | None = None     # fed to stdin
    secret: bool = False         # input is a password: never log it
    path: str | None = None      # write: path inside the target
    content: str | None = None
    mode: int = 0o644
    paths: tuple[str, ...] = ()  # remove: paths inside the target
    weight: int = 1              # share of the progress bar
    may_fail: bool = False


@dataclass
class Ctx:
    cfg: InstallConfig
    layout: Layout
    uefi_bits: int | None
    ssd: bool
    kernel: str
    repos: list[str] = field(default_factory=list)
    packages: list[str] = field(default_factory=list)
    home_fs: str | None = None  # filesystem of a separate /home partition

    @property
    def boot(self) -> str:
        return part_path(self.cfg.disk, self.layout.boot)

    @property
    def root_part(self) -> str:
        return part_path(self.cfg.disk, self.layout.root)

    @property
    def home(self) -> str | None:
        return part_path(self.cfg.disk, self.layout.home) if self.layout.home else None

    @property
    def subvolumes(self) -> dict[str, str]:
        if self.layout.home:
            return {k: v for k, v in SUBVOLUMES.items() if v != "home"}
        return SUBVOLUMES

    @property
    def root_dev(self) -> str:
        return f"/dev/mapper/{MAPPER}" if self.cfg.encrypt else self.root_part


def mount_options(subvol: str, ssd: bool) -> str:
    opts = f"subvol={subvol},compress=zstd:1,noatime"
    return opts + ",discard=async" if ssd else opts


def fstab_text(root_uuid: str, boot_uuid: str, ssd: bool,
               home: tuple[str, str] | None = None) -> str:
    """home: (uuid, fstype) of a separate /home partition."""
    lines = ["# <device> <mount point> <type> <options> <dump> <pass>"]
    for subvol, where in SUBVOLUMES.items():
        if home and where == "home":
            continue
        lines.append(f"UUID={root_uuid} /{where} btrfs {mount_options(subvol, ssd)} 0 0")
    if home:
        lines.append(f"UUID={home[0]} /home {home[1]} defaults,nosuid,nodev 0 2")
    lines.append(f"UUID={boot_uuid} /boot vfat defaults,umask=0077 0 2")
    lines.append("tmpfs /tmp tmpfs defaults,nosuid,nodev 0 0")
    return "\n".join(lines) + "\n"


def grub_defaults(text: str, luks_uuid: str | None) -> str:
    """Woofix name in the boot menu, the splash, and the LUKS volume to open."""
    extra = " quiet splash" + (f" rd.luks.uuid={luks_uuid}" if luks_uuid else "")
    text = re.sub(r"(?m)^#?GRUB_DISTRIBUTOR=.*$", 'GRUB_DISTRIBUTOR="Woofix"', text)
    return re.sub(r'(?m)^(GRUB_CMDLINE_LINUX_DEFAULT="[^"]*)"', lambda m: m.group(1) + extra + '"',
                  text)


def sddm_autologin(login: str, desktop: str) -> str:
    return f"[Autologin]\nUser={login}\nSession={SESSIONS[desktop]}\n"


def chroot(*argv: str) -> list[str]:
    return ["chroot", TARGET, *argv]


def install_steps(ctx: Ctx) -> list[Step]:
    cfg, lay = ctx.cfg, ctx.layout
    s: list[Step] = []
    add = s.append

    # Disk
    # Manual mode has no script: the person made the partitions.
    if not lay.append:
        add(Step("Очищаю диск", argv=["wipefs", "--all", cfg.disk]))
        add(Step("Размечаю диск", argv=["sfdisk", "--wipe", "always", cfg.disk], input=lay.script))
    elif lay.script:
        add(Step("Добавляю разделы Woofix", argv=["sfdisk", "--append", cfg.disk],
                 input=lay.script))
    add(Step("Жду, пока система увидит разделы", argv=["udevadm", "settle"]))
    add(Step("Проверяю новые разделы", kind="verify_parts"))
    add(Step("Форматирую раздел загрузки",
             argv=["mkfs.vfat", "-F", "32", "-n", "WOOFIXBOOT", ctx.boot]))
    if cfg.encrypt:
        add(Step("Шифрую диск", argv=["cryptsetup", "luksFormat", "--type", "luks2",
                                      "--batch-mode", "--key-file=-", ctx.root_part],
                 input=cfg.disk_password, secret=True, weight=3))
        add(Step("Открываю зашифрованный диск",
                 argv=["cryptsetup", "open", "--key-file=-", ctx.root_part, MAPPER],
                 input=cfg.disk_password, secret=True, weight=2))
    add(Step("Создаю файловую систему Btrfs",
             argv=["mkfs.btrfs", "--force", "--label", "Woofix", ctx.root_dev]))
    if ctx.home and not cfg.keep_home:
        add(Step("Форматирую раздел /home",
                 argv=["mkfs.btrfs", "--force", "--label", "Home", ctx.home]))

    # Subvolumes, then the final mounts
    add(Step("Создаю подтома", argv=["mount", ctx.root_dev, TARGET]))
    for subvol in ctx.subvolumes:
        add(Step(f"Подтом {subvol}", argv=["btrfs", "subvolume", "create", f"{TARGET}/{subvol}"]))
    add(Step("Подключаю подтома", argv=["umount", TARGET]))
    for subvol, where in ctx.subvolumes.items():
        point = f"{TARGET}/{where}".rstrip("/")
        if where:
            add(Step(f"Папка /{where}", argv=["mkdir", "-p", point]))
        add(Step(f"Подключаю /{where}",
                 argv=["mount", "-o", mount_options(subvol, ctx.ssd), ctx.root_dev, point]))
    if ctx.home:
        add(Step("Подключаю /home", argv=["mkdir", "-p", f"{TARGET}/home"]))
        add(Step("Подключаю /home", argv=["mount", ctx.home, f"{TARGET}/home"]))
    add(Step("Подключаю раздел загрузки", argv=["mkdir", "-p", f"{TARGET}/boot"]))
    add(Step("Подключаю раздел загрузки", argv=["mount", ctx.boot, f"{TARGET}/boot"]))

    # System
    add(Step("Копирую систему", kind="copy_rootfs", weight=60))
    add(Step("Убираю файлы live-режима", kind="remove", paths=LIVE_FILES))
    add(Step("Готовлю систему к настройке", kind="bind"))
    add(Step("Создаю свой номер системы", argv=chroot("dbus-uuidgen", "--ensure")))
    add(Step("Удаляю пользователя live-режима", argv=chroot("userdel", "anon"),
             may_fail=True))
    add(Step("Выключаю автовход live-режима", argv=[
        "sed", "-i", "s/GETTY_ARGS=\"--noclear -a anon\"/GETTY_ARGS=\"--noclear\"/",
        f"{TARGET}/etc/sv/agetty-tty1/conf"], may_fail=True))
    add(Step("Удаляю программы live-режима",
             argv=["xbps-remove", "-r", TARGET, "-Ry", *LIVE_PACKAGES], may_fail=True, weight=2))

    add(Step("Записываю таблицу дисков", kind="fstab"))
    locale = LOCALES[cfg.language]
    add(Step("Язык системы", kind="write", path="/etc/locale.conf",
             content=f"LANG={locale}\nLC_COLLATE=C\n"))
    add(Step("Язык системы", argv=["sed", "-i", f"s/^#\\({re.escape(locale)}\\)/\\1/",
                                   f"{TARGET}/etc/default/libc-locales"]))
    add(Step("Язык системы", argv=chroot("xbps-reconfigure", "-f", "glibc-locales"), weight=2))
    add(Step("Раскладка консоли", argv=["sed", "-i", f"s/^#\\?KEYMAP=.*/KEYMAP={cfg.keymap}/",
                                        f"{TARGET}/etc/rc.conf"]))
    if cfg.language == "ru":
        # The default console font has no Cyrillic; cyr-sun16 comes with kbd.
        add(Step("Шрифт консоли", argv=["sed", "-i", 's/^#\\?FONT=.*/FONT="cyr-sun16"/',
                                         f"{TARGET}/etc/rc.conf"]))
    add(Step("Часовой пояс", argv=["ln", "-sf", f"/usr/share/zoneinfo/{cfg.timezone}",
                                   f"{TARGET}/etc/localtime"]))
    add(Step("Условия использования", kind="write", path=TERMS_PATH, content=TERMS))
    add(Step("Имя компьютера", kind="write", path="/etc/hostname", content=cfg.hostname + "\n"))

    # People
    add(Step("Создаю пользователя", argv=chroot(
        "useradd", "-m", "-G", ",".join(USER_GROUPS), "-c", cfg.fullname or cfg.login, cfg.login)))
    if ctx.home and cfg.keep_home:
        # useradd leaves an existing home as it is (owner included).
        add(Step("Отдаю старую папку пользователю",
                 argv=chroot("chown", "-R", f"{cfg.login}:{cfg.login}", f"/home/{cfg.login}")))
        # New homes get HOME_MODE 0700 from login.defs; an old folder may be open to all.
        add(Step("Закрываю старую папку от других",
                 argv=chroot("chmod", "0700", f"/home/{cfg.login}")))
    add(Step("Пароль пользователя", argv=chroot("chpasswd", "-c", "SHA512"),
             input=f"{cfg.login}:{cfg.password}\n", secret=True))
    add(Step("Права администратора", kind="write", path="/etc/sudoers.d/wheel",
             content="%wheel ALL=(ALL:ALL) ALL\n", mode=0o440))
    add(Step("Закрываю вход под root", argv=chroot("passwd", "-l", "root")))
    if cfg.autologin:
        add(Step("Автовход", kind="write", path="/etc/sddm.conf.d/20-autologin.conf",
                 content=sddm_autologin(cfg.login, cfg.desktop)))

    # Extra packages need the network; the live system has the repositories.
    if ctx.repos:
        add(Step("Подключаю репозитории для наборов",
                 argv=chroot("xbps-install", "-Sy", *ctx.repos), weight=2))
    if ctx.packages:
        add(Step("Ставлю выбранные программы",
                 argv=chroot("xbps-install", "-Sy", *ctx.packages), weight=20))

    # Snapshots: snapper wants to create /.snapshots itself, so the @snapshots
    # subvolume is moved out of the way and mounted back afterwards.
    snaps = f"{TARGET}/.snapshots"
    add(Step("Настраиваю снимки", argv=["umount", snaps]))
    add(Step("Настраиваю снимки", argv=["rmdir", snaps]))
    add(Step("Настраиваю снимки", argv=chroot("snapper", "--no-dbus", "-c", "root",
                                             "create-config", "/")))
    add(Step("Настраиваю снимки", argv=chroot("snapper", "--no-dbus", "-c", "root", "set-config",
                                             *SNAPPER_LIMITS)))
    add(Step("Настраиваю снимки", argv=chroot("btrfs", "subvolume", "delete", "/.snapshots")))
    add(Step("Настраиваю снимки", argv=["mkdir", snaps]))
    add(Step("Настраиваю снимки",
             argv=["mount", "-o", mount_options("@snapshots", ctx.ssd), ctx.root_dev, snaps]))
    add(Step("Настраиваю снимки", argv=["chmod", "750", snaps]))

    # Boot
    add(Step("Собираю initramfs", argv=chroot("dracut", "--no-hostonly", "--add-drivers", "ahci",
                                             "--force", "--kver", ctx.kernel), weight=6))
    add(Step("Настраиваю загрузчик", kind="grub"))
    if ctx.uefi_bits:
        target = "x86_64-efi" if ctx.uefi_bits == 64 else "i386-efi"
        grub = chroot("grub-install", f"--target={target}", "--efi-directory=/boot",
                      "--bootloader-id=Woofix", "--recheck")
    else:
        grub = chroot("grub-install", "--target=i386-pc", cfg.disk)
    add(Step("Ставлю загрузчик", argv=grub, weight=2))
    add(Step("Ставлю загрузчик", argv=chroot("grub-mkconfig", "-o", "/boot/grub/grub.cfg"),
             weight=2))

    # Done
    add(Step("Сохраняю журнал установки", kind="save_log"))
    add(Step("Записываю всё на диск", argv=["sync"]))
    add(Step("Отключаю диск", kind="unbind"))
    add(Step("Отключаю диск", argv=["umount", "-R", TARGET]))
    if cfg.encrypt:
        add(Step("Закрываю зашифрованный диск", argv=["cryptsetup", "close", MAPPER]))
    return s
