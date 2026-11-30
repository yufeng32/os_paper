# Reproducing *Understanding Real-World Concurrency Bugs in Go* at Reduced Scale

**CS340 Operating Systems — Research Paper Replication**
Group: 1240029057 陈钰丰 (yufeng32), 1240026499 沈默 (woshimoshen), 1240026895 章钧钧 (siriuszhang06-wq), 1240029367 邵杰 (shao248).
**Status:** Final version (v1.0), 2026-11-30. Non-blocking results are integrated; the one-factor Extension is complete (Section 5); raw and summarised results are in `results/extension/noise/`.

## Abstract

We reproduce selected results of Tu et al., *Understanding Real-World Concurrency Bugs in Go* (ASPLOS 2019), using a pinned annotation audit and standalone bug-pattern reconstructions. Table 5's behaviour totals match, while one root-cause margin retains a documented source discrepancy. Tables 6–7 and 9–11 match cell-for-cell. In the eight-case blocking experiment, the built-in detector reports three cases naturally and seven when every goroutine is forced asleep; the paper reports two of 21. The non-blocking addition assesses 23 workbook-flagged candidate commits through buggy/fixed programs. Across 27,600 executions, 14 candidates show target behavioral failures and eight show only target races; one historical timer candidate remains unobserved. Each of three 100-run batches reports target races for 18/23 candidates, with all fixed controls clean. The paper's Table 12 used 20 cases and detected 10. Different cohort membership, reconstructed workloads and library behavior prevent exact-rate comparison. A one-factor extension varies unrelated background goroutines: eight blocked goroutines leave natural detection at 3/8 and forced detection at 7/8, while eight runnable goroutines drop both to 0/8; one runnable goroutine is already sufficient in every tested detection cell. The operative condition is therefore the absence of any runnable goroutine, not merely the absence of application progress. Every result traces to a script and retained log; neither runtime experiment builds the complete historical applications.

## 1. Introduction and Claims

### 1.1 Paper and problem

Go encourages message passing (channels) over shared memory, on the belief that explicit message passing is less error-prone. The paper performs the first systematic, empirical study of real Go concurrency bugs across six production applications (Docker, Kubernetes, etcd, CockroachDB, gRPC, BoltDB), classifying 171 bugs along two orthogonal axes — **behaviour** (blocking / non-blocking) and **cause** (shared memory / message passing) — and evaluating two built-in detectors. Its headline finding is qualified rather than absolute: message passing is not inherently safer than shared memory; it reduces non-blocking bugs but can introduce blocking bugs, and about 58% of blocking bugs are caused by message passing.

### 1.2 Claims tested

- **C1 (Tables 5–7 and 9–11).** The published behaviour counts, blocking root-cause/fix cross-tabs, and non-blocking root-cause/fix tables are recoverable from the pinned workbook.
- **C2 (Table 8).** The built-in Go deadlock detector finds only a subset of the blocking bugs.
- **C3 (Table 12, different cohort).** Race-detector warnings cover only part of the non-blocking candidate mechanisms; logical non-blocking failures must be measured separately from data races.

### 1.3 Scope

Reduced scale, stated up front. We audit Tables 5–7 and 9–11 from the workbook, and evaluate Table 8 on 8 of the 21 blocking bugs. For the non-blocking addition we assess all 23 commit records marked `Reproduced? = 1`, using standalone buggy/fixed patterns. The paper's Table 12 used 20 cases; its exact membership has not been recovered. We do not build the historical applications or claim identical detector workloads (see 2.4).

## 2. Reproduction Setup

### 2.1 Starting code and commits

**Table R1. Starting code and pinned input.**

| Item | Value |
| --- | --- |
| Repository | https://github.com/yufeng32/os_paper |
| Starting commit | `fae5844` (Table 5 audit, 2026-11-08, UTC+08:00) |
| Dataset | `system-pclub/go-concurrency-bugs` at `f2655063…` |
| Workbook | `bug table.xlsx`, SHA-256 `a0e5f010…` |

Table 5, 6, 7 reuse the same inclusion rule (`scripts/analyze.py: parse_rows`), which yields the paper's 85 blocking and 86 non-blocking records. The two ambiguous blocking records are assigned explicitly: Docker `moby#25384` (WaitGroup-only) → Wait; Kubernetes `kubernetes#11298` (wait + channel-mixing) → Chan w/.

### 2.2 Host and toolchain environment

**Table R2. Recorded experimental environment.**

| Item | Value |
| --- | --- |
| Host | Lenovo 83LT laptop |
| CPU | AMD Ryzen 9 8940HX with Radeon Graphics, 16 cores / 32 logical processors, 2.4 GHz nominal |
| Memory | 16 GB (15.3 GiB usable) |
| OS | Windows 11 Home (Chinese), 64-bit (x86-64), build 10.0.26300 |
| Python | Blocking and extension: 3.12.3; non-blocking portable runner: 3.12.13; openpyxl 3.1.5, et-xmlfile 2.0.0 |
| Go (runtime) | go1.20.14 windows/amd64 |
| C compiler | Blocking and extension: MinGW gcc 8.1.0 (unused in Table 8); non-blocking portable runner: MinGW-W64 gcc 16.1.0 |
| Container | `python:3.12.13-slim-bookworm` pins the Python audits |

All blocking, non-blocking and extension runs executed on this host. The non-blocking
runner used portable Python 3.12.13 and gcc 16.1.0; those are toolchain versions, not a
different machine. The blocking and extension runs used the project virtualenv (Python
3.12.3) and MinGW gcc 8.1.0. The recorded CPU, memory and OS are therefore the same
hardware for every runtime result in this report.

### 2.3 Workloads and inputs

- Static audits: the pinned workbook, verified byte-for-byte by SHA-256.
- Runtime (Table 8): 8 of the 21 blocking bugs marked `Reproduced? = 1`, chosen to span Mutex (2), Chan (3), Chan w/ (2) and Messaging Lib (1). Each case is a standalone Go program that keeps only the buggy control flow extracted from the fix-commit patch.
- Runtime (extension): the same 8 cases with no, 8 blocked or 8 runnable background goroutines, A/B, 3 runs per cell (144 executions); same Go binary and 8 s timeout.
- Runtime (non-blocking): 23 candidate commits, with 13 traditional, 4 anonymous-function, 2 shared-library and 4 channel labels. The paper has only one channel case in its 20-case sample. Each reconstructed case has buggy/fixed variants under ordinary and `-race` builds. Three batches each use 100 independent process runs per combination (27,600 total); controlled diagnostics are separate. Eight same-combination repetitions can overlap, each with GOMAXPROCS=2. GORACE removes the exit delay after workers have joined. These settings are recorded and are deviations from the historical experiment.

### 2.4 Deviations

**Table R3. Deviations from the paper.**

| Item | Paper | Ours | Reason |
| --- | --- | --- | --- |
| Method | Built and ran the historical applications | Pattern-level reconstruction | 2016-era trees are pre-modules and unbuildable with Go 1.20 |
| Runtime sample | 21 blocking bugs | 8 (2 Mutex, 3 Chan, 2 Chan w/, 1 Lib) | Reduced scale; BoltDB#392/#240 lack patches |
| Repetitions | One run (blocking is deterministic) | 3 runs per case | Course requirement; confirms determinism |
| Detector modes | Natural | A natural; B forced all-asleep | B isolates the all-asleep precondition |
| Environment | Paper's machines | This host: Lenovo 83LT, Ryzen 9 8940HX, 16 GB, Windows 11 10.0.26300; Go 1.20.14 | Recorded on the actual machine; the non-blocking portable Python/gcc toolchain is noted in Table R2 |
| Non-blocking sample | 20 cases, including 1 channel case | 23 workbook candidates, including 4 channel cases | Exact paper membership is not established; candidates are not silently dropped |
| Non-blocking libraries | Historical Go/dependencies | Timer API pattern retained; old context formatter explicitly modeled | Modern context no longer formats non-Stringer values; case-level substitutions are documented |
| Checkpoint model | Shared slice copied after Unlock | Immutable backing plus scalar published length; copy reads length outside/inside mu | Preserves missed-lock mechanism while excluding unsafe multiword-header tearing; preliminary rejected attempt retained |

## 3. Results

Captions R1-R15 number tables in this report; references to the original paper retain its table numbers.

### 3.1 Table 5 — taxonomy

Behaviour totals match (85 blocking, 86 non-blocking). Root-cause marginals: 106 shared-memory (paper 105, +1) and 66 message-passing. The +1 is one Kubernetes record with both root-cause flags set, retained rather than repaired.

### 3.2 Table 6 — blocking root causes (36/36 cells match)

Total: Mutex 28, RWMutex 5, Wait 3, Chan 29, Chan w/ 16, Lib 4 = 85. Message passing (Chan 29 + Chan w/ 16 + Lib 4 = 49) is 58% of blocking bugs — Observation 3 reproduced. See `results/table6/comparison.md`.

### 3.3 Table 7 — blocking fix strategies (30/30 cells match)

Total: Adds 31, Moves 14, Changes 9, Removes 21, Misc 10 = 85. See `results/table7/comparison.md`.

### 3.4 Table 8 — built-in deadlock detector (reduced scale)

**Table R4. Blocking detector comparison with paper Table 8.**

| Root cause | Paper used / detected | Ours A used / detected | Ours B used / detected |
| --- | ---: | ---: | ---: |
| Mutex | 7 / 1 | 2 / 1 | 2 / 2 |
| Chan | 8 / 0 | 3 / 0 | 3 / 3 |
| Chan w/ | 4 / 1 | 2 / 2 | 2 / 2 |
| Messaging Lib | 2 / 0 | 1 / 0 | 1 / 0 |
| **Total** | **21 / 2 (9.5%)** | **8 / 3 (37.5%)** | **8 / 7 (87.5%)** |

Table R5 reports detection rates across three repetitions of the eight-case matrix, computed from `results/runtime/raw_results.csv`. Each repetition contains the same eight cases in each mode.

**Table R5. Blocking detection rates across three repetitions (eight cases per mode).**

| Mode | Detected cases in repetitions 1, 2, 3 | Detection rate (mean ± sample SD) |
| --- | --- | ---: |
| A (natural) | 3/8, 3/8, 3/8 | 37.50% ± 0.00 pp |
| B (forced all-asleep) | 7/8, 7/8, 7/8 | 87.50% ± 0.00 pp |

Here and in Table R13, pp denotes percentage points. The sample SD is computed across the three repetition-level rates; zero SD describes these observed repetitions only and does not establish deterministic behaviour under other settings. See `results/runtime/comparison.md` and the per-run logs.

### 3.5 Tables 9–11 — non-blocking static audit

All 86 non-blocking records are retained. Table 9 matches 36/36 non-total cells,
Table 10 matches 30/30 and Table 11 matches 42/42. Root-cause totals are
46 traditional, 11 anonymous-function, 6 WaitGroup, 6 shared-library,
16 channel and 1 message-library. Fix-strategy totals are 42 Adds, 17 Moves,
10 Bypass, 14 Private and 3 Misc. In Table 11, Channel unions channel/select
flags and Misc unions once/go flags per record; other primitive columns overlap.
These findings recover annotations and arithmetic rather than independent ground truth.


Tables R6-R8 give the full audits corresponding to the paper's Tables 9-11. Each table is copied from its `results/nonblocking/tableN/comparison.md` source; all non-total cells equal the paper values (0/36, 0/30 and 0/42 differences, respectively).

**Table R6. Non-blocking root causes by application (paper Table 9; all values match).**

| Group | traditional | anonymous | waitgroup | shared_lib | channel | message_lib |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Docker | 9 | 6 | 0 | 1 | 6 | 1 |
| Kubernetes | 8 | 3 | 1 | 0 | 5 | 0 |
| etcd | 9 | 0 | 2 | 2 | 3 | 0 |
| CockroachDB | 10 | 1 | 3 | 2 | 0 | 0 |
| gRPC | 8 | 1 | 0 | 1 | 2 | 0 |
| BoltDB | 2 | 0 | 0 | 0 | 0 | 0 |
| Total | 46 | 11 | 6 | 6 | 16 | 1 |

**Table R7. Non-blocking fix strategies by root cause (paper Table 10; all values match).**

| Group | Adds | Moves | Bypass | Private | Misc |
| --- | ---: | ---: | ---: | ---: | ---: |
| traditional | 27 | 4 | 5 | 10 | 0 |
| anonymous | 5 | 2 | 0 | 4 | 0 |
| waitgroup | 3 | 2 | 1 | 0 | 0 |
| shared_lib | 1 | 2 | 1 | 0 | 2 |
| channel | 6 | 7 | 3 | 0 | 0 |
| message_lib | 0 | 0 | 0 | 0 | 1 |
| Total | 42 | 17 | 10 | 14 | 3 |

**Table R8. Non-blocking fix primitives by root cause (paper Table 11; all values match).**

| Group | Mutex | Channel | Atomic | WaitGroup | Cond | Misc | None |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| traditional | 24 | 3 | 6 | 0 | 0 | 0 | 13 |
| anonymous | 3 | 2 | 3 | 0 | 0 | 0 | 3 |
| waitgroup | 2 | 0 | 0 | 4 | 3 | 0 | 0 |
| shared_lib | 0 | 2 | 1 | 1 | 0 | 1 | 2 |
| channel | 3 | 11 | 0 | 2 | 1 | 2 | 1 |
| message_lib | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| Total | 32 | 19 | 10 | 7 | 4 | 3 | 19 |

### 3.6 Non-blocking detector comparison — different cohort

**Table R9. Non-blocking detector comparison with paper Table 12 (different cohorts).**

| Cause | Paper used/detected | Our candidates/reported per batch |
| --- | ---: | ---: |
| Traditional | 13/7 | 13/12 |
| Anonymous function | 4/3 | 4/4 |
| Shared-memory library | 2/0 | 2/1 |
| Channel misuse | 1/0 | 4/1 |
| **Total** | **20/10** | **23/18** |

Three batches of 100 runs per case/variant/build produce 27,600 executions:
14 candidates exhibit a wrong result, target panic or ordering violation;
8 have target race reports without a separate visible error; one remains
unobserved. All 23 fixed controls pass across 13,800 executions, and there are
zero infrastructure errors. Every batch reports 18/23 candidates within its
100-run budget (candidate warning coverage 78.26%, sample SD 0.00 percentage points).
The unobserved candidate remains in the candidate table and is not classified
as an established detector miss. The denominator describes assessed candidates,
not independently confirmed failures on every run.

Four observed mechanisms have no target race warning: the missed stdin-close
notification, deferred close of an uninitialized channel, Write after WriteStatus,
and Close preceding transaction completion. Their symptoms are distinct from
the conflicting shared-memory accesses reported by `-race`. The historical
etcd#3593 timer pattern remains unobserved. The context formatter is explicitly
reconstructed from historical Go semantics; the checkpoint model uses a scalar
publication count to preserve a missed-lock access without corrupting result metadata.

The 23-candidate sample differs from the paper's 20-case sample in channel
membership (four versus one), and its exact 20-case identity is unknown.
Isolating and repeating the key operations changes the workload; library and
toolchain differences also matter. The higher warning coverage therefore does
not establish better detector accuracy than the paper. Controlled diagnostics
are separate. The full natural archive contains all 27,600 hashed logs, and
verification confirms every matrix cell, classification and case summary.

### 3.7 Traceability

**Table R10. Result-to-script traceability.**

| Result | Script | Output |
| --- | --- | --- |
| Table 5 | `run.py`, `scripts/analyze.py` | `results/table5/` |
| Tables 6–7 | `scripts/analyze_table6_7.py` | `results/table6/`, `results/table7/` |
| Table 8 | `scripts/dynamic/run_all.py` | `results/runtime/` |
| Tables 9–11 | `scripts/analyze_nonblocking.py` | `results/nonblocking/table9/`, `table10/`, `table11/` |
| Table 12 comparison | `scripts/dynamic/nonblocking/run.py` | `results/nonblocking/runtime/` |
| Extension (background noise) | `scripts/dynamic/run_noise.py`, `run_noise_threshold.py` | `results/extension/noise/` |

Commands are listed in [`README.md`](../README.md); every script writes only within its
stated output directory.

## 4. Analysis of Discrepancies

### 4.1 Claim verdicts

- **C1: supported with one documented exception.** Behaviour totals and Tables 6–7/9–11 match; Table 5's root-cause marginal is only partially recovered: 106 shared-memory vs the paper's 105, because one Kubernetes record carries both root-cause flags. The +1 exception is retained rather than repaired, so the verdict does not hide it.
- **C2: partially supported.** The qualitative claim (the detector misses most blocking bugs) holds; the exact 2/21 rate does not transfer at this scale. The Week 4 extension (Section 5) shows why the precondition is fragile: one runnable background goroutine is enough to suppress detection in every tested cell.
- **C3: partially supported for reconstructed workloads.** Four observed non-blocking mechanisms have no target race warning, but the exact original 10/20 detector result is not reproduced. The differing cohort and workloads prevent a direct accuracy comparison.

### 4.2 Gaps and their explanation

- **A vs B (3/8 vs 7/8).** The four background-leak cases (docker_17176, etcd_4474, grpc_1850, grpc_1293) are missed naturally because the leaked goroutine coexists with a running/exiting process, so "all goroutines asleep" never holds; forcing all-asleep detects them. This isolates the detector's precondition.
- **moby#256 (Lib) never detected.** Its deadlock is on OS pipe I/O, not a Go primitive; the detector only inspects goroutines blocked on Go primitives.
- **Ours 37.5% > paper 9.5%.** (1) The eight reconstructable cases are biased toward true circular deadlocks; (2) the paper's two detected cases are BoltDB#392/#240, which have no patch in the pinned dataset; (3) our true-deadlock cases have `main` waiting, as a hung program would.

### 4.3 Evidence

Every claim above is backed by a logged run: `results/runtime/raw_results.csv`, `results/runtime/summary.csv`, and one `<case>_<mode>_<n>.log` per run (containing either the detector's `fatal error: all goroutines are asleep` and a goroutine dump, a clean exit, or a timeout with no detector output).

For the non-blocking addition, `results/nonblocking/table9/` through `table11/`
contain cell comparisons, while `runtime/` contains all 27,600 execution records
and logs.zip. `verification.json` confirms every archived hash, matrix cell,
classification and case summary. `diagnostic/` preserves 276 separate controlled
runs; `model_validation/` preserves 1,200 scalar-model validation runs. The
interrupted composite-header attempt, including the rejected output identity,
is retained separately under `preliminary/` and excluded from final statistics.

For the extension, `results/extension/noise/` contains 144 per-run logs,
`raw_results.csv`, `summary.csv`, `aggregate.csv`, the per-case table in
`comparison.md`, and `threshold.csv` for the ten-cell one-runnable-goroutine check.

### 4.4 Limitations

- Pattern-level reconstruction omits the applications' surrounding logic and timing; it shows that a bug **can** block, not how often it does in production.
- 8 of 21 cases; two of the paper's detected cases are unreconstructable here.
- The non-blocking addition reconstructs patterns rather than original applications. Its 23 candidate records differ from the paper's 20-case detector sample, and its seed values do not reproduce OS scheduling. A candidate with no observed error or target warning is not an established detector miss.
- The extension's background goroutines are synthetic and run on one machine; it shows that the detector's precondition is easy to break, not how often a particular production service would suppress a report.

## 5. Extension — background-goroutine noise

### 5.1 Question

The paper states that the built-in deadlock detector fires only when all goroutines are
asleep. The existing A/B experiment already shows that forcing `main` to block turns
three natural detections into seven. The extension asks a narrower question:

> Is the operative condition "no other goroutine exists" or "no **runnable** goroutine
> exists" — and how little unrelated runnable work is enough to suppress the detector?

A production Go process normally has background goroutines. If one runnable background
goroutine is enough, the detector's quiet-test-environment assumption is fragile, and
"not detected" cannot be read as "no deadlock".

### 5.2 Design

One factor is varied: the kind of unrelated background goroutines started before the
case runs. Everything else is held fixed: the same 8 cases, modes A and B, 3 runs per
cell, 8 s timeout, Go 1.20.14 and the same machine.

**Table R11. Background-noise conditions.**

| noise | what is spawned | scheduler state |
| --- | --- | --- |
| `none` | nothing | baseline |
| `blocked` | 8 goroutines blocked forever on a channel | asleep, like the buggy goroutines |
| `runnable` | 8 goroutines yielding in a loop | runnable, never all-asleep |

Matrix: 8 cases × 2 modes × 3 noise kinds × 3 runs = **144 executions**. A cell counts as
detected only when all three runs contain `fatal error: all goroutines are asleep -
deadlock!`.

### 5.3 Result

**Table R12. Detected cases under background noise (eight cases per mode).**

| mode | none | blocked (8) | runnable (8) |
| --- | ---: | ---: | ---: |
| **A (natural)** | **3/8** | **3/8** | **0/8** |
| **B (forced all-asleep)** | **7/8** | **7/8** | **0/8** |

<img src="figures/extension_noise.png" alt="Figure R1: detected cases under background-goroutine noise" width="620">

*Figure R1. Background-goroutine noise: detected cases per mode (eight cases per bar; three runs per cell). A = natural; B = forced all-asleep. The 0% bars mean no detector report, not absence of a bug.*

The matrix contains 144 executions across 48 case/mode/noise cells: each detected cell
is 3/3 and each non-detected cell is 0/3 in the recorded repetitions. `blocked` noise leaves both modes unchanged; `runnable` noise removes every
detection, including B's forced mode. The four A-mode background-leak cases exit cleanly
in all three noise conditions; the three A-mode circular deadlocks are detected under
`none` and `blocked` but only hang under `runnable`; `moby_256` hangs in every cell
because its block is on OS pipe I/O, not a Go primitive.

A supplementary check used **one** runnable goroutine (`-noise-n 1`) in the ten cells
where a detection was observable (three A-mode deadlocks and the seven B-mode cases with
a detection baseline). All ten were not detected. One runnable background goroutine is
therefore already sufficient in every tested cell; eight was a conservative choice.

Table R13 reports the mean and sample SD across three repetition-level detection rates for each mode/noise condition. Each repetition assesses the same eight cases; pp denotes percentage points. Zero sample SD describes these three repetitions only.

**Table R13. Background-noise detection rates across three repetitions.**

| Mode | Noise | Detected cases in repetitions 1, 2, 3 | Detection rate (mean ± sample SD) |
| --- | --- | --- | ---: |
| A | none | 3/8, 3/8, 3/8 | 37.50% ± 0.00 pp |
| A | blocked | 3/8, 3/8, 3/8 | 37.50% ± 0.00 pp |
| A | runnable | 0/8, 0/8, 0/8 | 0.00% ± 0.00 pp |
| B | none | 7/8, 7/8, 7/8 | 87.50% ± 0.00 pp |
| B | blocked | 7/8, 7/8, 7/8 | 87.50% ± 0.00 pp |
| B | runnable | 0/8, 0/8, 0/8 | 0.00% ± 0.00 pp |

Table R14 preserves the per-case outcomes from `results/extension/noise/comparison.md`. D = detected; H = hung with no detector output; E0 = clean exit with no detector output.

**Table R14. Per-case background-noise outcomes.**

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

### 5.4 Interpretation

1. **The condition is "no runnable goroutine", not "no extra goroutine".** Eight extra
   goroutines that are asleep change nothing. This rules out the simpler explanation that
   any additional goroutine breaks the detector.
2. **B is not a robust upper bound.** B's 7/8 depends on a quiet process. Add one
   runnable, unrelated goroutine and B falls to 0/8 even though `main` is still blocked
   on `select{}`. The forced mode is a diagnostic of the precondition, not a production
   detection rate.
3. **The precondition is easy to break.** A single background goroutine that never blocks
   is sufficient in all tested cells. A service with a metrics loop, keepalive or busy
   worker can therefore mask a deadlock from this detector.
4. **Relation to the paper.** The paper states the all-asleep limitation qualitatively.
   The extension turns it into a controlled manipulation with a quantified collapse
   (A 3/8 → 0/8, B 7/8 → 0/8) and separates runnable from blocked background work. It
   does not revise the paper's 2/21 rate or our 3/8 natural rate; it explains one
   mechanism by which either rate can be environment-dependent.
5. **"Not detected" is not "no bug".** In the `runnable` cells the process still hangs,
   but the detector stays silent. The absence of a report is an observation about the
   detector's precondition, not about the program's correctness.

### 5.5 Limitations

The noise goroutines are synthetic and do no real work; the experiment shows that the
precondition is fragile, not how often a particular production service would suppress
the detector. The reconstruction is pattern-level (8 cases, one machine, 8 s timeout),
and the threshold check used one run per cell rather than the full 3-run matrix. These
limits are stated rather than hidden; the direction of the result is clear even if the
production frequency is not.

### 5.6 Traceability

`scripts/dynamic/run_noise.py` builds the same binary and runs the 144-cell matrix into
`results/extension/noise/`, with `raw_results.csv`, `summary.csv`, `aggregate.csv`,
`threshold.csv`, `comparison.md` and one log per execution. The supplementary
`threshold.csv` is reproduced by `scripts/dynamic/run_noise_threshold.py`. Commands:

```sh
.venv/Scripts/python.exe scripts/dynamic/run_noise.py
.venv/Scripts/python.exe scripts/dynamic/run_noise_threshold.py
```

## 6. Conclusion

The pinned workbook recovers the behaviour totals and the blocking/non-blocking
root-cause and fix tables, with the documented Table 5 root-cause discrepancy
retained. The blocking detector experiment reproduces the all-asleep and I/O
boundaries on a reduced subset. The non-blocking reconstructions demonstrate
both target data races and observable failures outside race detection, while
one historical timer candidate remains unobserved. Cohort, workload and library
differences prevent reproducing the original detector rates exactly. The Week 4 extension
sharpens the detector boundary: adding a single unrelated runnable goroutine suppresses
both natural and forced detection, so the precondition is the absence of runnable work,
not merely the absence of application progress.
**Overall verdict: partially reproduced.**

### Lessons learned

1. Reproducing a data-classification paper from its own dataset recovers its arithmetic but not the independent correctness of every label.
2. Reproducing a detector evaluation requires reconstructing the blocking condition, and Go's detector only speaks when every goroutine is asleep — a precondition easy to overlook and easy to accidentally satisfy with a spurious `main` block.
3. Missing patches (two BoltDB cases) can remove exactly the cases that matter, and must be reported as a deviation rather than hidden.
4. A non-blocking failure and a data-race report are different observations. Lost notifications, invalid channel operations and transaction-order violations require their own symptom checks, while an unobserved historical library candidate must remain unconfirmed.
5. A detector's precondition should be measured, not assumed: one unrelated runnable goroutine was enough to suppress every detection in the extension, so quiet-environment rates need an explicit environment statement.

## Contribution and AI usage

**Contribution statement.** Each substantive commit is listed under its author, taken from `git log`; no contribution is inferred from merge ownership.

**Table R15. Member contributions.**

| Week | Commit | Author and contribution |
| --- | --- | --- |
| W1 | `fae5844` | **1240029057 陈钰丰**: Table 5 audit, pinned dataset acquisition, README, reading notes, tests |
| W2 | `aa15909` | **1240026499 沈默**: Kubernetes `ListAndWatch` blocking-bug feasibility study (retired in `e32a676`) |
| W2 | `e32a676` | **1240026895 章钧钧**: pinned environment, Dockerfile/Makefile/preflight, scope and attribution |
| W3 | `dfa0976` | **1240026499 沈默**: b01 (`kubernetes#35672`) ListAndWatch resync goroutine-leak runtime case |
| W3 | `31afe44` | **1240029367 邵杰**: Tables 6–7 audit, Table 8 reduced runtime subset, report skeleton |
| W4 | `91a09df` | **1240029057 陈钰丰**: non-blocking audit and race-detector experiments |
| W4 | `012b589` | **1240029367 邵杰**: background-goroutine noise extension, Table 6 denominator correction, non-blocking integration and final report |
| W4 | `42167bb` | **1240029057 陈钰丰**: v1.0 integration: portable harnesses, reproducible README commands and final report updates |
| W4 | `9eccb76` | **1240029367 邵杰**: final report integration: host hardware details and regenerated PDF |

**AI usage statement.** The code skeleton was generated by AI; the content was populated and the results were statistically summarized by team members, with the final output then reviewed by AI. No generated text is presented as a runtime measurement: every reported number comes from executing this repository's own scripts, with commands and raw outputs retained under `results/`.

## References

1. T. Tu, X. Liu, L. Song, Y. Zhang. *Understanding Real-World Concurrency Bugs in Go.* ASPLOS 2019. DOI 10.1145/3297858.3304069.
2. Dataset: https://github.com/system-pclub/go-concurrency-bugs
3. Course brief: CS340 Research Paper Replication, 2026–2027.
