#!/usr/bin/env python3
"""Replace ONLY the E1 bimodal/gshare rows of results/results.csv with the rerun made after the baselines were
changed to train on every branch. Everything else (E1 TAGE rows, E0, E2, E3) is left exactly as it is.

  python3 run_experiments.py --champsim ~/ChampSim/bin --traces ~/traces --warmup 5000000 --sim 20000000 \\
      --exp E1 --predictors bimodal,gshare --tag all-branch-training --jobs 6 --out results/e1_baselines_rerun.csv
  python3 merge_baseline_rerun.py --new results/e1_baselines_rerun.csv --main results/results.csv

Refuses to merge unless the rerun is the complete 2 predictors x 5 sizes x 3 traces grid (30 rows), each row once,
with the expected warmup/simulation length and the 'all-branch-training' marker. The old rows are archived first.
"""
import argparse, csv, os, shutil, sys
MARK = 'all-branch-training'
TRACES = ['400.perlbench-41B', '403.gcc-16B', '445.gobmk-17B']
SIZES = ['4', '8', '16', '32', '64']
PREDS = ['bimodal', 'gshare']

def read(path):
    with open(path, newline='') as f:
        r = csv.DictReader(f); return r.fieldnames, list(r)
def tname(row): return row['trace'].split('.champsimtrace')[0]
def key(row): return (row['predictor'], row['budget_kb'], tname(row))
def die(msg): sys.exit('MERGE REFUSED: ' + msg)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--new', required=True); ap.add_argument('--main', default='results/results.csv')
    ap.add_argument('--archive', default='results/archive/e1_baselines_conditional_only.csv')
    ap.add_argument('--warmup', default='5000000'); ap.add_argument('--sim', default='20000000')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    nf, new = read(a.new); mf, main_rows = read(a.main)
    if nf != mf: die(f'column mismatch: {nf} vs {mf}')
    # ---- validate the rerun
    want = {(p, s, t) for p in PREDS for s in SIZES for t in TRACES}
    if len(new) != 30: die(f'expected 30 rows, found {len(new)}')
    got = [key(r) for r in new]
    if len(set(got)) != 30: die('duplicate rows in the rerun')
    if set(got) != want: die(f'rerun grid is wrong; missing {sorted(want - set(got))[:5]}, unexpected {sorted(set(got) - want)[:5]}')
    for r in new:
        if r['exp'] != 'E1': die(f"row {key(r)} has exp={r['exp']}")
        if r['warmup'] != a.warmup or r['sim'] != a.sim: die(f"row {key(r)} used warmup/sim {r['warmup']}/{r['sim']}, expected {a.warmup}/{a.sim}")
        if r['tag'] != MARK: die(f"row {key(r)} lacks the '{MARK}' marker (run the rerun with --tag {MARK})")
        try:
            ipc, mpki, ins = float(r['ipc']), float(r['mpki']), int(r['instructions'])
        except ValueError: die(f'non-numeric result in {key(r)}')
        if ipc <= 0 or mpki < 0 or ins < int(a.sim): die(f'implausible result in {key(r)}: ipc={ipc} mpki={mpki} instructions={ins}')
    # ---- locate the rows to replace
    idx = {}
    for i, r in enumerate(main_rows):
        if r['exp'] == 'E1' and r['predictor'] in PREDS:
            if key(r) in idx: die(f'duplicate old row {key(r)}')
            idx[key(r)] = i
    if set(idx) != want: die(f'main CSV does not hold exactly the 30 E1 baseline rows (found {len(idx)})')
    if any(main_rows[i]['tag'] == MARK for i in idx.values()): die('main CSV already contains rerun baseline rows (already merged)')
    newmap = {key(r): r for r in new}
    for k, i in idx.items():
        if newmap[k]['storage_bits'] != main_rows[i]['storage_bits']: die(f'storage differs for {k}: {newmap[k]["storage_bits"]} vs {main_rows[i]["storage_bits"]}')
        if newmap[k]['params'] != main_rows[i]['params']: die(f'parameters differ for {k}')
    # ---- merge
    before = [dict(r) for r in main_rows]
    old_rows = [dict(main_rows[i]) for i in idx.values()]
    out = [dict(r) for r in main_rows]
    for k, i in idx.items(): out[i] = dict(newmap[k])
    for i, (b, o) in enumerate(zip(before, out)):       # everything not replaced must be untouched
        if i not in idx.values() and b != o: die('internal error: a non-baseline row changed')
    assert len(out) == len(before)
    print('old -> new, average over the 3 traces (ChampSim overall branch MPKI / IPC):')
    for p in PREDS:
        for s in SIZES:
            ks = [k for k in idx if k[0] == p and k[1] == s]
            om = sum(float(main_rows[idx[k]]['mpki']) for k in ks) / 3; nm = sum(float(newmap[k]['mpki']) for k in ks) / 3
            oi = sum(float(main_rows[idx[k]]['ipc']) for k in ks) / 3; ni = sum(float(newmap[k]['ipc']) for k in ks) / 3
            print(f'  {p:8s} {s:>2s} KB   MPKI {om:7.3f} -> {nm:7.3f}   IPC {oi:.3f} -> {ni:.3f}')
    if a.dry_run: print('dry run: nothing written'); return
    if os.path.exists(a.archive): die(f'archive {a.archive} already exists; refusing to overwrite')
    os.makedirs(os.path.dirname(a.archive) or '.', exist_ok=True)
    with open(a.archive, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=mf); w.writeheader(); w.writerows(old_rows)
    tmp = a.main + '.tmp'
    with open(tmp, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=mf); w.writeheader(); w.writerows(out)
    os.replace(tmp, a.main)
    print(f'merged: replaced 30 E1 baseline rows in {a.main}; {len(out)-30} other rows untouched; old rows archived in {a.archive}')

if __name__ == '__main__': main()
