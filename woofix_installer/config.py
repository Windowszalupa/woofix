"""What the person chose in the installer, and the checks on it.

The interface fills an InstallConfig and sends it to the root helper as
JSON. The helper runs validate() again before it touches a disk, so a
config that skipped the interface gets the same checks.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field, fields

DESKTOPS = ("kde", "niri", "xfce")
DISK_MODES = ("erase", "free", "manual")
LANGUAGES = ("ru", "en")
# Console keymaps from kbd; the desktop layouts follow the same choice.
KEYMAPS = ("ru", "us")

# useradd(8) accepts more, but this is what void-installer allows and what
# every program copes with.
LOGIN_RE = re.compile(r"[a-z_][a-z0-9_-]{0,31}")
# One DNS label (RFC 1123): letters, digits, inner hyphens, up to 63.
HOSTNAME_RE = re.compile(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?")
# Groups void-installer gives the first user, minus floppy (no drives left).
USER_GROUPS = ("wheel", "audio", "video", "cdrom", "optical", "kvm", "users", "xbuilder")
# Logins that already exist in a Void system or would shadow one.
RESERVED_LOGINS = {"root", "anon", "nobody", "daemon", "bin", "sys", "sddm", "polkitd", "dbus"}

MIN_PASSWORD = 4
MIN_BOOT = 512 * 1024 ** 2
MIN_ROOT = 20 * 1024 ** 3
# A kept /home is mounted as it is, so its filesystem must keep Unix owners and modes.
HOME_FS = ("ext4", "btrfs", "xfs")
# Passwords go to chpasswd and cryptsetup on stdin, one per line.
CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")


@dataclass
class InstallConfig:
    language: str = "ru"
    keymap: str = "ru"
    timezone: str = "Europe/Moscow"
    desktop: str = "kde"
    sets: list[str] = field(default_factory=list)
    disk: str = ""
    disk_mode: str = "erase"
    encrypt: bool = False
    disk_password: str = ""
    fullname: str = ""
    accepted_terms: bool = False
    # disk_mode "manual": partition numbers on `disk`, 0 for none.
    boot_part: int = 0
    root_part: int = 0
    home_part: int = 0
    keep_home: bool = True
    login: str = ""
    password: str = ""
    hostname: str = ""
    autologin: bool = False

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "InstallConfig":
        """Build from JSON that came from outside; wrong shapes raise ValueError."""
        if not isinstance(data, dict):
            raise ValueError("config must be a JSON object")
        unknown = set(data) - {f.name for f in fields(cls)}
        if unknown:
            raise ValueError(f"unknown fields: {', '.join(sorted(unknown))}")
        defaults = cls()
        for name, value in data.items():
            want = type(getattr(defaults, name))
            if want is list:
                ok = isinstance(value, list) and all(isinstance(v, str) for v in value)
            else:
                ok = type(value) is want
            if not ok:
                raise ValueError(f"wrong type for {name}")
        return cls(**data)


def validate(cfg: InstallConfig, timezones: set[str] | None = None,
             disks: set[str] | None = None, sets: set[str] | None = None,
             parts: dict[int, dict] | None = None) -> dict[str, str]:
    """Return {field: message in Russian}; empty when the config is good.

    timezones, disks and sets are what exists on this machine and in this
    installer; parts maps partition numbers of the chosen disk to their
    size, fstype and esp flag. None skips that check.
    """
    errors: dict[str, str] = {}

    if cfg.language not in LANGUAGES:
        errors["language"] = "Неизвестный язык."
    if not cfg.accepted_terms:
        errors["accepted_terms"] = "Без согласия с условиями установка не начнётся."
    if cfg.keymap not in KEYMAPS:
        errors["keymap"] = "Неизвестная раскладка."
    if cfg.desktop not in DESKTOPS:
        errors["desktop"] = "Неизвестный рабочий стол."
    if timezones is not None and cfg.timezone not in timezones:
        errors["timezone"] = "Такого часового пояса нет."
    if sets is not None:
        missing = [s for s in cfg.sets if s not in sets]
        if missing:
            errors["sets"] = "Неизвестные наборы: " + ", ".join(missing) + "."

    if cfg.disk_mode not in DISK_MODES:
        errors["disk_mode"] = "Неизвестный способ установки."
    if not cfg.disk:
        errors["disk"] = "Выбери диск."
    elif disks is not None and cfg.disk not in disks:
        errors["disk"] = "Этого диска нет или на него ставить нельзя."
    if cfg.disk_mode == "manual":
        errors.update(_manual_errors(cfg, parts))
    if cfg.encrypt and len(cfg.disk_password) < 8:
        errors["disk_password"] = "Пароль диска: не короче 8 символов."
    elif cfg.encrypt and CONTROL_RE.search(cfg.disk_password):
        errors["disk_password"] = "В пароле диска не может быть переноса строки и табуляции."

    if not LOGIN_RE.fullmatch(cfg.login):
        errors["login"] = ("Имя входа: латинские строчные буквы, цифры, «-» и «_», "
                           "начинается с буквы, до 32 символов.")
    elif cfg.login in RESERVED_LOGINS:
        errors["login"] = "Это имя занято системой, выбери другое."
    if len(cfg.password) < MIN_PASSWORD:
        errors["password"] = f"Пароль: не короче {MIN_PASSWORD} символов."
    elif CONTROL_RE.search(cfg.password):
        errors["password"] = "В пароле не может быть переноса строки и табуляции."
    if ":" in cfg.fullname or CONTROL_RE.search(cfg.fullname):
        errors["fullname"] = "В имени не может быть «:» и переноса строки."
    if not HOSTNAME_RE.fullmatch(cfg.hostname):
        errors["hostname"] = ("Имя компьютера: латинские строчные буквы, цифры и «-», "
                              "до 63 символов, без «-» в начале и в конце.")
    return errors


def _manual_errors(cfg: InstallConfig, parts: dict[int, dict] | None) -> dict[str, str]:
    errors: dict[str, str] = {}
    if not cfg.root_part:
        errors["root_part"] = "Выбери раздел для системы."
    if not cfg.boot_part:
        errors["boot_part"] = "Выбери раздел для загрузки."
    if cfg.boot_part and cfg.boot_part == cfg.root_part:
        errors["boot_part"] = "Один раздел выбран и для системы, и для загрузки."
    if cfg.home_part and cfg.home_part in (cfg.root_part, cfg.boot_part):
        errors["home_part"] = "Для /home нужен отдельный раздел."
    if parts is None:
        return errors
    for name in ("root_part", "boot_part", "home_part"):
        number = getattr(cfg, name)
        if number and number not in parts:
            errors.setdefault(name, "Этого раздела нет. Нажми «Обновить список».")
    root, boot, home = (parts.get(n) for n in (cfg.root_part, cfg.boot_part, cfg.home_part))
    if root and root["size"] < MIN_ROOT:
        errors.setdefault("root_part", "Раздел системы меньше 20 ГБ.")
    if boot and boot["size"] < MIN_BOOT:
        errors.setdefault("boot_part", "Раздел загрузки меньше 512 МБ.")
    elif boot and not boot["esp"]:
        errors.setdefault("boot_part", "Раздел загрузки должен быть разделом EFI: "
                                       "в редакторе отметь его флагом boot.")
    if home and cfg.keep_home and home["fstype"] not in HOME_FS:
        errors.setdefault("home_part", "Чтобы оставить файлы, на разделе должна быть ext4, "
                                       "Btrfs или XFS. Или отформатируй его.")
    return errors
