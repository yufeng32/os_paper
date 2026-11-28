# -*- coding: utf-8 -*-
"""Week 4 extension: background-goroutine noise around the 8 blocking cases.

Single factor: the kind of unrelated background goroutines present while the case runs.
  none     -> no extra goroutines
  blocked  -> 8 goroutines blocked forever on a channel (asleep)
  runnable -> 8 goroutines yielding in a loop (runnable)

Everything else is held fixed: same binary, same 8 cases, same A/B modes, 3 runs per
cell, 8 s timeout, same machine/toolchain. 144 executions total.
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

CASES = ["docker_17176", "etcd_5509", "etcd_4474", "grpc_1850",
         "grpc_1293", "moby_27782", "grpc_1459", "moby_256"]
CATEGORY = {
    "docker_17176": "Mutex", "etcd_5509": "Mutex", "etcd_4474": "Chan",
    "grpc_1850": "Chan", "grpc_1293": "Chan", "moby_27782": "Chan_w",
    "grpc_1459": "Chan_w", "moby_256": "Lib",
}
MODES = ["A", "B"]
NOISES = ["none", "blocked", "runnable"]
NOISE_N = 8
RUNS = 3
TIMEOUT = 8

exe = DIR / "dynamic.exe"
print("building ...")
subprocess.run([GO, "build", "-o", str(exe), "."], cwd=str(DIR), env=ENV, check=True)
print("built", exe)

rows = []
for case in CASES:
    for mode in MODES:
        for noise in NOISES:
            for n in range(1, RUNS + 1):
                cmd = [str(exe), "-case", case, "-mode", mode,
                       "-noise", noise, "-noise-n", str(NOISE_N)]
                try:
                    r = subprocess.run(cmd, capture_output=True, text=True,
                                       timeout=TIMEOUT, env=ENV)
                    out = (r.stdout or "") + (r.stderr or "")
                    rc = r.returncode
                    if "all goroutines are asleep" in out:
                        verdict = "detected"
                    elif rc == 0:
                        verdict = "exit0_not_detected"
                    else:
                        verdict = "exit%d" % rc
                except subprocess.TimeoutExpired as e:
                    raw = e.stdout or b""
                    errb = e.stderr or b""
                    if isinstance(raw, bytes):
                        raw = raw.decode("utf-8", "replace")
                    if isinstance(errb, bytes):
                        errb = errb.decode("utf-8", "replace")
                    out = raw + errb
                    rc = "timeout"
                    verdict = "hung_not_detected"
                logname = "%s_%s_%s_%d.log" % (case, mode, noise, n)
                (OUT / logname).write_text(out, encoding="utf-8")
                rows.append([case, CATEGORY[case], mode, noise, NOISE_N, n,
                             verdict, rc, len(out)])
                print("%-13s %-7s %-7s %-8s %d -> %s" %
                      (case, CATEGORY[case], mode, noise, n, verdict))

with open(OUT / "raw_results.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["case", "category", "mode", "noise", "noise_n", "run",
                "verdict", "exit_code", "log_bytes"])
    w.writerows(rows)

# Per-cell summary: majority verdict and detected count out of RUNS.
def majority(vals):
    return max(set(vals), key=vals.count)

cells = []
for case in CASES:
    for mode in MODES:
        for noise in NOISES:
            vals = [r[6] for r in rows
                    if r[0] == case and r[2] == mode and r[3] == noise]
            cells.append([case, CATEGORY[case], mode, noise,
                          majority(vals), vals.count("detected"), RUNS])

with open(OUT / "summary.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["case", "category", "mode", "noise",
                "verdict", "detected_of_3", "runs"])
    w.writerows(cells)

# Aggregate: how many of the 8 cases are detected in each (mode, noise) cell.
aggregate = []
for mode in MODES:
    for noise in NOISES:
        detected = sum(1 for c in cells
                       if c[2] == mode and c[3] == noise and c[5] == RUNS)
        hung = sum(1 for c in cells
                   if c[2] == mode and c[3] == noise
                   and c[4] == "hung_not_detected")
        exit0 = sum(1 for c in cells
                    if c[2] == mode and c[3] == noise
                    and c[4] == "exit0_not_detected")
        aggregate.append([mode, noise, detected, hung, exit0, len(CASES)])

with open(OUT / "aggregate.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["mode", "noise", "cases_detected", "cases_hung",
                "cases_exit0", "cases"])
    w.writerows(aggregate)

print("\n=== AGGREGATE (cases detected / 8) ===")
for a in aggregate:
    print("  mode=%s noise=%-8s detected=%d/8  hung=%d  exit0=%d" %
          (a[0], a[1], a[2], a[3], a[4]))
print("\nwrote", OUT)
