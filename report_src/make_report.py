#!/usr/bin/env python3
"""Derive every number and claim used in the report and the README results block from results/results.csv.

  python3 report_src/make_report.py            (run from the repo root)

Writes report_src/claims.json (read by build_report.js), report_src/fig1.png and fig2.png, and rewrites the block
between <!-- RESULTS:BEGIN --> and <!-- RESULTS:END --> in README.md.
Mode 'final'   : the 30 E1 bimodal/gshare rows carry the 'all-branch-training' marker (rerun after the baselines were
                 changed to train on every branch), so every comparison with the baselines is computed from them.
Mode 'pending' : they do not, so every baseline number and baseline comparison is replaced by an explicit 'pending'.
"""
import json, os, re, sys
import pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import NullLocator

MARK = 'all-branch-training'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(ROOT, 'results', 'results.csv'); OUT = os.path.dirname(os.path.abspath(__file__))
METRIC = 'ChampSim overall branch MPKI'
TR = ['perlbench', 'gcc', 'gobmk']; KB = [4, 8, 16, 32, 64]
d = pd.read_csv(CSV, keep_default_na=False)
d['trace'] = d.trace.str.split('-').str[0].str.replace(r'^\d+\.', '', regex=True)
for c in ('mpki', 'ipc', 'storage_bits'): d[c] = pd.to_numeric(d[c])
d['budget_kb'] = pd.to_numeric(d.budget_kb)

e1 = d[d.exp == 'E1']; base = e1[e1.predictor.isin(['bimodal', 'gshare'])]
FINAL = len(base) == 30 and (base.tag == MARK).all()
if not FINAL and (base.tag == MARK).any(): sys.exit('E1 baseline rows are partly merged: refusing to build')
MODE = 'final' if FINAL else 'pending'
def m(exp, pred, tr, kb=None, label=None, col='mpki'):
    q = d[(d.exp == exp) & (d.predictor == pred) & (d.trace == tr)]
    if kb is not None: q = q[q.budget_kb == kb]
    if label is not None: q = q[q.label == label]
    assert len(q) == 1, (exp, pred, tr, kb, label, len(q)); return float(q[col].iloc[0])
def avg(f): return sum(f(t) for t in TR) / len(TR)
def num(x): return f'{x:.3f}' if x < 1 else f'{x:.2f}'
def join(items):
    return items[0] if len(items) == 1 else ', '.join(items[:-1]) + ' and ' + items[-1]

C = {'mode': MODE, 'metric': METRIC}

# ------------------------------------------------------------------ E1
tm = {t: {k: m('E1', 'tage', t, k) for k in KB} for t in TR}; ti = {t: {k: m('E1', 'tage', t, k, col='ipc') for k in KB} for t in TR}
rows = []
for k in KB:
    r = [f'{k} KB']
    if FINAL:
        bm = avg(lambda t: m('E1', 'bimodal', t, k)); gm = avg(lambda t: m('E1', 'gshare', t, k))
        bi = avg(lambda t: m('E1', 'bimodal', t, k, col='ipc')); gi = avg(lambda t: m('E1', 'gshare', t, k, col='ipc'))
        r += [f'{bm:.2f}', f'{gm:.2f}', f'{avg(lambda t: tm[t][k]):.2f}', f'{bi:.3f}', f'{gi:.3f}', f'{avg(lambda t: ti[t][k]):.3f}']
    else:
        r += ['pending', 'pending', f'{avg(lambda t: tm[t][k]):.2f}', 'pending', 'pending', f'{avg(lambda t: ti[t][k]):.3f}']
    rows.append(r)
C['e1_rows'] = rows
if FINAL:
    gm = {t: {k: m('E1', 'gshare', t, k) for k in KB} for t in TR}; bm_ = {t: {k: m('E1', 'bimodal', t, k) for k in KB} for t in TR}
    gi_ = {t: {k: m('E1', 'gshare', t, k, col='ipc') for k in KB} for t in TR}; bi_ = {t: {k: m('E1', 'bimodal', t, k, col='ipc') for k in KB} for t in TR}
    pts = [(t, k) for t in TR for k in KB]
    best_m = [(t, k) for t, k in pts if tm[t][k] < min(gm[t][k], bm_[t][k])]; best_i = [(t, k) for t, k in pts if ti[t][k] > max(gi_[t][k], bi_[t][k])]
    if len(best_m) == 15 and len(best_i) == 15:
        C['e1_lead'] = f'TAGE has the lowest {METRIC} and the highest IPC at every size on every trace (Table 1, Fig. 1; averages over the three traces).'
    else:
        miss = [f'{t} {k} KB' for t, k in pts if (t, k) not in best_m]; missi = [f'{t} {k} KB' for t, k in pts if (t, k) not in best_i]
        C['e1_lead'] = (f'TAGE has the lowest {METRIC} in {len(best_m)} of 15 trace/size cases (exceptions: {", ".join(miss) or "none"}) and the highest IPC in '
                        f'{len(best_i)} of 15 (exceptions: {", ".join(missi) or "none"}) (Table 1, Fig. 1; averages over the three traces).')
    red = {t: [100 * (1 - tm[t][k] / gm[t][k]) for k in KB] for t in TR}
    def rng(v):
        lo, hi = min(v), max(v)
        if lo >= 0: return f'{lo:.0f} to {hi:.0f}% fewer' if round(lo) != round(hi) else f'{lo:.0f}% fewer'
        if hi <= 0: return f'{-hi:.0f} to {-lo:.0f}% more'
        return f'between {-lo:.0f}% more and {hi:.0f}% fewer'
    s = f'TAGE has {rng(red["perlbench"])} mispredictions than gshare on perlbench, {rng(red["gcc"])} on gcc and {rng(red["gobmk"])} on gobmk. '
    need = {}
    for t in TR:
        ok = [k for k in KB if tm[t][k] <= gm[t][64]]; need[t] = ok[0] if ok else None
    groups = {}
    for t in TR: groups.setdefault(need[t], []).append(t)
    parts = []
    for i, (sz, ts) in enumerate(sorted(groups.items(), key=lambda x: (x[0] is None, x[0] or 0))):
        if sz is None: parts.append(f'on {join(ts)} TAGE does not reach gshare at 64 KB within 64 KB')
        else:
            det = join([f'{t} ({num(tm[t][sz])} against {num(gm[t][64])} MPKI)' for t in ts])
            parts.append((f'at {sz} KB it beats gshare at 64 KB on ' + det) if i == 0 else f'on {det} {sz} KB is enough')
    s += 'It also reaches a given accuracy with less storage: ' + ', and '.join(parts) + '. '
    tr_ = {t: red[t][-1] - red[t][0] for t in TR}
    grow = [t for t in TR if tr_[t] > 5]; shrink = [t for t in TR if tr_[t] < -5]; flat = [t for t in TR if t not in grow + shrink]
    seg = []
    if grow: seg.append(f'grows with size on {join(grow)}')
    if flat: seg.append(f'is roughly constant on {join(flat)}')
    if shrink: seg.append(f'shrinks on {join(shrink)}')
    s += f'The gap to gshare {join(seg)} (gap = percent fewer mispredictions at 4 KB against 64 KB). '
    bch = 100 * (1 - avg(lambda t: bm_[t][64]) / avg(lambda t: bm_[t][4]))
    s += ('Bimodal barely improves with size because it has no history. ' if abs(bch) < 3 else f'Bimodal improves by {bch:.0f}% from 4 to 64 KB but stays far behind because it has no history. ')
    gall = [m('E1', p, 'gcc', k, col='mpki') for p in ('bimodal', 'gshare', 'tage') for k in KB]; gip = [m('E1', p, 'gcc', k, col='ipc') for p in ('bimodal', 'gshare', 'tage') for k in KB]
    if (max(gip) - min(gip)) / min(gip) < 0.05: s += f'gcc is easy for every predictor (at most {max(gall):.2f} MPKI), so its IPC hardly moves ({min(gip):.2f} to {max(gip):.2f}); '
    else: s += f'gcc has at most {max(gall):.2f} MPKI for every predictor and its IPC ranges from {min(gip):.2f} to {max(gip):.2f}; '
    gain = {t: ti[t][64] / gi_[t][64] - 1 for t in TR}; top = max(TR, key=lambda t: gain[t])
    s += f'{top} shows the largest IPC gain, {ti[top][64]:.3f} for TAGE at 64 KB against {gi_[top][64]:.3f} for gshare and {bi_[top][64]:.3f} for bimodal.'
    C['e1_detail'] = s
    ratio = {t: (64 // need[t]) if need[t] else None for t in TR}; gr = {}
    for t in TR: gr.setdefault(ratio[t], []).append(t)
    rp = [f'about {r} times less storage on {join(ts)}' if r else f'no storage saving on {join(ts)}' for r, ts in sorted(gr.items(), key=lambda x: -(x[0] or 0))]
    allw = len(best_m) == 15 and len(best_i) == 15
    C['conc1'] = (f'At equal storage, our simplified TAGE gave a lower {METRIC} and a higher IPC than bimodal and gshare on all three traces and at every size from 4 to 64 KB, ' if allw
                  else f'At equal storage, our simplified TAGE had the lowest {METRIC} in {len(best_m)} of 15 trace/size cases and the highest IPC in {len(best_i)} of 15, ') + \
                 f'and it matched or beat gshare\'s 64 KB accuracy with {join(rp)}.'
    C['baseline_note'] = ''
else:
    note = 'PENDING: bimodal and gshare were changed to train on every branch (like TAGE); their 30 E1 runs must be repeated (see README) before any comparison with them can be reported.'
    C['e1_lead'] = f'{note} Table 1 therefore shows only TAGE (Table 1, Fig. 1; averages over the three traces).'
    C['e1_detail'] = (f'TAGE results (E1): {METRIC} falls from {avg(lambda t: tm[t][4]):.2f} at 4 KB to {avg(lambda t: tm[t][64]):.2f} at 64 KB on average, and IPC rises from '
                      f'{avg(lambda t: ti[t][4]):.3f} to {avg(lambda t: ti[t][64]):.3f}. Comparisons with bimodal and gshare (relative reduction, storage saved, gap trend, IPC gain) are pending the baseline rerun.')
    C['conc1'] = 'The comparison of TAGE with bimodal and gshare at equal storage is pending the rerun of the 30 baseline runs (the baselines now train on every branch, like TAGE).'
    C['baseline_note'] = note

# ------------------------------------------------------------------ E2 / E3 (TAGE only; unaffected by the baseline change)
order = [('E2', f'nt={n}') for n in [1, 2, 3, 4, 6]] + [('E3a_maxh', f'maxh={v}') for v in [20, 60, 130, 300, 600]] + [('E3b_minh', f'minh={v}') for v in [2, 5, 10, 20]]
def tv(exp, label, t, col='mpki'):
    if exp == 'E3b_minh' and label == 'minh=5': exp, label = 'E2', 'nt=4'
    if exp == 'E3a_maxh' and label == 'maxh=130': exp, label = 'E2', 'nt=4'
    return m(exp, 'tage', t, label=label, col=col)
fm = {'perlbench': '{:.3f}', 'gcc': '{:.3f}', 'gobmk': '{:.2f}', 'avg': '{:.2f}'}
C['t2'] = {k: [fm[k].format(avg(lambda t: tv(e, l, t)) if k == 'avg' else tv(e, l, k)) for e, l in order] for k in fm}
def ma(exp, label): return avg(lambda t: tv(exp, label, t))
def ia(exp, label): return avg(lambda t: tv(exp, label, t, 'ipc'))
bits = {n: float(d[(d.exp == 'E2') & (d.label == f'nt={n}')].storage_bits.iloc[0]) / 8 / 1024 for n in [1, 2, 3, 4, 6]}
full = bits[4]; eq = [n for n in [1, 2, 3, 4, 6] if abs(bits[n] - full) < 1e-9]; uneq = [n for n in [3, 6] if n not in eq]
assert eq == [1, 2, 4] and uneq == [3, 6], (eq, uneq, bits)
mono = all(tv('E2', 'nt=1', t) > tv('E2', 'nt=2', t) > tv('E2', 'nt=4', t) for t in TR)
C['kb_full'] = f'{full:.0f}'; C['kb_uneq'] = f'{bits[3]:.1f}'; assert abs(bits[3] - bits[6]) < 1e-9
s = (f'At equal storage ({full:.0f} KB) MPKI is lower with more tables on {"all three traces" if mono else "some traces only"} (1, 2 and 4 tables: average {ma("E2","nt=1"):.2f}, {ma("E2","nt=2"):.2f} and {ma("E2","nt=4"):.2f}; '
     f'{100*(1-ma("E2","nt=2")/ma("E2","nt=1")):.0f}% fewer mispredictions from 1 to 2 tables and {100*(1-ma("E2","nt=4")/ma("E2","nt=2")):.0f}% from 2 to 4). The 1-table predictor has only a 5-branch history, so that first step mixes table count with history reach. '
     f'The 3- and 6-table runs use {bits[3]:.1f} KB, so they are not equal-storage comparisons: 6 tables ({bits[6]:.1f} KB, average {ma("E2","nt=6"):.2f}) did not improve on 4 tables ({full:.0f} KB, {ma("E2","nt=4"):.2f}), and we cannot say whether more than 4 tables help at equal storage. '
     f'Average IPC rose from {ia("E2","nt=1"):.3f} with 1 table to {ia("E2","nt=2"):.3f} with 2 and {ia("E2","nt=4"):.3f} with 4 (3 tables: {ia("E2","nt=3"):.3f}; 6 tables: {ia("E2","nt=6"):.3f}), following the MPKI trend.')
C['p_e2'] = s
mx = [20, 60, 130, 300, 600]; mn = [2, 5, 10, 20]
def best(exp, vals, key, t): return min(vals, key=lambda v: tv(exp, f'{key}={v}', t))
near = [t for t in TR if tv('E2', 'nt=4', t) <= 1.01 * min(tv('E3a_maxh', f'maxh={v}', t) for v in mx) and tv('E2', 'nt=4', t) <= 1.01 * min(tv('E3b_minh', f'minh={v}', t) for v in mn)]
oth = [t for t in TR if t not in near]
s = f'For history lengths (Fig. 2b, 2c) the default 5 to 130 is the best or within 1% of the best on {join(near)}'
if oth: s += ', while ' + join([f'{t} does best with a longest length of {best("E3a_maxh", mx, "maxh", t)} and a shortest length of {best("E3b_minh", mn, "minh", t)}' for t in oth])
s += '. '
w = [t for t in TR if tv('E3a_maxh', 'maxh=600', t) > tv('E2', 'nt=4', t) and tv('E3b_minh', 'minh=20', t) > tv('E2', 'nt=4', t)]
s += ('A longest length of 600 and a shortest length of 20 are worse than the default on all three traces. ' if len(w) == 3 else f'A longest length of 600 and a shortest length of 20 are both worse than the default on {join(w)}. ')
ch = {t: 100 * (tv('E3a_maxh', 'maxh=20', t) / tv('E2', 'nt=4', t) - 1) for t in TR}
s += 'Relative to the default, a longest length of 20 changes MPKI by ' + join([f'{ch[t]:+.0f}% on {t}' for t in TR]) + '. '
pb = [100 * (1 - min(ma('E3a_maxh', f'maxh={v}') for v in mx) / ma('E2', 'nt=4')), 100 * (1 - min(ma('E3b_minh', f'minh={v}') for v in mn) / ma('E2', 'nt=4'))]
s += f'The best settings improve the average by only {min(pb):.0f} to {max(pb):.0f}% over the default. '
ipx = {v: ia('E3a_maxh', f'maxh={v}') for v in mx}; ipn = {v: ia('E3b_minh', f'minh={v}') for v in mn}
rx = 100 * (max(ipx.values()) / min(ipx.values()) - 1); rn = 100 * (max(ipn.values()) / min(ipn.values()) - 1)
mrx = 100 * (max(ma('E3a_maxh', f'maxh={v}') for v in mx) / min(ma('E3a_maxh', f'maxh={v}') for v in mx) - 1); mrn = 100 * (max(ma('E3b_minh', f'minh={v}') for v in mn) / min(ma('E3b_minh', f'minh={v}') for v in mn) - 1)
bx = max(ipx, key=ipx.get); bn = max(ipn, key=ipn.get); lx = min(ipx, key=ipx.get); ln = min(ipn, key=ipn.get)
s += (f'Average IPC varied by only {rx:.1f}% across longest lengths ({ipx[lx]:.3f} at {lx}, {ipx[bx]:.3f} at {bx}) and {rn:.1f}% across shortest lengths ({ipn[ln]:.3f} at {ln}, {ipn[bn]:.3f} at {bn}), '
      f'much less than MPKI ({mrx:.0f}% and {mrn:.0f}%).')
C['p_e3'] = s
C['conc2'] = (f'Adding tagged tables lowered MPKI at equal storage on all three traces (1, 2 and 4 tables at {full:.0f} KB); the 6-table run ({bits[6]:.1f} KB) did not improve on 4 tables ({full:.0f} KB), and since their storage differs it does not show whether more tables help at equal storage. '
              'The default geometric series 5 to 130 was a robust choice, but the best lengths depend on the program (gobmk preferred shorter ones).')
C['cap_t2'] = f'Table 2. {METRIC} per trace (16 KB; default is 4 tables, lengths 5 to 130). Runs with 3 and 6 tables use {bits[3]:.1f} KB; the others use {full:.0f} KB.'

# ------------------------------------------------------------------ figures
plt.rcParams.update({'font.size': 8, 'axes.titlesize': 9})
COL = {'bimodal': 'tab:gray', 'gshare': 'tab:blue', 'tage': 'tab:red'}
fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.4))
for j, t in enumerate(TR):
    for p, lab in ([('bimodal', 'bimodal'), ('gshare', 'gshare'), ('tage', 'TAGE (4 tables)')] if FINAL else [('tage', 'TAGE (4 tables)')]):
        g = e1[(e1.trace == t) & (e1.predictor == p)].sort_values('budget_kb'); ax[j].plot(g.budget_kb, g.mpki, 'o-', ms=3, color=COL[p], label=lab)
    ax[j].set_title(t); ax[j].set_xscale('log', base=2); ax[j].set_xticks(KB); ax[j].set_xticklabels(KB); ax[j].xaxis.set_minor_locator(NullLocator()); ax[j].set_xlabel('Storage (KB)'); ax[j].grid(alpha=.3)
    if not FINAL: ax[j].text(0.5, 0.92, 'bimodal, gshare: rerun pending', transform=ax[j].transAxes, ha='center', va='top', fontsize=7, color='firebrick')
ax[0].set_ylabel(METRIC)
h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, loc='upper center', ncol=3, fontsize=7.5, frameon=False, bbox_to_anchor=(0.5, 1.0))
plt.tight_layout(rect=(0, 0, 1, 0.92)); plt.savefig(os.path.join(OUT, 'fig1.png'), dpi=200); plt.close()
fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.4)); CC = {'perlbench': 'tab:green', 'gcc': 'tab:orange', 'gobmk': 'tab:purple'}
panels = [('E2', [f'nt={n}' for n in [1, 2, 3, 4, 6]], [1, 2, 3, 4, 6], 'Number of tagged tables', '(a)', False),
          ('E3a_maxh', [f'maxh={v}' for v in mx], mx, 'Longest history length', '(b)', True), ('E3b_minh', [f'minh={v}' for v in mn], mn, 'Shortest history length', '(c)', True)]
for k, (exp, labels, xs, xl, tag, logx) in enumerate(panels):
    for t in TR: ax[k].plot(xs, [tv(exp, l, t) / tv('E2', 'nt=4', t) for l in labels], 'o-', ms=3, color=CC[t], label=t)
    ax[k].axhline(1, color='k', lw=.6, ls=':'); ax[k].set_xlabel(xl); ax[k].set_title(tag); ax[k].grid(alpha=.3)
    if logx: ax[k].set_xscale('log')
    ax[k].set_xticks(xs); ax[k].set_xticklabels(xs); ax[k].xaxis.set_minor_locator(NullLocator())
    if k == 0:   # hollow markers = the two runs that use less storage (12.5 KB instead of 16 KB)
        for t in TR:
            for n in (3, 6): ax[k].plot([n], [tv('E2', f'nt={n}', t) / tv('E2', 'nt=4', t)], 'o', ms=4, mfc='white', color=CC[t], zorder=5)
ax[0].set_ylabel('Overall branch MPKI\nrelative to default (1.0)'); ax[0].legend(fontsize=7, frameon=False); plt.tight_layout(); plt.savefig(os.path.join(OUT, 'fig2.png'), dpi=200); plt.close()
json.dump(C, open(os.path.join(OUT, 'claims.json'), 'w'), indent=1)

# ------------------------------------------------------------------ README results block
def md(header, body): return '| ' + ' | '.join(header) + ' |\n|' + '---|' * len(header) + '\n' + '\n'.join('| ' + ' | '.join(r) + ' |' for r in body) + '\n'
blk = f'Setup: 5M warmup + 20M measured instructions per run, mispredict penalty 15 cycles, each setting run once. Metric: **{METRIC}** (mispredictions of all branch types per 1000 instructions, as printed by ChampSim). Storage counts only the predictor tables (counters, tags, `u`).\n\n'
if not FINAL: blk += f'> **{C["baseline_note"]}**\n\n'
blk += '### E1: equal storage (average over the three traces)\n\n' + md(['Storage', 'bimodal MPKI', 'gshare MPKI', 'TAGE MPKI', 'bimodal IPC', 'gshare IPC', 'TAGE IPC'], rows) + '\n'
pt = []
for t in TR:
    for k in KB:
        pt.append([t, f'{k} KB'] + ([f'{m("E1","bimodal",t,k):.3f}', f'{m("E1","gshare",t,k):.3f}'] if FINAL else ['pending', 'pending']) + [f'**{tm[t][k]:.3f}**'])
blk += 'Per trace:\n\n' + md(['Trace', 'Storage', 'bimodal', 'gshare', 'TAGE'], pt) + '\n' + C['e1_detail'] + '\n\n'
blk += '### E2/E3: tables and history lengths (TAGE, MPKI per trace)\n\n' + md(['Setting'] + TR + ['average'], [[lab] + [C['t2'][t][i] for t in TR + ['avg']] for i, lab in enumerate(['tables = 1', 'tables = 2', 'tables = 3', 'tables = 4', 'tables = 6', 'longest = 20', 'longest = 60', 'longest = 130', 'longest = 300', 'longest = 600', 'shortest = 2', 'shortest = 5', 'shortest = 10', 'shortest = 20'])]) + '\n'
blk += C['p_e2'] + '\n\n' + C['p_e3'] + '\n'
rp = os.path.join(ROOT, 'README.md'); rd = open(rp).read()
if '<!-- RESULTS:BEGIN -->' in rd:
    rd = re.sub(r'<!-- RESULTS:BEGIN -->.*<!-- RESULTS:END -->', lambda _: '<!-- RESULTS:BEGIN -->\n' + blk + '<!-- RESULTS:END -->', rd, flags=re.S); open(rp, 'w').write(rd)
print('mode:', MODE, '| claims.json, fig1.png, fig2.png written; README results block', 'updated' if '<!-- RESULTS:BEGIN -->' in rd else 'NOT updated (markers missing)')
