# -*- coding: utf-8 -*-
"""Supplementary threshold check: one runnable background goroutine.

Runs the cells where a detection is observable: the three A-mode circular deadlocks
and the seven B-mode cases with a detection baseline. Writes threshold.csv and one
log per cell. moby_256 and the four A-mode leak cases are excluded because they have
no detection baseline under the primary matrix.
"""
import csv
import os
import subprocess
from pathlib import Path

DIR = Path(__file__).resolve().parent
ROOT = DIR.parent.parent
OUT = ROOT / "results" / "extension" / "noise"
OUT.mkdir(parents=True, exist_ok=True)

GOBIN = r"D:/tools/go/bin"
GO = GOBIN + "/go.exe"
ENV = dict(os.environ)
ENV["PATH"] = GOBIN + os.pathsep + ENV.get("PATH", "")
ENV["GOROOT"] = r"D:/tools/go"
ENV["GOPATH"] = r"D:/tools/gopath"
ENV["GOPROXY"] = "https://goproxy.cn,direct"

CELLS = [
    ("A", "etcd_5509"), ("A", "moby_27782"), ("A", "grpc_1459"),
    ("B", "docker_17176"), ("B", "etcd_5509"), ("B", "etcd_4474"),
    ("B", "grpc_1850"), ("B", "grpc_1293"), ("B", "moby_27782"),
    ("B", "grpc_1459"),
]
TIMEOUT = 4

exe = DIR / "dynamic.exe"
print("building ...")
subprocess.run([GO, "build", "-o", str(exe), "."], cwd=str(DIR), env=ENV, check=True)
print("built", exe)

rows = []
for mode, case in CELLS:
    cmd = [str(exe), "-case", case, "-mode", mode,
           "-noise", "runnable", "-noise-n", "1"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=TIMEOUT, env=ENV)
        out = (r.stdout or "") + (r.stderr or "")
        verdict = "detected" if "all goroutines are asleep" in out else "not_detected"
    except subprocess.TimeoutExpired as e:
        raw = e.stdout or b""
        errb = e.stderr or b""
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8", "replace")
        if isinstance(errb, bytes):
            errb = errb.decode("utf-8", "replace")
        out = raw + errb
        verdict = "not_detected"
    (OUT / ("threshold_%s_%s.log" % (case, mode))).write_text(out, encoding="utf-8")
    rows.append([case, mode, "runnable", 1, verdict])
    print("%-13s %s -> %s" % (case, mode, verdict))

with open(OUT / "threshold.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["case", "mode", "noise", "noise_n", "verdict"])
    w.writerows(rows)
print("wrote", OUT / "threshold.csv")
