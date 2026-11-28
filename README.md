# Simplified TAGE branch predictor in ChampSim

Implementation of a simplified **TAGE** predictor (base predictor + 4 tagged tables) in ChampSim's branch-predictor
interface, compared with **bimodal** and **gshare** on three SPEC CPU2006 traces. We measure how the number of tables,
the history lengths and the total storage affect the **ChampSim overall branch MPKI** (mispredictions of all branch
types per 1000 instructions, the figure ChampSim prints on its "Branch Prediction Accuracy" line; lower is better) and
**IPC** (instructions per cycle; higher is better).

References: Seznec & Michaud, *A case for (partially) tagged geometric history length branch prediction*, JILP 2006
(primary); Seznec, *A new case for the TAGE branch predictor*, MICRO 2011 (supplementary).
The report is `TAGE_report.docx` / `TAGE_report.pdf` (3 pages).

## 1. The predictors (`branch/`)
**TAGE** (`branch/tage/`)

| Part | Choice |
|---|---|
| Base predictor T0 | Bimodal table, 2-bit counters, indexed by PC (default 8192 entries) |
| Tagged tables T1..T4 | 1024 entries each by default; entry = 9-bit partial tag + 3-bit signed counter + 2-bit useful counter `u` (14 bits) |
| History lengths | Geometric series 5, 15, 44, 130 (global branch history, XOR-folded to index and tag width) |
| Prediction | The matching table with the longest history is the *provider*; if no tag matches, the base predictor answers. The next match (or the base) is the *alternate* |
| Update | The provider's counter moves toward the outcome. `u` goes up when the provider is right and the alternate wrong, down in the opposite case |
| Allocation | On a misprediction, the first longer-history table whose entry has `u = 0` gets a new entry (weak counter, `u = 0`). If none is free, `u` of the candidates is decremented |
| Aging | All `u` counters are halved every 2^18 updates |

Relation to the 2006 paper (Section 3.2.2): the paper favors the shorter of two eligible tables probabilistically (twice as
likely) and alternately clears the most- and least-significant columns of the `u` bits every 256K branches. Our simplified
version picks the first eligible table and halves all `u` counters every 2^18 updates.

**Zero-tag initialization (deliberate simplification).** An untouched entry starts as tag 0, counter 0, `u` 0 and there is no
valid bit, so a computed tag of 0 can match an entry that was never allocated. We kept this to preserve the entry format
and the storage accounting (so earlier TAGE runs stay valid). Its effect on MPKI has not been measured.

**Training policy (all three predictors).** Every branch passed to `last_branch_result` trains the predictor, whatever its type,
as in ChampSim's built-in predictors. Bimodal updates its counter. gshare updates the counter selected with the *old*
history and then shifts the outcome into the history exactly once. Storage counts only the predictor tables (counters,
tags, `u`); history registers are excluded for every predictor. For a budget, TAGE gets about 1/8 in the base table and the
rest is split over the tagged tables with sizes rounded down to a power of two (16 KB: 8192-entry base and four 2048-entry
tables; default configuration: 9 KB). Bimodal and gshare use 2^n 2-bit counters (gshare history length n).

All parameters are set by environment variables (`TAGE_NT`, `TAGE_LENS`, `TAGE_LOGT`, `TAGE_TAG`, `TAGE_LOGBASE`,
`TAGE_UPERIOD`, `BP_LOGSIZE`, `GS_LOGSIZE`), so one binary per predictor runs every experiment.

## 2. Layout
```
branch/tage, bimodalp, gsharep   the three predictors (copied into ChampSim by setup.sh)
setup.sh                         installs them into ChampSim and builds champsim_tage / _bimodalp / _gsharep
run_experiments.py               runs the experiments, writes a CSV (resumable; skips rows already in the output file)
merge_baseline_rerun.py          replaces ONLY the E1 bimodal/gshare rows of results/results.csv after a rerun
make_figures.py                  draws results/figures/*.png from results/results.csv
report_src/                      make_report.py (all numbers/claims/figures from the CSV, README results block),
                                 build_report.js (builds TAGE_report.docx)
results/results.csv              all results; results/archive/ holds superseded rows
original_version/                the first version of this project, kept unchanged for reference
```

## 3. Build and run (Linux / WSL, fresh checkout)
ChampSim commit used: `5f0be14a12f81baec35583dd4721afa654e93981`.
```bash
git clone https://github.com/radheshyam2006/TAGE-Predictor.git ~/TAGE-Predictor
git clone --recursive https://github.com/ChampSim/ChampSim.git ~/ChampSim
cd ~/ChampSim && git checkout 5f0be14a12f81baec35583dd4721afa654e93981 && git submodule update --init
vcpkg/bootstrap-vcpkg.sh && vcpkg/vcpkg install
cd ~/TAGE-Predictor && bash setup.sh ~/ChampSim      # builds the three binaries with a 15-cycle mispredict penalty
```
Traces (put them in `~/traces`): 400.perlbench-41B, 403.gcc-16B, 445.gobmk-17B from
`https://dpc3.compas.cs.stonybrook.edu/champsim-traces/speccpu/`.
```bash
# reproduce all results into a NEW file (the runner skips rows that already exist in its output file)
python3 run_experiments.py --champsim ~/ChampSim/bin --traces ~/traces --warmup 5000000 --sim 20000000 \
        --exp E1,E2,E3 --jobs 6 --out results/my_results.csv
```
**Rerun of the baselines only (30 runs: bimodal and gshare x 3 traces x 4/8/16/32/64 KB), then merge:**
```bash
python3 run_experiments.py --champsim ~/ChampSim/bin --traces ~/traces --warmup 5000000 --sim 20000000 \
        --exp E1 --predictors bimodal,gshare --tag all-branch-training --jobs 6 --out results/e1_baselines_rerun.csv
python3 merge_baseline_rerun.py --new results/e1_baselines_rerun.csv --main results/results.csv
python3 make_figures.py && python3 report_src/make_report.py && (cd report_src && node build_report.js)
```
The merge refuses unless all 30 runs are present, once each, with the expected warmup/simulation length; it archives the
old rows in `results/archive/` and leaves every other row (TAGE, E0, E2, E3) untouched.
`build_report.js` needs the `docx` package (run `npm install docx` once inside `report_src/`); export the PDF from Word or LibreOffice.

## 4. Results
<!-- RESULTS:BEGIN -->
Setup: 5M warmup + 20M measured instructions per run, mispredict penalty 15 cycles, each setting run once. Metric: **ChampSim overall branch MPKI** (mispredictions of all branch types per 1000 instructions, as printed by ChampSim). Storage counts only the predictor tables (counters, tags, `u`).

> **PENDING: bimodal and gshare were changed to train on every branch (like TAGE); their 30 E1 runs must be repeated (see README) before any comparison with them can be reported.**

### E1: equal storage (average over the three traces)

| Storage | bimodal MPKI | gshare MPKI | TAGE MPKI | bimodal IPC | gshare IPC | TAGE IPC |
|---|---|---|---|---|---|---|
| 4 KB | pending | pending | 8.11 | pending | pending | 1.340 |
| 8 KB | pending | pending | 6.79 | pending | pending | 1.379 |
| 16 KB | pending | pending | 5.87 | pending | pending | 1.410 |
| 32 KB | pending | pending | 5.20 | pending | pending | 1.437 |
| 64 KB | pending | pending | 4.74 | pending | pending | 1.458 |

Per trace:

| Trace | Storage | bimodal | gshare | TAGE |
|---|---|---|---|---|
| perlbench | 4 KB | pending | pending | **5.759** |
| perlbench | 8 KB | pending | pending | **4.993** |
| perlbench | 16 KB | pending | pending | **4.685** |
| perlbench | 32 KB | pending | pending | **4.551** |
| perlbench | 64 KB | pending | pending | **4.473** |
| gcc | 4 KB | pending | pending | **0.188** |
| gcc | 8 KB | pending | pending | **0.164** |
| gcc | 16 KB | pending | pending | **0.158** |
| gcc | 32 KB | pending | pending | **0.156** |
| gcc | 64 KB | pending | pending | **0.155** |
| gobmk | 4 KB | pending | pending | **18.370** |
| gobmk | 8 KB | pending | pending | **15.200** |
| gobmk | 16 KB | pending | pending | **12.780** |
| gobmk | 32 KB | pending | pending | **10.900** |
| gobmk | 64 KB | pending | pending | **9.587** |

TAGE results (E1): ChampSim overall branch MPKI falls from 8.11 at 4 KB to 4.74 at 64 KB on average, and IPC rises from 1.340 to 1.458. Comparisons with bimodal and gshare (relative reduction, storage saved, gap trend, IPC gain) are pending the baseline rerun.

### E2/E3: tables and history lengths (TAGE, MPKI per trace)

| Setting | perlbench | gcc | gobmk | average |
|---|---|---|---|---|
| tables = 1 | 8.786 | 0.456 | 19.39 | 9.54 |
| tables = 2 | 5.497 | 0.199 | 17.42 | 7.71 |
| tables = 3 | 4.841 | 0.167 | 14.59 | 6.53 |
| tables = 4 | 4.685 | 0.158 | 12.78 | 5.87 |
| tables = 6 | 4.783 | 0.162 | 12.91 | 5.95 |
| longest = 20 | 5.886 | 0.233 | 12.63 | 6.25 |
| longest = 60 | 5.025 | 0.167 | 11.91 | 5.70 |
| longest = 130 | 4.685 | 0.158 | 12.78 | 5.87 |
| longest = 300 | 4.702 | 0.158 | 13.82 | 6.23 |
| longest = 600 | 4.809 | 0.166 | 14.78 | 6.58 |
| shortest = 2 | 4.729 | 0.179 | 13.51 | 6.14 |
| shortest = 5 | 4.685 | 0.158 | 12.78 | 5.87 |
| shortest = 10 | 4.713 | 0.159 | 12.52 | 5.80 |
| shortest = 20 | 4.897 | 0.166 | 14.50 | 6.52 |

At equal storage (16 KB) MPKI is lower with more tables on all three traces (1, 2 and 4 tables: average 9.54, 7.71 and 5.87; 19% fewer mispredictions from 1 to 2 tables and 24% from 2 to 4). The 1-table predictor has only a 5-branch history, so that first step mixes table count with history reach. The 3- and 6-table runs use 12.5 KB, so they are not equal-storage comparisons: 6 tables (12.5 KB, average 5.95) did not improve on 4 tables (16 KB, 5.87), and we cannot say whether more than 4 tables help at equal storage. Average IPC rose from 1.297 with 1 table to 1.350 with 2 and 1.410 with 4 (3 tables: 1.386; 6 tables: 1.407), following the MPKI trend.

For history lengths (Fig. 2b, 2c) the default 5 to 130 is the best or within 1% of the best on perlbench and gcc, while gobmk does best with a longest length of 60 and a shortest length of 10. A longest length of 600 and a shortest length of 20 are worse than the default on all three traces. Relative to the default, a longest length of 20 changes MPKI by +26% on perlbench, +48% on gcc and -1% on gobmk. The best settings improve the average by only 1 to 3% over the default. Average IPC varied by only 2.4% across longest lengths (1.385 at 600, 1.418 at 60) and 1.8% across shortest lengths (1.388 at 20, 1.413 at 10), much less than MPKI (16% and 12%).
<!-- RESULTS:END -->

## 5. Checks done
- With default settings the runtime-configurable TAGE gives results identical to the original version: all 24 TAGE rows
  (8 variants x 3 traces, experiment E0) match `original_version/results_p15.csv`. The 6 bimodal/gshare rows of E0 were made
  with the earlier conditional-only baselines and are not used in any claim.
- The storage counter in the code reports 73,728 bits (9 KB) for the default configuration, matching the hand estimate.
- The same TAGE configuration (4 tables, 5/15/44/130, 16 KB) gives the same MPKI in E1, E2 and E3.

## 6. Limitations
- Three SPEC CPU2006 integer traces, 20M measured instructions each, one run per setting: differences of a few percent should not be ranked.
- bimodal and gshare are our own size-adjustable versions: they train like TAGE and ChampSim's built-ins but hash the index differently, so their numbers differ from the built-in ones in `original_version/`.
- Storage excludes history registers. Power-of-two sizing leaves the 3- and 6-table runs of E2 at 12.5 KB of the 16 KB.
- No experiments were run on tag width or the update policy; zero-tag initialization is unmeasured.
- IPC depends on the mispredict penalty (15 here; `original_version/` also has runs with 1).

## 7. Credits
The first version (predictor, 8-variant experiments, plots) is in `original_version/`. The current version adds runtime-configurable
parameters, equal-storage baselines and the experiments in section 4.
