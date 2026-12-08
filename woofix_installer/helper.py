"""Root side of the installer: `woofix-installer-helper`.

The interface starts it with pkexec and writes the config as JSON to its
stdin. The helper reads the machine itself, checks the config again,
builds the steps and runs them. It prints one JSON object per line:

  {"progress": 0.42, "title": "Копирую систему"}
  {"done": true}
  {"error": "...", "log": "/var/log/woofix-installer.log"}

The interface never sends commands, only answers, so a broken or hostile
interface can at most install Woofix with odd settings on a disk the
helper itself offered. Passwords travel on stdin and never reach argv or
the log.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from . import probe
from .config import InstallConfig, validate
from .layout import LayoutError, part_path, plan
from .sets import BY_ID, resolve
from .steps import MAPPER, TARGET, Ctx, Step, fstab_text, grub_defaults, install_steps

LOG = Path("/var/log/woofix-installer.log")
COPY_CHUNK = 1024 * 1024
API_MOUNTS = (("proc", ["-t", "proc", "proc"]), ("sys", ["--rbind", "/sys"]),
              ("dev", ["--rbind", "/dev"]), ("run", ["--rbind", "/run"]))


class StepFailed(Exception):
    pass


def emit(**msg) -> None:
    print(json.dumps(msg, ensure_ascii=False), flush=True)


class Runner:
    """Runs steps; split out so the tests can swap the process calls."""

    def __init__(self, ctx: Ctx, log):
        self.ctx, self.log = ctx, log
        self.report = lambda share: None  # run_steps sets it: share of the current step done

    def call(self, argv: list[str], input: str | None = None, secret: bool = False,
             may_fail: bool = False) -> str:
        self.log.write("$ " + " ".join(argv) + ("  < (скрыто)" if secret and input else "") + "\n")
        proc = subprocess.run(argv, input=input, capture_output=True, text=True)
        self.log.write(proc.stdout + proc.stderr)
        self.log.flush()
        if proc.returncode != 0 and not may_fail:
            raise StepFailed(f"{argv[0]} завершилась с кодом {proc.returncode}")
        return proc.stdout

    def uuid(self, dev: str) -> str:
        return self.call(["blkid", "-s", "UUID", "-o", "value", dev]).strip()

    def target(self, path: str) -> Path:
        return Path(TARGET) / path.lstrip("/")

    def run(self, step: Step) -> None:
        getattr(self, "do_" + step.kind)(step)

    def do_run(self, step: Step) -> None:
        self.call(step.argv, input=step.input, secret=step.secret, may_fail=step.may_fail)

    def do_write(self, step: Step) -> None:
        dest = self.target(step.path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(step.content)
        os.chmod(dest, step.mode)

    def do_remove(self, step: Step) -> None:
        for path in step.paths:
            self.target(path).unlink(missing_ok=True)

    def do_verify_parts(self, step: Step) -> None:
        lay, disk = self.ctx.layout, self.ctx.cfg.disk
        table = json.loads(self.call(["sfdisk", "-J", disk]))["partitiontable"]
        starts = {p["node"]: p["start"] for p in table["partitions"]}
        expected = [(lay.boot, lay.boot_start), (lay.root, lay.root_start)]
        if lay.home:
            expected.append((lay.home, lay.home_start))
        for number, start in expected:
            if starts.get(part_path(disk, number)) != start:
                raise StepFailed("Новые разделы легли не туда, где ждали. Установка остановлена, "
                                 "диск больше не трогаю.")

    def do_copy_rootfs(self, step: Step) -> None:
        # Like void-installer: tar the live root onto the target. /boot is on
        # FAT, which keeps no owners or xattrs, so it is copied plainly. The
        # live /home only holds anon, and the target /home may be a kept
        # partition with someone's files, so it stays out.
        tar_in = ["tar", "--create", "--one-file-system", "--xattrs", "--exclude=./boot",
                  "--exclude=./home/*", "-C", "/", "."]
        tar_out = ["tar", "--extract", "--xattrs", "--xattrs-include=*", "--preserve-permissions",
                   "-C", TARGET]
        total = self.root_size()
        self.log.write("$ " + " ".join(tar_in) + " | " + " ".join(tar_out) + "\n")
        self.log.flush()
        src = subprocess.Popen(tar_in, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        dst = subprocess.Popen(tar_out, stdin=subprocess.PIPE, stderr=self.log)
        try:
            # The bytes pass through here only so the bar can move during the copy.
            copied = shown = 0
            while chunk := src.stdout.read(COPY_CHUNK):
                dst.stdin.write(chunk)
                copied += len(chunk)
                share = min(copied / total, 0.99) if total else 0
                if share - shown >= 0.01:
                    self.report(share)
                    shown = share
            dst.stdin.close()
            dst.wait()
        finally:
            if src.poll() is None:
                src.kill()
            src.wait()
        if dst.returncode != 0:
            raise StepFailed("Не удалось скопировать систему, подробности в журнале.")
        self.call(["cp", "-r", "/boot/.", f"{TARGET}/boot/"])

    def root_size(self) -> int:
        """Bytes in the live root as du counts them; 0 when unknown."""
        out = self.call(["du", "-sxb", "/"], may_fail=True).split()
        return int(out[0]) if out and out[0].isdigit() else 0

    def do_bind(self, step: Step) -> None:
        for name, how in API_MOUNTS:
            self.call(["mount", *how, f"{TARGET}/{name}"])
            if "--rbind" in how:
                self.call(["mount", "--make-rslave", f"{TARGET}/{name}"])

    def do_unbind(self, step: Step) -> None:
        for name, _ in reversed(API_MOUNTS):
            self.call(["umount", "-R", f"{TARGET}/{name}"], may_fail=True)

    def do_save_log(self, step: Step) -> None:
        self.log.flush()
        dest = self.target(str(LOG))
        dest.write_bytes(LOG.read_bytes())
        os.chmod(dest, 0o600)

    def do_fstab(self, step: Step) -> None:
        home = (self.uuid(self.ctx.home), self.ctx.home_fs) if self.ctx.home else None
        text = fstab_text(self.uuid(self.ctx.root_dev), self.uuid(self.ctx.boot), self.ctx.ssd,
                          home)
        self.target("/etc/fstab").write_text(text)

    def do_grub(self, step: Step) -> None:
        luks = self.uuid(self.ctx.root_part) if self.ctx.cfg.encrypt else None
        path = self.target("/etc/default/grub")
        path.write_text(grub_defaults(path.read_text(), luks))


def cleanup(runner: Runner) -> None:
    """After a failure: let go of the disk so the person can try again."""
    runner.do_unbind(Step("cleanup"))
    runner.call(["umount", "-R", TARGET], may_fail=True)
    runner.call(["cryptsetup", "close", MAPPER], may_fail=True)


def run_steps(runner: Runner, steps: list[Step]) -> bool:
    total = sum(s.weight for s in steps)
    done = 0
    for step in steps:
        emit(progress=round(done / total, 4), title=step.title)
        runner.report = lambda share, step=step, base=done: emit(
            progress=round((base + share * step.weight) / total, 4), title=step.title)
        try:
            runner.run(step)
        except (StepFailed, OSError, subprocess.SubprocessError) as err:
            runner.log.write(f"ОШИБКА на шаге «{step.title}»: {err}\n")
            cleanup(runner)
            emit(error=f"{step.title}: {err}", log=str(LOG))
            return False
        done += step.weight
    emit(progress=1.0, title="Готово")
    emit(done=True)
    return True


def open_log(path: Path):
    """Create the log as root-only from the first byte; refuse a planted symlink."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    os.fchmod(fd, 0o600)
    return os.fdopen(fd, "w", encoding="utf-8")


def build_ctx(cfg: InstallConfig) -> Ctx:
    lsblk = probe.run_lsblk()
    disks = {d["path"]: d for d in probe.candidate_disks(lsblk)}
    parts = {p["number"]: p for p in probe.partitions(lsblk, cfg.disk)}
    errors = validate(cfg, timezones=set(probe.timezones()), disks=set(disks), sets=set(BY_ID),
                      parts=parts)
    if errors:
        raise ValueError("; ".join(errors.values()))
    info = disks[cfg.disk]
    bits = probe.uefi_bits()
    picks = (cfg.boot_part, cfg.root_part, cfg.home_part)
    layout = plan(probe.run_sfdisk(cfg.disk, info["size"], info["sector"]), mode=cfg.disk_mode,
                  uefi=bool(bits), picks=picks)
    repos, packages = resolve(cfg.sets)
    home_fs = None
    if layout.home:
        home_fs = parts[layout.home]["fstype"] if cfg.keep_home else "btrfs"
    return Ctx(cfg=cfg, layout=layout, uefi_bits=bits, ssd=info["ssd"],
               kernel=os.uname().release, repos=repos, packages=packages, home_fs=home_fs)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    dry_run = "--dry-run" in argv
    if not dry_run and os.geteuid() != 0:
        emit(error="Помощника установки нужно запускать от root.")
        return 2
    try:
        cfg = InstallConfig.from_dict(json.load(sys.stdin))
        ctx = build_ctx(cfg)
    except (ValueError, LayoutError, KeyError, TypeError) as err:
        emit(error=str(err))
        return 1
    steps = install_steps(ctx)
    if dry_run:
        for step in steps:
            emit(title=step.title, kind=step.kind, argv=step.argv)
        return 0
    os.makedirs(TARGET, exist_ok=True)
    with open_log(LOG) as log:
        return 0 if run_steps(Runner(ctx, log), steps) else 1


if __name__ == "__main__":
    sys.exit(main())
