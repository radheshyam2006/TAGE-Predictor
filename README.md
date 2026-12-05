# Simplified TAGE branch predictor in ChampSim

Implementation of a simplified **TAGE** predictor (base predictor + 4 tagged tables) in ChampSim's branch-predictor
interface, compared with **bimodal** and **gshare** on five SPEC CPU2006 traces. We measure how the number of tables,
the history lengths and the total storage affect the **ChampSim overall branch MPKI** (mispredictions of all branch
types per 1000 instructions, the figure ChampSim prints on its "Branch Prediction Accuracy" line; lower is better) and
**IPC** (instructions per cycle; higher is better).

References: Seznec & Michaud, *A case for (partially) tagged geometric history length branch prediction*, JILP 2006
(primary); Seznec, *A new case for the TAGE branch predictor*, MICRO 2011 (supplementary).
The report is `TAGE_report.docx` / `TAGE_report.pdf` (3 pages; written for the first three traces and not regenerated since).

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
and the storage accounting. Its effect on MPKI has not been measured.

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
run_experiments.py               runs experiments E1-E5 and writes a CSV (resumable)
make_figures.py                  draws results/figures/*.png from results/results.csv
report_src/                      make_report.py (every number, claim and figure of the report and of the results
                                 section below, computed from the CSV) and build_report.js (builds TAGE_report.docx)
results/results.csv              all results: 200 runs (40 configurations x 5 traces), plus 19 E1 rows for sjeng and
                                 xalancbmk that are not used; results/figures/ holds the plots
TAGE_report.docx, .pdf           the 3-page report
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
Traces (put them in `~/traces`): 400.perlbench-41B, 401.bzip2-38B, 403.gcc-16B, 445.gobmk-17B, 473.astar-153B from
`https://dpc3.compas.cs.stonybrook.edu/champsim-traces/speccpu/`.
```bash
# E1 (bimodal, gshare, TAGE at 4-64 KB), E2 (tables), E3 (history lengths), E4 (tag width), E5 (policy): 40 runs per trace
python3 run_experiments.py --champsim ~/ChampSim/bin --traces ~/traces --warmup 5000000 --sim 20000000 \
        --exp E1,E2,E3,E4,E5 --jobs 6 --out results/my_results.csv
# regenerate figures, the results section below and the report from results/results.csv
python3 make_figures.py && python3 report_src/make_report.py && (cd report_src && npm install docx && node build_report.js)
```
The runner skips rows already present in its output file, so use a new `--out` file to repeat runs.
Export the PDF of the report from Word or LibreOffice.

## 4. Results
<!-- RESULTS:BEGIN -->
Setup: 5M warmup + 20M measured instructions per run, mispredict penalty 15 cycles, each setting run once. Metric: **ChampSim overall branch MPKI** (mispredictions of all branch types per 1000 instructions, as printed by ChampSim). Storage counts only the predictor tables (counters, tags, `u`).

### E1: equal storage (average over the five traces)

| Storage | bimodal MPKI | gshare MPKI | TAGE MPKI | bimodal IPC | gshare IPC | TAGE IPC |
|---|---|---|---|---|---|---|
| 4 KB | 16.21 | 10.63 | 7.78 | 1.083 | 1.237 | 1.325 |
| 8 KB | 16.07 | 9.44 | 6.91 | 1.086 | 1.266 | 1.352 |
| 16 KB | 16.06 | 8.67 | 6.32 | 1.085 | 1.286 | 1.373 |
| 32 KB | 16.00 | 8.05 | 5.91 | 1.087 | 1.303 | 1.392 |
| 64 KB | 16.00 | 7.58 | 5.61 | 1.087 | 1.318 | 1.407 |

Per trace:

| Trace | Storage | bimodal | gshare | TAGE |
|---|---|---|---|---|
| perlbench | 4 KB | 10.620 | 9.874 | **5.759** |
| perlbench | 8 KB | 10.620 | 8.634 | **4.993** |
| perlbench | 16 KB | 10.500 | 7.775 | **4.685** |
| perlbench | 32 KB | 10.310 | 7.234 | **4.551** |
| perlbench | 64 KB | 10.300 | 6.812 | **4.473** |
| bzip2 | 4 KB | 15.930 | 12.120 | **11.480** |
| bzip2 | 8 KB | 15.930 | 11.910 | **11.360** |
| bzip2 | 16 KB | 15.930 | 11.780 | **11.340** |
| bzip2 | 32 KB | 15.930 | 11.800 | **11.390** |
| bzip2 | 64 KB | 15.930 | 11.780 | **11.430** |
| gcc | 4 KB | 0.654 | 0.415 | **0.188** |
| gcc | 8 KB | 0.652 | 0.355 | **0.164** |
| gcc | 16 KB | 0.692 | 0.303 | **0.158** |
| gcc | 32 KB | 0.651 | 0.279 | **0.156** |
| gcc | 64 KB | 0.650 | 0.264 | **0.155** |
| gobmk | 4 KB | 25.330 | 24.930 | **18.370** |
| gobmk | 8 KB | 24.610 | 20.900 | **15.200** |
| gobmk | 16 KB | 24.650 | 18.120 | **12.780** |
| gobmk | 32 KB | 24.590 | 15.780 | **10.900** |
| gobmk | 64 KB | 24.600 | 14.150 | **9.587** |
| astar | 4 KB | 28.530 | 5.818 | **3.098** |
| astar | 8 KB | 28.530 | 5.417 | **2.850** |
| astar | 16 KB | 28.530 | 5.353 | **2.661** |
| astar | 32 KB | 28.530 | 5.146 | **2.533** |
| astar | 64 KB | 28.530 | 4.887 | **2.391** |

TAGE has 34 to 42% fewer mispredictions than gshare on perlbench, 3 to 5% fewer on bzip2, 41 to 55% fewer on gcc, 26 to 32% fewer on gobmk and 47 to 51% fewer on astar. It also reaches a given accuracy with less storage: at 4 KB it beats gshare at 64 KB on perlbench (5.76 against 6.81 MPKI), bzip2 (11.48 against 11.78 MPKI), gcc (0.188 against 0.264 MPKI) and astar (3.10 against 4.89 MPKI), and on gobmk (12.78 against 14.15 MPKI) 16 KB is enough. The gap to gshare grows with size on gobmk, is roughly constant on bzip2 and astar and shrinks on perlbench and gcc (gap = percent fewer mispredictions at 4 KB against 64 KB). Bimodal barely improves with size because it has no history. gcc is easy for every predictor (at most 0.69 MPKI), so its IPC hardly moves (2.17 to 2.25); gobmk shows the largest IPC gain, 1.288 for TAGE at 64 KB against 1.102 for gshare and 0.822 for bimodal.

### E2/E3: tables and history lengths (TAGE, MPKI per trace)

| Setting | perlbench | bzip2 | gcc | gobmk | astar | average |
|---|---|---|---|---|---|---|
| tables = 1 | 8.786 | 13.42 | 0.456 | 19.39 | 17.230 | 11.86 |
| tables = 2 | 5.497 | 13.06 | 0.199 | 17.42 | 9.563 | 9.15 |
| tables = 3 | 4.841 | 11.67 | 0.167 | 14.59 | 2.946 | 6.84 |
| tables = 4 | 4.685 | 11.34 | 0.158 | 12.78 | 2.661 | 6.32 |
| tables = 6 | 4.783 | 11.55 | 0.162 | 12.91 | 2.503 | 6.38 |
| longest = 20 | 5.886 | 11.54 | 0.233 | 12.63 | 4.448 | 6.95 |
| longest = 60 | 5.025 | 11.74 | 0.167 | 11.91 | 2.877 | 6.34 |
| longest = 130 | 4.685 | 11.34 | 0.158 | 12.78 | 2.661 | 6.32 |
| longest = 300 | 4.702 | 11.48 | 0.158 | 13.82 | 2.657 | 6.56 |
| longest = 600 | 4.809 | 11.81 | 0.166 | 14.78 | 2.944 | 6.90 |
| shortest = 2 | 4.729 | 11.80 | 0.179 | 13.51 | 2.829 | 6.61 |
| shortest = 5 | 4.685 | 11.34 | 0.158 | 12.78 | 2.661 | 6.32 |
| shortest = 10 | 4.713 | 11.68 | 0.159 | 12.52 | 2.482 | 6.31 |
| shortest = 20 | 4.897 | 11.75 | 0.166 | 14.50 | 2.403 | 6.74 |

At equal storage (16 KB) MPKI is lower with more tables on all five traces (1, 2 and 4 tables: average 11.86, 9.15 and 6.32; 23% fewer mispredictions from 1 to 2 tables and 31% from 2 to 4). The 1-table predictor has only a 5-branch history, so that first step mixes table count with history reach. The 3- and 6-table runs use 12.5 KB, so they are not equal-storage comparisons: 6 tables (12.5 KB, average 6.38) did not improve on 4 tables (16 KB, 6.32), and we cannot say whether more than 4 tables help at equal storage. Average IPC rose from 1.177 with 1 table to 1.261 with 2 and 1.373 with 4 (3 tables: 1.354; 6 tables: 1.374), following the MPKI trend.

For history lengths (Fig. 2b, 2c) the default 5 to 130 is the best or within 1% of the best on perlbench, bzip2 and gcc, while gobmk does best with a longest length of 60 and a shortest length of 10 and astar does best with a longest length of 300 and a shortest length of 20. A longest length of 600 and a shortest length of 20 are both worse than the default on perlbench, bzip2, gcc and gobmk. Relative to the default, a longest length of 20 changes MPKI by +26% on perlbench, +2% on bzip2, +48% on gcc, -1% on gobmk and +67% on astar. The best settings improve the average by only 0.0 to 0.2% over the default. Average IPC varied by only 2.3% across longest lengths (1.342 at 20, 1.373 at 130) and 1.0% across shortest lengths (1.363 at 20, 1.377 at 10), much less than MPKI (10% and 7%).
<!-- RESULTS:END -->

## 5. Checks done
- With default settings the runtime-configurable TAGE gives results identical to the first version of this project (kept in the
  git history): all 24 TAGE runs of that version (8 variants x 3 traces) were reproduced exactly (the `E0_replicate` rows of
  commit `e2b2014`).
- The storage counter in the code reports 73,728 bits (9 KB) for the default configuration, matching the hand estimate.
- The same TAGE configuration (4 tables, 5/15/44/130, 16 KB) gives the same MPKI in E1, E2 and E3.

## 6. Limitations
- Five SPEC CPU2006 integer traces, 20M measured instructions each, one run per setting: differences of a few percent should not be ranked.
- bzip2 behaves differently from the other four: TAGE is only 3-5% better than gshare there (both about 11-12 MPKI at every size), consistent with branches that depend on the input data rather than on branch history.
- bimodal and gshare are our own size-adjustable versions: they train like TAGE and ChampSim's built-ins but hash the index differently, so their numbers differ from the built-in ones.
- Storage excludes history registers. Power-of-two sizing leaves the 3- and 6-table runs of E2 at 12.5 KB of the 16 KB.
- Tag width and the update policy are studied in section 9 (one run each); zero-tag initialization is unmeasured.
- IPC depends on the mispredict penalty (15 here).

## 7. Credits
The first version of the predictor and its first experiments were written by radheshyam2006 (see the git history). The current
version adds runtime-configurable parameters, equal-storage baselines and experiments E1-E3.

## 9. Extension experiments (added after comparing with a teammate's deck)

A second group deck covered studies this repo lacked, so they were added; later bzip2 and astar were added as traces 4 and 5 and every experiment was run on them (same 5M warm-up + 20M simulated, penalty 15):

- `tage.cc` gained two run-time switches, both OFF by default so all earlier results are unchanged: `TAGE_USEALT=1` (USE_ALT_ON_NA: while the provider entry is brand new, use the alternate prediction; 4-bit counter) and `TAGE_NOU=1` (ablation: ignore the useful counters). `TAGE_UPERIOD=0` turns aging off. The default configuration still reproduces the E1 numbers exactly.
- `run_experiments.py --exp E2,E3,E4,E5` now also runs: E2 with 8 tables, E3c linear vs geometric lengths, E4 tag width (4-13 bits), E5 policy ablations. `make_figures.py` draws fig4 (tags), fig5 (policy), fig6 (MPKI vs IPC).
- The bzip2/astar runs were split between the laptop and a 32-core server, using statically linked copies of the same binaries (`ChampSim/bin/*_s`); a test run gave identical cycle counts on both machines.

Average over the 5 traces (MPKI, 4 tables, 16 KB unless noted):

| Study | Result |
|---|---|
| 8 tables (E2) | 6.24 vs 6.32 for 4 tables. Better on gobmk (12.02 vs 12.78) and astar (2.48 vs 2.66), worse on bzip2 (11.78 vs 11.34) and perlbench |
| Linear 5,47,88,130 (E3c) | 7.02 vs 6.32 geometric: 11% worse |
| Tag width (E4) | 4 bits: 8.99; 6: 6.94; 8: 6.40; 9: 6.32; 13: 6.24. 8-9 bits is enough |
| No useful counters (E5) | +7.4% on average: +12.8% gobmk, +7.2% astar, +5.3% perlbench, +3.3% gcc, +2.4% bzip2 |
| No aging (E5) | +2.0% on average: +5.2% gobmk, +1.5% perlbench, within about 1% on the others |
| USE_ALT_ON_NA on (E5) | -2.8% on average: -6.9% bzip2, -1.6% perlbench, -0.9% astar, within +-1% on gcc and gobmk |

Not done: the teammate's deck used eight SPEC CPU2017 traces and a separate fast MPKI driver; we use five SPEC2006 traces. `TAGE_report.docx/pdf` (3 pages) was not regenerated with these extra results.

## 8. Presentation
- `TAGE_slides.pptx` / `TAGE_slides.pdf`: 19 slides for an expert audience. Each slide has a key message, a diagram or chart, a key-points panel and a "why it is done this way" strip; the speaker notes hold a short script. Every number on the slides is computed from `results/results.csv`.
- `TAGE_slides_guide.pdf`: per-slide script, cross-check of the handwritten notes, likely questions with answers, glossary.
- `slides_src/` (needs python-pptx, reportlab, matplotlib, pandas, LibreOffice and pdftoppm): `stats.py` (all numbers), `diagrams.py` / `diagrams4.py` (concept diagrams), `diagrams3.py` (data charts), `content_dense.py` (slide text), `build_dense.py` (builds the deck and the guide). Run `python diagrams.py && python diagrams3.py && python diagrams4.py && python build_dense.py` inside `slides_src/`. `content.py`, `diagrams2.py` and `build_deck.py` are the earlier 35-slide version.
