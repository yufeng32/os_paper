# scripts/dynamic — reduced-scale Table 8 reproducers

One Go binary (`main.go`) holds eight pattern-level reproducers selected by `-case`, plus a
Python harness (`run_all.py`) that builds it and runs every case in two modes three times.

## Build & run

```sh
.venv/Scripts/python.exe scripts/dynamic/run_all.py
```

Requires **Go 1.20.14**. All three Python harnesses use the same toolchain selection:

1. `--go <path-to-go-executable>`;
2. the `GO_EXE` environment variable;
3. `.cache/nonblocking-toolchain/go/bin/go.exe`, relative to the repository;
4. `go` found on `PATH`.

On Windows, the repository-local baseline can be prepared with:

```powershell
.venv/Scripts/python.exe scripts/dynamic/nonblocking/prepare_toolchain.py
```

For an existing installation, supply its executable path without changing the source:

```powershell
.venv/Scripts/python.exe scripts/dynamic/run_all.py --go "C:/your-folder/go/bin/go.exe" --output tmp/blocking-rerun
# Alternatively, set this once in the current PowerShell session:
$env:GO_EXE = "C:/your-folder/go/bin/go.exe"
.venv/Scripts/python.exe scripts/dynamic/run_noise.py --output tmp/noise-rerun
.venv/Scripts/python.exe scripts/dynamic/run_noise_threshold.py --output tmp/threshold-rerun
```

Replace `C:/your-folder/go/bin/go.exe` with your installed executable. The selected
version is checked before building. `GOROOT` is derived from that executable;
`GOPATH` and `GOCACHE` use ignored repository-local `.cache/` subdirectories. These
settings apply only to child processes; system configuration is not changed.

Without `--output`, the baseline writes `results/runtime/raw_results.csv`,
`results/runtime/summary.csv` and one `<case>_<mode>_<n>.log` per run. The extension
scripts keep their existing `results/extension/noise/` destination. Existing generated
files are overwritten, so select a new output directory to preserve recorded evidence.
Subprocess output is decoded as UTF-8 so Chinese source paths in Go stack traces are retained.

## Modes

- `-mode A` natural behaviour (a leak exits; a true deadlock hangs).
- `-mode B` `main` blocks on `select{}`, forcing every goroutine asleep.

## Extension (Week 4): background-goroutine noise

`-noise none|blocked|runnable` spawns unrelated goroutines before the case;
`-noise-n` sets their count (default 8). `blocked` goroutines wait on a channel
that is never closed (asleep); `runnable` goroutines yield in a loop. The
extension harness runs 8 cases × 2 modes × 3 noise kinds × 3 runs = 144:

```sh
.venv/Scripts/python.exe scripts/dynamic/run_noise.py
```

Outputs `results/extension/noise/`. Eight blocked goroutines leave A/B detection
unchanged (3/8, 7/8); eight runnable goroutines drop both to 0/8; one runnable
goroutine already suppresses every tested detection cell (`threshold.csv`).

## Cases (all from the workbook's `Reproduced? = 1` blocking set)

| case | project | bug | fix commit | cause | pattern |
| --- | --- | --- | --- | --- | --- |
| docker_17176 | Docker | moby#17176 | 2f16895… | Mutex | `Lock()` early-return missing `Unlock` → next `Lock` blocks |
| etcd_5509 | etcd | etcd#5509 | 1d88130… | Mutex | ABBA lock order → circular deadlock |
| etcd_4474 | etcd | etcd#4474 | 0cb304e… | Chan | unconditional send on unbuffered `commitC`, no receiver |
| grpc_1850 | gRPC | #1850 | 484b3eb… | Chan | flow-control token not returned on error → next acquire blocks |
| grpc_1293 | gRPC | #1293 | 7df48be… | Chan | stream deleted without error → in-flight `RecvMsg` blocks |
| moby_27782 | Docker | moby#27782 | a69a59f… | Chan w/ | consumer waits a later event while producer blocks sending an earlier one |
| grpc_1459 | gRPC | #1459 | c29d638… | Chan w/ | keepalive holds the mutex while waiting on a channel |
| moby_256 | Docker | moby#256 | 58befe3… | Lib | sequential stdout read while the stderr pipe fills → pipe deadlock |

**Excluded:** b01 (`kubernetes#35672`) is a different case and not in the `Reproduced?` set,
so it does not overlap the previous member's work; BoltDB#392 and #240 have no patch in the
pinned dataset and cannot be reconstructed (they are the paper's only two detected cases —
see `comparison.md`).

## Deviation

Pattern-level reconstruction, not the original 2016-era applications (pre-modules,
Godeps/vendor, unbuildable with Go 1.20). Each reproducer keeps only the buggy control flow
identified from the fix-commit patch; the real app's surrounding logic and timing are
omitted. The effect on the Table 8 comparison is discussed in `results/runtime/comparison.md`.
