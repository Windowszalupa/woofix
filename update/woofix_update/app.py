"""Update window: shows what will change and follows `pkexec woofix-update --json`.

The window runs as the person. It counts updates with `xbps-install -Mun`
(indexes in memory, nothing written) and leaves the update itself to the
root program, which takes the snapshots.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from PySide6.QtCore import Property, QObject, QProcess, QUrl, Signal, Slot
from PySide6.QtGui import QFontDatabase, QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance

from .update import pending, summary

QML_DIR = Path(__file__).resolve().parent.parent / "qml"
PROGRAM = "/usr/bin/woofix-update"
DEMO = ("xbps-0.60.5_1 update x86_64 r 1 1900000\n"
        "linux6.18-6.18.70_1 update x86_64 r 1 150000000\n"
        "firefox-140.0_1 update x86_64 r 1 70000000\n"
        "plasma-workspace-6.5.4_1 update x86_64 r 1 30000000\n"
        "mesa-25.3.2_1 update x86_64 r 1 40000000\n")
STEPS = [("sync", "Скачать список пакетов"), ("pre", "Снимок до обновления"),
         ("xbps", "Обновить xbps"), ("packages", "Поставить пакеты"),
         ("post", "Снимок после обновления")]


def megabytes(n: int) -> str:
    if 0 < n < 500_000:
        return "меньше 1 МБ"
    return f"{n / 1000 ** 2:.0f} МБ"


class Updater(QObject):
    changed = Signal()

    def __init__(self):
        super().__init__()
        self._state = "checking"
        self._info = {"packages": [], "download": 0, "kernel": False}
        self._steps: dict[str, dict] = {}
        self._error = ""
        self._proc: QProcess | None = None
        self._buf = b""

    @Property(str, notify=changed)
    def state(self):
        return self._state

    @Property("QVariantList", notify=changed)
    def packages(self):
        return self._info["packages"]

    @Property(str, notify=changed)
    def download(self):
        return megabytes(self._info["download"])

    @Property(bool, notify=changed)
    def kernel(self):
        return self._info["kernel"]

    @Property("QVariantList", notify=changed)
    def steps(self):
        return [dict(self._steps[key], id=key) for key, _ in STEPS if key in self._steps]

    @Property(str, notify=changed)
    def error(self):
        return self._error

    def _set(self, state: str, error: str = "") -> None:
        self._state, self._error = state, error
        self.changed.emit()

    @Slot()
    def check(self) -> None:
        self._set("checking")
        proc = QProcess(self)
        proc.finished.connect(
            lambda code, _status: self.checked(code, bytes(proc.readAllStandardOutput()).decode()))
        proc.errorOccurred.connect(lambda error: error == QProcess.ProcessError.FailedToStart
                                   and self.checked(1, ""))
        proc.start("xbps-install", ["-Mun"])

    def checked(self, code: int, out: str) -> None:
        if code != 0:
            self._set("error", "Не получилось проверить обновления. Проверь интернет.")
            return
        packages = pending(out)
        self._info = summary(packages)
        first = any(p["first"] for p in self._info["packages"])
        self._steps = {key: {"title": title, "state": "wait"} for key, title in STEPS
                       if key != "xbps" or first}
        self._set("list" if packages else "none")

    @Slot()
    def update(self) -> None:
        self._set("updating")
        self._buf = b""
        self._proc = QProcess(self)
        self._proc.readyReadStandardOutput.connect(self._read)
        self._proc.finished.connect(lambda code, _status: self.ended(code))
        self._proc.errorOccurred.connect(self._failed)
        self._proc.start("pkexec", [PROGRAM, "--json"])

    def _failed(self, error: QProcess.ProcessError) -> None:
        if error == QProcess.ProcessError.FailedToStart:
            self._set("error", "Не нашёлся pkexec, без него обновить систему нельзя.")

    def _read(self) -> None:
        self._buf += bytes(self._proc.readAllStandardOutput())
        *lines, self._buf = self._buf.split(b"\n")
        for line in lines:
            self.handle(json.loads(line))

    def handle(self, event: dict) -> None:
        if "step" in event and event["step"] in self._steps:
            step = self._steps[event["step"]]
            step["state"] = "now" if event["state"] == "start" else "done"
            if event.get("number"):
                step["title"] = f"{dict(STEPS)[event['step']]} №{event['number']}"
            self.changed.emit()
        elif "error" in event:
            self._set("error", event["error"])
        elif event.get("done"):
            self._set("done")

    def ended(self, code: int) -> None:
        if self._state != "updating":
            return
        # pkexec exits 126 when the password prompt is cancelled and 127 when it refuses.
        if code in (126, 127):
            self._set("list", "Обновление не началось: не получены права администратора.")
        else:
            self._set("error", f"Обновление неожиданно прервалось (код {code}).")


def main() -> int:
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    app = QGuiApplication(sys.argv)
    app.setApplicationName("Обновление Woofix")
    for font in (QML_DIR / "fonts").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(font))
    updater = Updater()
    qmlRegisterSingletonInstance(Updater, "Woofix.Update", 1, 0, "Backend", updater)
    engine = QQmlApplicationEngine()
    engine.load(QUrl.fromLocalFile(str(QML_DIR / "Main.qml")))
    if not engine.rootObjects():
        return 1
    if "--demo" in sys.argv:  # made-up updates, for screenshots and work away from Void
        updater.checked(0, DEMO)
    else:
        updater.check()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
