"""Screenshot the window in demo mode: python tools/shot.py STATE OUT.png
STATE: list, updating, done or error."""

import os
import sys

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QFontDatabase, QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
from PySide6.QtQuick import QQuickWindow  # noqa: F401  (rootObjects() as QQuickWindow)

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from woofix_update.app import DEMO, QML_DIR, Updater  # noqa: E402

state, out = sys.argv[1], sys.argv[2]
os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
app = QGuiApplication(["woofix-update"])
for font in (QML_DIR / "fonts").glob("*.ttf"):
    QFontDatabase.addApplicationFont(str(font))
updater = Updater()
updater.checked(0, DEMO)
events = {
    "updating": [{"step": "sync", "state": "done"}, {"step": "pre", "state": "done", "number": "42"},
                 {"step": "xbps", "state": "done"}, {"step": "packages", "state": "start"}],
    "done": [{"step": s, "state": "done", "number": n} for s, n in
             (("sync", ""), ("pre", "42"), ("xbps", ""), ("packages", ""), ("post", "43"))]
            + [{"done": True, "count": 5}],
    "error": [{"error": "Обновление не закончилось. Систему до него хранит снимок 42."}],
}
if state != "list":
    updater._set("updating")
for e in events.get(state, []):
    updater.handle(e)
qmlRegisterSingletonInstance(Updater, "Woofix.Update", 1, 0, "Backend", updater)
engine = QQmlApplicationEngine()
warned = []
engine.warnings.connect(lambda ws: [warned.append(print("QML:", w.toString(), file=sys.stderr))
                                    for w in ws])
engine.load(QUrl.fromLocalFile(str(QML_DIR / "Main.qml")))
if not engine.rootObjects():
    sys.exit(1)
win = engine.rootObjects()[0]


def grab():
    win.grabWindow().save(out)
    app.quit()


QTimer.singleShot(1200, grab)
app.exec()
sys.exit(2 if warned else 0)
