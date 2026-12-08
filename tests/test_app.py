import json

from PySide6.QtCore import QEvent

from woofix_update.app import Updater

DRY = ("xbps-0.60.5_1 update x86_64 r 1 1000000\n"
       "firefox-140.0_1 update x86_64 r 1 70000000\n"
       "linux6.18-6.18.70_1 update x86_64 r 1 150000000\n")


def test_dry_run_fills_the_list():
    u = Updater()
    u.checked(0, DRY)
    assert u.state == "list"
    assert [p["name"] for p in u.packages] == ["xbps", "linux6.18", "firefox"]
    assert u.download == "221 МБ"
    assert u.kernel


def test_no_updates_says_so():
    u = Updater()
    u.checked(0, "")
    assert u.state == "none"


def test_failed_check_is_an_error():
    u = Updater()
    u.checked(1, "")
    assert u.state == "error" and u.error


def feed(u, *events):
    for e in events:
        u.handle(json.loads(json.dumps(e)))


def test_progress_follows_the_helper():
    u = Updater()
    u.checked(0, DRY)
    feed(u, {"step": "sync", "state": "start"}, {"step": "sync", "state": "done", "count": 3},
         {"step": "pre", "state": "start"}, {"step": "pre", "state": "done", "number": "42"})
    titles = {s["id"]: s for s in u.steps}
    assert titles["sync"]["state"] == "done" and titles["pre"]["state"] == "done"
    assert titles["pre"]["title"] == "Снимок до обновления №42"
    assert titles["packages"]["state"] == "wait"
    feed(u, {"done": True, "count": 3})
    assert u.state == "done"


def test_helper_error_ends_in_error_state():
    u = Updater()
    u.checked(0, DRY)
    feed(u, {"error": "Обновление не закончилось."})
    assert u.state == "error" and u.error == "Обновление не закончилось."


def test_refused_password_is_not_reported_as_a_crash():
    u = Updater()
    u.checked(0, DRY)
    u._set("updating")  # as update() does, without starting pkexec
    u.ended(126)
    assert u.state == "list" and "права" in u.error


def test_qt_events_still_reach_qobject():
    # Starting an update makes a QProcess child; Qt reports that through QObject.event().
    assert Updater().event(QEvent(QEvent.Type.ChildAdded))


def test_small_download_is_not_zero():
    u = Updater()
    u.checked(0, "libdeflate-1.27_1 update x86_64 r 1 90000\n")
    assert u.download == "меньше 1 МБ"
