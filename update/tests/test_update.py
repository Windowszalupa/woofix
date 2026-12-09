from woofix_update import update

DRY = """xbps-0.60.5_1 update x86_64 https://repo-default.voidlinux.org/current 1925120 562840
firefox-140.0_1 update x86_64 https://repo-default.voidlinux.org/current 250000000 70000000
libfoo-1.2_1 install x86_64 https://repo-default.voidlinux.org/current 1000 500
"""


class Fake:
    """Records commands; answers from a table keyed by the command's start."""

    def __init__(self, answers=None, fail=()):
        self.calls, self.answers, self.fail = [], answers or {}, fail

    def __call__(self, argv, capture=False):
        self.calls.append(argv)
        for head, out in self.answers.items():
            if tuple(argv[:len(head)]) == head:
                return 0, out
        return (1 if tuple(argv[:3]) in self.fail else 0), ""


def test_dry_run_lines_become_pending_packages():
    assert update.pending(DRY) == [("xbps-0.60.5_1", "update", 562840),
                                   ("firefox-140.0_1", "update", 70000000),
                                   ("libfoo-1.2_1", "install", 500)]


def test_pending_ignores_blank_and_odd_lines():
    assert update.pending("\nsomething odd\n") == []


def test_xbps_itself_is_spotted():
    assert update.updates_xbps(update.pending(DRY))
    assert not update.updates_xbps([("xbps-triggers-0.130_1", "update", 1)])


def battery(tmp_path, kind="Battery", status="Discharging", capacity="20", mains=None):
    bat = tmp_path / "sys/class/power_supply/BAT0"
    bat.mkdir(parents=True)
    (bat / "type").write_text(kind + "\n")
    (bat / "status").write_text(status + "\n")
    (bat / "capacity").write_text(capacity + "\n")
    if mains is not None:
        ac = tmp_path / "sys/class/power_supply/AC"
        ac.mkdir()
        (ac / "type").write_text("Mains\n")
        (ac / "online").write_text(mains + "\n")
    return tmp_path


def test_low_battery_blocks_the_update(tmp_path):
    assert update.low_battery(battery(tmp_path, capacity="29"))


def test_charging_or_full_enough_is_fine(tmp_path):
    assert not update.low_battery(battery(tmp_path, capacity="29", mains="1"))
    assert not update.low_battery(battery(tmp_path / "b", capacity="30"))
    assert not update.low_battery(tmp_path / "desktop")


def run(fake, tmp_path, snapper=True):
    cfg = tmp_path / "root.conf"
    if snapper:
        cfg.write_text("")
    return update.run(fake, snapper_config=cfg, root=tmp_path / "nothing")


def test_nothing_to_do_takes_no_snapshot(tmp_path):
    fake = Fake({("xbps-install", "-un"): ""})
    assert run(fake, tmp_path) == 0
    assert not [c for c in fake.calls if c[0] == "snapper"]


def test_update_is_wrapped_in_pre_and_post_snapshots(tmp_path):
    fake = Fake({("xbps-install", "-un"): DRY,
                 ("snapper", "-c", "root", "create", "-t", "pre"): "42\n"})
    assert run(fake, tmp_path) == 0
    names = [" ".join(c[:6]) for c in fake.calls]
    pre = names.index("snapper -c root create -t pre")
    xbps = fake.calls.index(["xbps-install", "-yu", "xbps"])
    full = fake.calls.index(["xbps-install", "-yu"])
    post = next(i for i, c in enumerate(fake.calls) if c[:6] == ["snapper", "-c", "root", "create", "-t", "post"])
    assert fake.calls[0] == ["xbps-install", "-S"]
    assert pre < xbps < full < post
    assert fake.calls[post][6:8] == ["--pre-number", "42"]
    assert "-c" in fake.calls[pre][6:] and "number" in fake.calls[pre]


def test_failed_update_still_closes_the_snapshot_pair(tmp_path):
    fake = Fake({("xbps-install", "-un"): DRY,
                 ("snapper", "-c", "root", "create", "-t", "pre"): "7\n"},
                fail={("xbps-install", "-yu", "xbps")})
    assert run(fake, tmp_path) != 0
    assert fake.calls[-1][:8] == ["snapper", "-c", "root", "create", "-t", "post", "--pre-number", "7"]
    assert ["xbps-install", "-yu"] not in fake.calls


def test_without_snapper_config_updates_anyway(tmp_path):
    fake = Fake({("xbps-install", "-un"): DRY})
    assert run(fake, tmp_path, snapper=False) == 0
    assert ["xbps-install", "-yu"] in fake.calls
    assert not [c for c in fake.calls if c[0] == "snapper"]


def test_low_battery_stops_before_anything_changes(tmp_path):
    fake = Fake({("xbps-install", "-un"): DRY})
    root = battery(tmp_path / "r", capacity="10")
    cfg = tmp_path / "root.conf"
    cfg.write_text("")
    assert update.run(fake, snapper_config=cfg, root=root) != 0
    assert fake.calls == []


def test_events_follow_each_step(tmp_path):
    fake = Fake({("xbps-install", "-un"): DRY,
                 ("snapper", "-c", "root", "create", "-t", "pre"): "42\n"})
    events = []
    cfg = tmp_path / "root.conf"
    cfg.write_text("")
    assert update.run(fake, snapper_config=cfg, root=tmp_path / "x", say=events.append) == 0
    steps = [(e["step"], e["state"]) for e in events if "step" in e]
    assert steps == [("sync", "start"), ("sync", "done"), ("pre", "start"), ("pre", "done"),
                     ("xbps", "start"), ("xbps", "done"), ("packages", "start"),
                     ("packages", "done"), ("post", "start"), ("post", "done")]
    assert next(e for e in events if e.get("step") == "pre" and e["state"] == "done")["number"] == "42"
    assert events[-1] == {"done": True, "count": 3}


def test_failure_is_one_error_event(tmp_path):
    fake = Fake({("xbps-install", "-un"): DRY}, fail={("xbps-install", "-yu", "xbps")})
    events = []
    assert update.run(fake, snapper_config=tmp_path / "none", root=tmp_path / "x",
                      say=events.append) != 0
    assert [e for e in events if "error" in e] == [events[-1]]


def test_download_size_and_kernel_are_read_from_the_dry_run():
    info = update.summary(update.pending(DRY + "linux6.18-6.18.70_1 update x86_64 r 1 1000\n"))
    assert info["download"] == 562840 + 70000000 + 500 + 1000
    assert info["kernel"] is True
    assert info["packages"][0] == {"name": "xbps", "version": "0.60.5_1", "first": True,
                                   "kernel": False}
