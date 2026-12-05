# Draws the three figures (storage budget, number of tables, history lengths) from results/results.csv
import pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
d = pd.read_csv('results/results.csv', keep_default_na=False)
METRIC = 'ChampSim overall branch MPKI'
d['trace'] = d.trace.str.split('-').str[0].str.replace(r'^\d+\.', '', regex=True)
TR = [t for t in ['perlbench', 'bzip2', 'gcc', 'gobmk', 'astar'] if t in set(d.trace)]; NT = len(TR); d = d[d.trace.isin(TR)]; COL = {'bimodal': 'tab:gray', 'gshare': 'tab:blue', 'tage': 'tab:red'}
LAB = {'bimodal': 'bimodal', 'gshare': 'gshare', 'tage': 'TAGE (4 tables)'}

# Fig 1: storage budget, MPKI (top) and IPC (bottom) per trace
e1 = d[d.exp == 'E1']
fig, ax = plt.subplots(2, NT, figsize=(3.6 * NT, 6), squeeze=False)
for j, tr in enumerate(TR):
    for p in ['bimodal', 'gshare', 'tage']:
        g = e1[(e1.trace == tr) & (e1.predictor == p)].sort_values('budget_kb')
        ax[0, j].plot(g.budget_kb, g.mpki, 'o-', color=COL[p], label=LAB[p]); ax[1, j].plot(g.budget_kb, g.ipc, 'o-', color=COL[p])
    ax[0, j].set_title(tr); ax[0, j].set_ylabel(METRIC + ' (lower = better)' if j == 0 else ''); ax[1, j].set_ylabel('IPC (higher = better)' if j == 0 else '')
    for i in (0, 1): ax[i, j].set_xscale('log', base=2); ax[i, j].set_xticks([4, 8, 16, 32, 64]); ax[i, j].set_xticklabels([4, 8, 16, 32, 64]); ax[i, j].grid(alpha=.3)
    ax[1, j].set_xlabel('Predictor storage (KB)')
ax[0, 0].legend(fontsize=8); fig.suptitle('Fig 1: bimodal vs gshare vs TAGE at equal storage'); plt.tight_layout(); plt.savefig('results/figures/fig1_storage.png', dpi=160); plt.close()

# Fig 2: number of tagged tables (16 KB total)
e2 = d[d.exp == 'E2']; e2 = e2.assign(nt=e2.label.str.replace('nt=', '').astype(int))
fig, ax = plt.subplots(1, NT, figsize=(3.6 * NT, 3.4), squeeze=False); ax = ax[0]
for j, tr in enumerate(TR):
    g = e2[e2.trace == tr].sort_values('nt'); ax[j].plot(g.nt, g.mpki, 'o-', color='tab:red')
    ax[j].set_title(tr); ax[j].set_xlabel('Number of tagged tables'); ax[j].set_ylabel(METRIC if j == 0 else ''); ax[j].grid(alpha=.3)
fig.suptitle('Fig 2: number of tagged tables (TAGE; 16 KB, 3 and 6 tables use 12.5 KB)'); plt.tight_layout(); plt.savefig('results/figures/fig2_tables.png', dpi=160); plt.close()

# Fig 3: history lengths
mx = d[d.exp == 'E3a_maxh']; mx = mx.assign(v=mx.label.str.replace('maxh=', '').astype(int))
mn = d[d.exp == 'E3b_minh']; mn = mn.assign(v=mn.label.str.replace('minh=', '').astype(int))
base = e2[e2.nt == 4].assign(v=5)   # default shortest length 5 = same run as maxh=130
mn = pd.concat([mn, base[mn.columns]])
fig, ax = plt.subplots(2, NT, figsize=(3.6 * NT, 6), squeeze=False)
for j, tr in enumerate(TR):
    g = mx[mx.trace == tr].sort_values('v'); ax[0, j].plot(g.v, g.mpki, 'o-', color='tab:red'); ax[0, j].set_xscale('log'); ax[0, j].set_xlabel('Longest history length')
    h = mn[mn.trace == tr].sort_values('v'); ax[1, j].plot(h.v, h.mpki, 'o-', color='tab:green'); ax[1, j].set_xscale('log'); ax[1, j].set_xlabel('Shortest history length')
    ax[0, j].set_title(tr)
    for i in (0, 1): ax[i, j].set_ylabel(METRIC if j == 0 else ''); ax[i, j].grid(alpha=.3)
fig.suptitle('Fig 3: history lengths (4 tables, 16 KB; defaults 5 and 130)'); plt.tight_layout(); plt.savefig('results/figures/fig3_history.png', dpi=160); plt.close()

# Fig 4: tag width (table sizes fixed)
e4 = d[d.exp == 'E4_tag']; e4 = e4.assign(v=e4.label.str.replace('tag=', '').astype(int))
fig, ax = plt.subplots(1, NT, figsize=(3.6 * NT, 3.4), squeeze=False); ax = ax[0]
for j, tr in enumerate(TR):
    g = e4[e4.trace == tr].sort_values('v'); ax[j].plot(g.v, g.mpki, 'o-', color='tab:purple'); ax[j].set_title(tr); ax[j].set_xlabel('Tag width (bits)'); ax[j].set_ylabel(METRIC if j == 0 else ''); ax[j].grid(alpha=.3)
fig.suptitle('Fig 4: partial-tag width (4 tables, fixed entries; default 9 bits)'); plt.tight_layout(); plt.savefig('results/figures/fig4_tags.png', dpi=160); plt.close()

# Fig 5: policy ablations, MPKI relative to the default policy on the same trace
e5 = d[d.exp == 'E5_policy']; labs = ['default', 'use_alt_on_na', 'no_useful_counters', 'no_aging']
fig, ax = plt.subplots(1, NT, figsize=(3.6 * NT, 3.4), squeeze=False); ax = ax[0]
for j, tr in enumerate(TR):
    g = e5[e5.trace == tr].set_index('label').loc[labs]; ref = g.loc['default', 'mpki']
    ax[j].bar(range(4), (g.mpki / ref - 1) * 100, color=['gray', 'tab:green', 'tab:red', 'tab:orange']); ax[j].set_xticks(range(4)); ax[j].set_xticklabels(['default', '+USE_ALT\n_ON_NA', 'no useful\ncounters', 'no aging'], fontsize=8)
    ax[j].set_title(tr); ax[j].set_ylabel('MPKI change vs default (%)' if j == 0 else ''); ax[j].grid(alpha=.3, axis='y')
fig.suptitle('Fig 5: allocation / update policy ablations (4 tables, 16 KB; negative = better)'); plt.tight_layout(); plt.savefig('results/figures/fig5_policy.png', dpi=160); plt.close()

# Fig 6: extra mispredictions -> lost IPC (every TAGE run, relative to default TAGE 16 KB on the same trace)
t = d[(d.predictor == 'tage')]; ref = t[(t.exp == 'E1') & (t.budget_kb == 16)].set_index('trace')
fig, ax = plt.subplots(figsize=(5.5, 4))
for tr, c in zip(TR, plt.cm.tab10.colors):
    g = t[t.trace == tr]; ax.scatter(g.mpki - ref.loc[tr, 'mpki'], (g.ipc / ref.loc[tr, 'ipc'] - 1) * 100, s=18, color=c, label=tr)
ax.axhline(0, color='k', lw=.5); ax.axvline(0, color='k', lw=.5); ax.set_xlabel('extra MPKI vs default TAGE'); ax.set_ylabel('IPC change (%)'); ax.legend(); ax.grid(alpha=.3)
ax.set_title('Fig 6: from MPKI to IPC'); plt.tight_layout(); plt.savefig('results/figures/fig6_mpki_ipc.png', dpi=160); plt.close()
print('ok')
