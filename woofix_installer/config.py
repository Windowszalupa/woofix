"""What the person chose in the installer, and the checks on it.

The interface fills an InstallConfig and sends it to the root helper as
JSON. The helper runs validate() again before it touches a disk, so a
config that skipped the interface gets the same checks.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field, fields

DESKTOPS = ("kde", "niri", "xfce")
DISK_MODES = ("erase", "free")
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
             disks: set[str] | None = None, sets: set[str] | None = None) -> dict[str, str]:
    """Return {field: message in Russian}; empty when the config is good.

    timezones, disks and sets are what exists on this machine and in this
    installer; None skips that check (the interface may not know yet).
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
