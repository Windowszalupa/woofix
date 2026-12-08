"""Installer interface: QML pages and the Python object they talk to.

Runs as the live user. It reads what it can without root (lsblk, /sys),
collects the answers and hands them to the root helper through pkexec.
`woofix-installer --demo` shows made-up hardware and installs nothing;
it is for screenshots and for working on the pages away from Linux.
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import fields
from pathlib import Path

from PySide6.QtCore import Property, QObject, QProcess, QUrl, Signal, Slot
from PySide6.QtGui import QGuiApplication, QFontDatabase
from PySide6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance

from . import probe, terms
from .config import InstallConfig, validate
from .sets import SETS

QML_DIR = Path(__file__).resolve().parent.parent / "qml"
FIELDS = {f.name for f in fields(InstallConfig)}
HELPER = "/usr/libexec/woofix-installer/helper"
LAYOUTS = [
    {"id": "ru", "title": "Русская и английская", "hint": "переключение Alt+Shift"},
    {"id": "us", "title": "Только английская", "hint": "us"},
]
# MemTotal leaves out what firmware and kernel keep, so a 4 GB machine reports ~3.8 GiB.
MIN_RAM = int(3.5 * 1024 ** 3)
MIN_DISK = 22 * 1024 ** 3

DEMO_ZONES = ["Asia/Almaty", "Europe/Berlin", "Europe/Kyiv", "Europe/Minsk", "Europe/Moscow"]
DEMO_DISKS = [
    {"path": "/dev/nvme0n1", "size": 512 * 1024 ** 3, "model": "Samsung SSD 980",
     "sector": 512, "ssd": True, "table": "gpt",
     "systems": ["Windows"], "free": 210 * 1024 ** 3},
    {"path": "/dev/sda", "size": 1000 * 1024 ** 3, "model": "WDC WD10EZEX",
     "sector": 4096, "ssd": False, "table": None,
     "systems": [], "free": 1000 * 1024 ** 3},
]


def gib(n: int) -> str:
    return f"{n / 1024 ** 3:.0f} ГБ"


def free_space(dev: dict) -> int:
    """Rough unpartitioned space from lsblk; the helper measures it exactly."""
    used = sum(c.get("size", 0) for c in dev.get("children") or [] if c.get("type") == "part")
    return max(dev["size"] - used, 0)


class Installer(QObject):
    changed = Signal()
    progress = Signal(float, str)
    finished = Signal(bool, str)

    def __init__(self, demo: bool):
        super().__init__()
        self._demo = demo
        self._cfg = InstallConfig(language="ru", keymap="ru", timezone="Europe/Moscow")
        self._proc: QProcess | None = None
        self._buf = b""
        self._over = False
        if demo:
            self._zones = DEMO_ZONES
            self._disks = DEMO_DISKS
            self._facts = {"ram": 16 * 1024 ** 3, "uefi": 64, "secure_boot": True,
                           "battery": False, "online": True}
        else:
            self._zones = probe.timezones()
            data = probe.run_lsblk()
            raw = {d["path"]: d for d in data["blockdevices"]}
            self._disks = [dict(d, free=free_space(raw[d["path"]]))
                           for d in probe.candidate_disks(data)]
            self._facts = {"ram": probe.mem_total(), "uefi": probe.uefi_bits(),
                           "secure_boot": probe.secure_boot(), "battery": probe.on_battery(),
                           "online": probe.online()}

    @Property("QVariantList", constant=True)
    def checks(self):
        f = self._facts
        biggest = max((d["size"] for d in self._disks), default=0)
        return [
            {"ok": f["ram"] >= MIN_RAM, "title": "Память",
             "detail": f"{gib(f['ram'])}, нужно от 4 ГБ"},
            {"ok": biggest >= MIN_DISK, "title": "Место на диске",
             "detail": f"{gib(biggest)}, нужно от 22 ГБ" if biggest else "дисков не нашлось"},
            {"ok": f["online"], "title": "Интернет",
             "detail": "есть, наборы программ скачаются" if f["online"]
             else "нет: систему поставим, наборы программ нет"},
            {"ok": not f["battery"], "title": "Питание",
             "detail": "от батареи, подключи зарядку" if f["battery"] else "от сети"},
            {"ok": True, "title": "Режим загрузки",
             "detail": "UEFI" if f["uefi"] else "BIOS (старый режим)"},
            {"ok": not f["secure_boot"], "title": "Secure Boot",
             "detail": "включён: выключи в настройках UEFI, иначе Woofix не загрузится"
             if f["secure_boot"] else "выключен"},
        ]

    @Property(bool, constant=True)
    def canInstall(self):
        return bool(self._disks)

    @Property("QVariantList", constant=True)
    def layouts(self):
        return LAYOUTS

    @Property("QVariantList", constant=True)
    def zones(self):
        return self._zones

    @Property("QVariantList", constant=True)
    def sets(self):
        return [{"id": s.id, "title": s.title, "summary": s.summary, "nonfree": s.nonfree}
                for s in SETS]

    @Property("QVariantList", constant=True)
    def terms(self):
        return terms.sections(terms.TEXT)

    @Property("QVariantList", constant=True)
    def disks(self):
        out = []
        for d in self._disks:
            name = d["model"] or d["path"]
            out.append({"path": d["path"], "title": f"{name}, {gib(d['size'])}",
                        "systems": ", ".join(d["systems"]), "size": d["size"] / 1024 ** 3,
                        "free": d["free"] / 1024 ** 3,
                        "canShare": bool(self._facts["uefi"]) and d["table"] == "gpt"
                        and d["free"] >= MIN_DISK})
        return out

    @Slot(str, "QVariant")
    def set(self, key: str, value) -> None:
        if key not in FIELDS:
            raise KeyError(key)
        if key == "sets":
            value = [str(v) for v in value]
        setattr(self._cfg, key, value)
        self.changed.emit()

    @Slot(str, result="QVariant")
    def get(self, key: str):
        return getattr(self._cfg, key)

    @Slot(result="QVariantMap")
    def errors(self):
        return validate(self._cfg, timezones=set(self._zones),
                        disks={d["path"] for d in self._disks},
                        sets={s.id for s in SETS})

    @Slot(result="QVariantList")
    def summary(self):
        c = self._cfg
        layout = next(l["title"] for l in LAYOUTS if l["id"] == c.keymap)
        names = {s.id: s.title for s in SETS}
        disk = next((d for d in self.disks if d["path"] == c.disk), {"title": c.disk})
        how = "стереть диск целиком" if c.disk_mode == "erase" else "в свободное место"
        return [
            ["Раскладка", layout],
            ["Часовой пояс", c.timezone.replace("_", " ")],
            ["Рабочий стол", {"kde": "KDE Plasma", "niri": "niri", "xfce": "XFCE"}[c.desktop]],
            ["Наборы", ", ".join(names[s] for s in c.sets) or "только основные программы"],
            ["Диск", f"{disk['title']}: {how}" + (", с шифрованием" if c.encrypt else "")],
            ["Пользователь", (f"{c.fullname} ({c.login})" if c.fullname else c.login)
             + f", компьютер {c.hostname}"
             + (", автовход" if c.autologin else "")],
        ]

    @Slot()
    def install(self) -> None:
        if self._demo:
            self.progress.emit(0.46, "Копирую систему")
            return
        self._proc = QProcess(self)
        self._proc.readyReadStandardOutput.connect(self._read)
        self._proc.finished.connect(self._ended)
        self._proc.start("pkexec", [HELPER])
        self._proc.write(json.dumps(self._cfg.to_dict()).encode())
        self._proc.closeWriteChannel()

    def _read(self) -> None:
        self._buf += bytes(self._proc.readAllStandardOutput())
        *lines, self._buf = self._buf.split(b"\n")
        for line in lines:
            self._handle(json.loads(line))

    def _handle(self, msg: dict) -> None:
        if "progress" in msg:
            self.progress.emit(msg["progress"], msg["title"])
        elif msg.get("done"):
            self._over = True
            self.finished.emit(True, "")
        elif "error" in msg:
            self._over = True
            where = f" Журнал: {msg['log']}" if "log" in msg else ""
            self.finished.emit(False, msg["error"] + where)

    def _ended(self, code: int, _status) -> None:
        if self._over:
            return
        # pkexec exits 126 when the password prompt is cancelled and 127 when
        # it refuses; then the helper never ran.
        if code in (126, 127):
            self.finished.emit(False, "Установка не началась: не получены права администратора.")
        else:
            self.finished.emit(False, f"Помощник установки неожиданно завершился (код {code}). "
                                      "Журнал: /var/log/woofix-installer.log")

    @Slot()
    def reboot(self) -> None:
        if not self._demo:
            QProcess.startDetached("loginctl", ["reboot"])


def main() -> int:
    demo = "--demo" in sys.argv
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    app = QGuiApplication(sys.argv)
    app.setApplicationName("Установка Woofix")
    for font in (QML_DIR / "fonts").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(font))
    installer = Installer(demo)
    qmlRegisterSingletonInstance(Installer, "Woofix.Backend", 1, 0, "Backend", installer)
    engine = QQmlApplicationEngine()
    engine.load(QUrl.fromLocalFile(str(QML_DIR / "Main.qml")))
    if not engine.rootObjects():
        return 1
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
