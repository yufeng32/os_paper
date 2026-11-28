# Week 4 extension — background-goroutine noise around the deadlock detector

Source: this repository's 8-case Table 8 reproducer (`scripts/dynamic/main.go`) and the
Week 4 harness (`scripts/dynamic/run_noise.py`). Machine-readable results:
`raw_results.csv`, `summary.csv`, `aggregate.csv`, `threshold.csv`; one log per run.

## Question

The paper states that Go's built-in deadlock detector fires only when **all** goroutines
are asleep. The existing A/B experiment already shows the difference between a natural
run and a forced all-asleep run. The extension asks a narrower, quantitative question:

> Is the operative condition "no other goroutine exists" or "no **runnable** goroutine
> exists"? And how little unrelated runnable work is needed to suppress the detector?

This matters because a production Go process normally has background goroutines. If one
runnable background goroutine is enough, the detector's quiet-test-environment assumption
is fragile, and "not detected" cannot be read as "no deadlock".

## Design

One factor varied: the kind of unrelated background goroutines started before the case.

| noise | what is spawned | scheduler state |
| --- | --- | --- |
| `none` | nothing | baseline |
| `blocked` | 8 goroutines blocked forever on a channel | asleep, like the buggy goroutines |
| `runnable` | 8 goroutines yielding in a loop | runnable, never all-asleep |

Held fixed: the same 8 cases, modes A (natural) and B (forced all-asleep), 3 runs per
cell, 8 s timeout, Go 1.20.14, same machine, same binary. Matrix: 8 cases × 2 modes ×
3 noise kinds × 3 runs = **144 executions**. A cell is reported as detected only when
all three runs contain `fatal error: all goroutines are asleep - deadlock!`.

## Primary result

| mode | none | blocked (8) | runnable (8) |
| --- | ---: | ---: | ---: |
| **A (natural)** | **3/8** | **3/8** | **0/8** |
| **B (forced all-asleep)** | **7/8** | **7/8** | **0/8** |

All 144 cells are deterministic: every detected cell is 3/3, every non-detected cell is
0/3. `blocked` noise leaves both modes exactly where they were; `runnable` noise removes
every detection, including B's forced mode.

## Per-case outcomes

`D` = detected, `H` = hung with no detector output, `E0` = clean exit with no detector output.

| case | cause | A none | A blocked | A runnable | B none | B blocked | B runnable |
| --- | --- | --- | --- | --- | --- | --- | --- |
| docker_17176 | Mutex | E0 | E0 | E0 | D | D | H |
| etcd_5509 | Mutex | D | D | H | D | D | H |
| etcd_4474 | Chan | E0 | E0 | E0 | D | D | H |
| grpc_1850 | Chan | E0 | E0 | E0 | D | D | H |
| grpc_1293 | Chan | E0 | E0 | E0 | D | D | H |
| moby_27782 | Chan w/ | D | D | H | D | D | H |
| grpc_1459 | Chan w/ | D | D | H | D | D | H |
| moby_256 | Lib | H | H | H | H | H | H |

The four A-mode `E0` cases are the background-leak patterns: their A run exits before a
deadlock can be observed, so noise cannot change their A verdict. The three A-mode `D`
cases are true circular deadlocks. `moby_256` is the OS-pipe case: it hangs in every cell
because its block is not on a Go primitive.

## Threshold check

A supplementary check used **one** runnable goroutine (`-noise-n 1`) in the 10 cells where
a detection was observable: the three A-mode deadlocks and the seven B-mode cases that
detect under `none`/`blocked`. All 10 were `not_detected` (`threshold.csv`). `moby_256`
was excluded because it has no detection baseline; the four A-mode leak cases were
excluded because their A outcome is a clean exit by construction.

So the minimum is not eight: **one runnable background goroutine is already enough** in
every tested cell. Eight was a conservative choice for the primary matrix.

## Interpretation

1. **The condition is "no runnable goroutine", not "no extra goroutine".** Eight extra
   goroutines that are asleep (`blocked`) change nothing: the detector still fires. This
   rules out the simpler explanation that any additional goroutine breaks the check.
2. **B is not a robust upper bound.** B's 7/8 depends on a quiet process. Add one
   runnable, unrelated goroutine and B falls to 0/8, even though `main` is still blocked
   on `select{}`. The forced mode is a diagnostic of the precondition, not a production
   detection rate.
3. **The precondition is easy to break.** A single background goroutine that never
   blocks is sufficient in all tested cells. A production service with a metrics loop,
   a keepalive, or any busy worker can therefore mask a deadlock from this detector.
4. **Relation to the paper.** The paper states the all-asleep limitation qualitatively.
   This extension turns it into a controlled manipulation with a quantified collapse
   (A 3/8 → 0/8, B 7/8 → 0/8) and separates runnable from blocked background work. It
   does not revise the paper's 2/21 rate or our 3/8 natural rate; it explains one
   mechanism by which either rate can be environment-dependent.
5. **"Not detected" is not "no bug".** In the `runnable` cells the process still hangs
   (H), but the detector stays silent. The absence of a report is an observation about
   the detector's precondition, not about the program's correctness.

## Limitations

- Pattern-level reconstruction, 8 cases, one machine; the noise goroutines are synthetic
  and do no real work. The result shows that the precondition is fragile, not how often a
  particular production service would suppress the detector.
- The 8 s timeout is the same as the main experiment. A runnable cell that times out is
  classified `hung_not_detected`; the log contains no fatal report, which is the intended
  signal.
- The threshold check used one run per cell (10 cells), not the full 3-run matrix; it is
  a supplementary minimum check, not a new detection-rate estimate.
- `moby_256` remains undetected in every cell for the independent reason that its block
  is on OS pipe I/O, not a Go primitive.

## Traceability

```sh
.venv/Scripts/python.exe scripts/dynamic/run_noise.py
```

The harness builds `scripts/dynamic/dynamic.exe`, runs the 144-cell matrix, and writes
`raw_results.csv`, `summary.csv`, `aggregate.csv` and one `<case>_<mode>_<noise>_<run>.log`
per execution. `scripts/dynamic/run_noise_threshold.py` reproduces the supplementary
`-noise-n 1` check and writes `threshold.csv` plus one threshold log per cell.
