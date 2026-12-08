import io
import json
import os

import pytest

from woofix_installer import helper
from woofix_installer.config import InstallConfig
from woofix_installer.helper import Runner, StepFailed, run_steps
from woofix_installer.layout import GiB, Disk, plan
from woofix_installer.steps import Ctx, Step


def ctx():
    cfg = InstallConfig(disk="/dev/sda", login="lana", password="pw-secret-1", hostname="pc")
    lay = plan(Disk(path="/dev/sda", size=100 * GiB, sector=512, label=None), "erase", True)
    return Ctx(cfg=cfg, layout=lay, uefi_bits=64, ssd=True, kernel="6.18")


class Fake(Runner):
    def __init__(self, fail_on=None):
        super().__init__(ctx(), io.StringIO())
        self.calls, self.fail_on = [], fail_on

    def call(self, argv, input=None, secret=False, may_fail=False):
        self.calls.append(argv)
        if argv[0] == self.fail_on and not may_fail:
            raise StepFailed("boom")
        return ""


def lines(capsys):
    return [json.loads(l) for l in capsys.readouterr().out.splitlines()]


def test_progress_runs_to_done(capsys):
    steps = [Step("a", argv=["true"], weight=1), Step("b", argv=["true"], weight=3)]
    assert run_steps(Fake(), steps) is True
    out = lines(capsys)
    assert [o.get("progress") for o in out[:3]] == [0.0, 0.25, 1.0]
    assert out[-1] == {"done": True}


def test_failure_stops_and_releases_the_disk(capsys):
    runner = Fake(fail_on="mkfs.btrfs")
    steps = [Step("format", argv=["mkfs.btrfs", "/dev/sda2"]), Step("never", argv=["touch", "x"])]
    assert run_steps(runner, steps) is False
    assert ["touch", "x"] not in runner.calls
    assert ["umount", "-R", "/mnt/woofix"] in runner.calls
    assert ["cryptsetup", "close", "woofix"] in runner.calls
    assert "error" in lines(capsys)[-1]


def test_secret_input_is_not_logged(monkeypatch):
    class Done:
        returncode, stdout, stderr = 0, "", ""
    monkeypatch.setattr(helper.subprocess, "run", lambda *a, **k: Done())
    log = io.StringIO()
    Runner(ctx(), log).call(["chpasswd"], input="lana:pw-secret-1\n", secret=True)
    assert "pw-secret-1" not in log.getvalue() and "скрыто" in log.getvalue()


def test_verify_parts_refuses_unexpected_layout():
    runner = Fake()
    table = {"partitiontable": {"partitions": [
        {"node": "/dev/sda1", "start": 2048}, {"node": "/dev/sda2", "start": 999}]}}
    runner.call = lambda *a, **k: json.dumps(table)
    try:
        runner.do_verify_parts(Step("v", kind="verify_parts"))
    except StepFailed:
        return
    raise AssertionError("verify_parts accepted a wrong start")


def test_unknown_fields_in_stdin_are_refused(monkeypatch, capsys):
    monkeypatch.setattr(helper.sys, "stdin", io.StringIO('{"login": "a", "argv": ["rm"]}'))
    monkeypatch.setattr(helper.os, "geteuid", lambda: 0, raising=False)
    assert helper.main([]) == 1
    assert "unknown fields" in lines(capsys)[-1]["error"]


@pytest.mark.skipif(os.name != "posix", reason="O_NOFOLLOW and file modes are POSIX")
def test_log_is_private_from_the_start_and_never_follows_a_link(tmp_path):
    target = tmp_path / "elsewhere"
    target.write_text("keep")
    link = tmp_path / "woofix-installer.log"
    link.symlink_to(target)
    try:
        helper.open_log(link)
    except OSError:
        pass
    else:
        raise AssertionError("open_log followed a symlink")
    assert target.read_text() == "keep"
    fresh = tmp_path / "new.log"
    with helper.open_log(fresh):
        pass
    assert fresh.stat().st_mode & 0o077 == 0
