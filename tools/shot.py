"""Screenshot one installer page in demo mode.

python tools/shot.py PAGE OUT.png [key=json ...]: each key=json goes to
Backend.set first; view=1 opens the manual partitions view of the disk step.
"""

import json
import os
import sys

from PySide6.QtCore import QObject, QTimer, QUrl
from PySide6.QtGui import QFontDatabase, QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
from PySide6.QtQuick import QQuickWindow  # noqa: F401  (rootObjects() as QQuickWindow)

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from woofix_installer.app import QML_DIR, Installer  # noqa: E402

page, out, extra = sys.argv[1], sys.argv[2], dict(a.split("=", 1) for a in sys.argv[3:])
os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
app = QGuiApplication(["woofix-installer", "--demo", "--page", page])
for font in (QML_DIR / "fonts").glob("*.ttf"):
    QFontDatabase.addApplicationFont(str(font))
backend = Installer(demo=True)
view = extra.pop("view", None)
for key, value in extra.items():
    backend.set(key, json.loads(value))
qmlRegisterSingletonInstance(Installer, "Woofix.Backend", 1, 0, "Backend", backend)
engine = QQmlApplicationEngine()
warned = []
engine.warnings.connect(lambda ws: [warned.append(print("QML:", w.toString(), file=sys.stderr))
                                    for w in ws])
engine.load(QUrl.fromLocalFile(str(QML_DIR / "Main.qml")))
if not engine.rootObjects():
    sys.exit(1)
win = engine.rootObjects()[0]
if view:
    win.findChild(QObject, "diskPage").setProperty("view", int(view))


def grab():
    win.grabWindow().save(out)
    app.quit()


QTimer.singleShot(1500, grab)
app.exec()
sys.exit(2 if warned else 0)
