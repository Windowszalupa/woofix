"""Boot a Woofix ISO in QEMU + OVMF and take screenshots on a schedule.

Usage: python tests/vm.py ISO OUTDIR SECONDS...
  Takes OUTDIR/shot-<seconds>.png at each mark, counted from power-on.

Environment:
  QEMU       qemu-system-x86_64 binary (default: from PATH)
  OVMF_CODE  OVMF/edk2 x86_64 code firmware; unset boots legacy BIOS
  ACCEL      kvm, whpx or tcg (default: tcg,thread=multi)
  ENTER      press Enter this many seconds after start
"""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

iso, out, marks = sys.argv[1], Path(sys.argv[2]), sorted(map(int, sys.argv[3:]))
out.mkdir(parents=True, exist_ok=True)
monitor = ("127.0.0.1", 4456)

qemu = subprocess.Popen([
    os.environ.get("QEMU", "qemu-system-x86_64"),
    "-accel", os.environ.get("ACCEL", "tcg,thread=multi"),
    "-machine", "q35", "-smp", os.environ.get("SMP", "4"), "-m", "4096",
    "-cdrom", iso, "-vga", "std", "-display", "none",
    "-monitor", f"tcp:{monitor[0]}:{monitor[1]},server,nowait",
] + (["-drive", f"if=pflash,format=raw,readonly=on,file={os.environ['OVMF_CODE']}"]
     if "OVMF_CODE" in os.environ else []))
start = time.time()
try:
    time.sleep(1)
    mon = socket.create_connection(monitor)
    if os.environ.get("ENTER"):
        time.sleep(float(os.environ["ENTER"]))
        mon.sendall(b"sendkey ret\n")
    for mark in marks:
        time.sleep(max(0, start + mark - time.time()))
        ppm = out / f"shot-{mark}.ppm"
        mon.sendall(f"screendump {ppm.as_posix()}\n".encode())
        time.sleep(1)
        subprocess.run(["magick", str(ppm), str(ppm.with_suffix(".png"))], check=True)
        ppm.unlink()
    mon.sendall(b"quit\n")
    qemu.wait(timeout=20)
finally:
    if qemu.poll() is None:
        qemu.kill()
