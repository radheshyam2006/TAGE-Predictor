"""Data figures for the dense deck (generic over however many traces results.csv has). Run: python diagrams3.py"""
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from diagrams import *
    import diagrams2
from stats import *

PURPLE = "#7B5EA7"
TC = {"perlbench": ORANGE, "bzip2": GOLD, "gcc": GREEN, "gobmk": NAVY, "sjeng": RED, "astar": TEAL, "xalancbmk": PURPLE}
PC = {"bimodal": GRAY, "gshare": GOLD, "tage": TEAL}
PN = {"bimodal": "bimodal", "gshare": "gshare", "tage": "TAGE"}


def style(a, title=None):
    a.spines[["top", "right"]].set_visible(False); a.grid(alpha=0.25, axis="y")
    if title: a.set_title(title, fontsize=12.5, color=NAVY, fontweight="bold")


def f_e1_traces():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5.6), gridspec_kw={"width_ratios": [1.55, 1]})
    fig.subplots_adjust(0.07, 0.16, 0.98, 0.9, wspace=0.25)
    w = 0.27; x = range(N)
    for j, p in enumerate(("bimodal", "gshare", "tage")):
        a1.bar([i + (j - 1) * w for i in x], [E1(p, 16, t) for t in TRACES], w, color=PC[p], label=PN[p])
    a1.set_yscale("log"); a1.set_xticks(list(x)); a1.set_xticklabels(TRACES, rotation=20); a1.set_ylabel("MPKI (log scale, lower = better)")
    a1.legend(frameon=False, ncol=3, loc="upper left"); style(a1, "MPKI per trace at 16 KB")
    o = sorted(TRACES, key=lambda t: red_vs_gs[t])
    a2.barh(o, [red_vs_gs[t] for t in o], color=[TC[t] for t in o])
    for i, t in enumerate(o): a2.text(red_vs_gs[t] + 1, i, f"{red_vs_gs[t]:.0f}%", va="center", fontsize=10.5, fontweight="bold")
    a2.set_xlabel("% fewer mispredictions than gshare"); a2.set_xlim(0, max(red_vs_gs.values()) * 1.25); style(a2, "TAGE vs gshare (16 KB)"); a2.grid(alpha=0.25, axis="x")
    save(fig, "x_e1_traces")


def f_e1_scaling():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5.6))
    fig.subplots_adjust(0.07, 0.14, 0.98, 0.9, wspace=0.22)
    for p in ("bimodal", "gshare", "tage"):
        a1.plot(KBS, [sum(E1(p, k, t) for t in TRACES) / N for k in KBS], "o-", color=PC[p], lw=3, ms=8, label=PN[p])
        a2.plot(KBS, [gmean([E1(p, k, t, "ipc") for t in TRACES]) for k in KBS], "o-", color=PC[p], lw=3, ms=8, label=PN[p])
    for a, yl, ttl in [(a1, "average MPKI (lower = better)", "Mispredictions vs storage"), (a2, "geomean IPC (higher = better)", "Performance vs storage (penalty 15)")]:
        a.set_xscale("log", base=2); a.set_xticks(KBS); a.set_xticklabels([str(k) for k in KBS]); a.set_xlabel("predictor storage (KB)"); a.set_ylabel(yl); style(a, ttl); a.grid(alpha=0.25)
    a1.legend(frameon=False, fontsize=11)
    t4 = sum(E1("tage", 4, t) for t in TRACES) / N
    a1.annotate("TAGE at 4 KB", (4, t4), (5.5, t4 + 1.6), arrowprops=dict(arrowstyle="->", color=TEAL), color=TEAL, fontsize=10.5, fontweight="bold")
    save(fig, "x_e1_scaling")


def f_ipc():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5.6), gridspec_kw={"width_ratios": [1.4, 1]})
    fig.subplots_adjust(0.07, 0.16, 0.98, 0.9, wspace=0.25)
    w = 0.27
    for j, p in enumerate(("bimodal", "gshare", "tage")):
        a1.bar([i + (j - 1) * w for i in range(N)], [E1(p, 16, t, "ipc") for t in TRACES], w, color=PC[p], label=PN[p])
    a1.set_xticks(range(N)); a1.set_xticklabels(TRACES, rotation=20); a1.set_ylabel("IPC (higher = better)"); a1.legend(frameon=False, ncol=3, loc="upper left"); style(a1, "IPC per trace at 16 KB")
    a1.set_ylim(0, max(E1(p, 16, t, "ipc") for p in PC for t in TRACES) * 1.18)
    for t in TRACES:
        ref = [r for r in rows if r["exp"] == "E1" and r["label"] == "tage_nt4" and r["budget_kb"] == 16 and r["tr"] == t][0]
        pts = [(r["mpki"] - ref["mpki"], 100 * (r["ipc"] / ref["ipc"] - 1)) for r in rows if r["tr"] == t]
        a2.scatter([p[0] for p in pts], [p[1] for p in pts], s=14, color=TC[t], label=t, alpha=0.8)
    a2.axhline(0, color="k", lw=0.6); a2.axvline(0, color="k", lw=0.6)
    a2.set_xlabel("extra MPKI vs default TAGE (same trace)"); a2.set_ylabel("IPC change (%)"); style(a2, "Every run: MPKI → IPC"); a2.legend(frameon=False, fontsize=8, ncol=2)
    save(fig, "x_ipc")


def f_e2():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5.6), gridspec_kw={"width_ratios": [1, 1.25]})
    fig.subplots_adjust(0.07, 0.14, 0.98, 0.88, wspace=0.22)
    nts = [1, 2, 3, 4, 6, 8]; m = [e2[n] for n in nts]
    bars = a1.bar([str(n) for n in nts], m, color=[TEAL if n in (1, 2, 4, 8) else "white" for n in nts], edgecolor=TEAL, lw=2.5)
    for b, y in zip(bars, m): a1.text(b.get_x() + b.get_width() / 2, y + 0.1, f"{y:.2f}", ha="center", fontsize=10.5, fontweight="bold")
    a1.set_xlabel("tagged tables"); a1.set_ylabel("average MPKI"); style(a1, f"Average of {XN} traces (16 KB)")
    a1.text(0.97, 0.97, "hollow: 3 and 6 tables use 12.5 KB", transform=a1.transAxes, fontsize=9, color="#555", ha="right", va="top")
    for t in XT:
        a2.plot([str(n) for n in nts], [v("E2", f"nt={n}", t) / v("E2", "nt=4", t) for n in nts], "o-", color=TC[t], lw=2.2, ms=6, label=t)
    a2.axhline(1, color="k", lw=0.6, ls="--"); a2.set_xlabel("tagged tables"); a2.set_ylabel("MPKI relative to 4 tables"); a2.legend(frameon=False, fontsize=8.5, ncol=2)
    style(a2, "Per trace, relative to the 4-table default")
    save(fig, "x_e2")


def f_e3():
    fig, ax = plt.subplots(1, 3, figsize=(12, 5.6), gridspec_kw={"width_ratios": [1.2, 1, 0.8]})
    fig.subplots_adjust(0.06, 0.16, 0.98, 0.88, wspace=0.3)
    for a, d, dflt, xl, ttl in [(ax[0], e3max, 130, "longest history", "Longest length (shortest = 5)"), (ax[1], e3min, 5, "shortest history", "Shortest length (longest = 130)")]:
        xs = list(d); ys = [d[k] for k in xs]
        a.plot(range(len(xs)), ys, "o-", color=TEAL, lw=3, ms=8); a.set_xticks(range(len(xs))); a.set_xticklabels(xs); a.set_xlabel(xl); a.set_ylabel("average MPKI")
        i = xs.index(dflt); a.plot([i], [ys[i]], "o", ms=14, mfc="none", mec=ORANGE, mew=2.5); style(a, ttl); a.grid(alpha=0.25)
    b = ax[2].bar(["geometric\n5·15·44·130", "linear\n5·47·88·130"], [geo, lin], color=[TEAL, GRAY], width=0.6)
    for bb, y in zip(b, [geo, lin]): ax[2].text(bb.get_x() + bb.get_width() / 2, y + 0.08, f"{y:.2f}", ha="center", fontweight="bold")
    ax[2].set_ylabel("average MPKI"); style(ax[2], f"Spacing: linear +{(lin / geo - 1) * 100:.0f}%")
    save(fig, "x_e3")


def f_e45():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5.6), gridspec_kw={"width_ratios": [1, 1.2]})
    fig.subplots_adjust(0.07, 0.22, 0.98, 0.9, wspace=0.25)
    tg = list(e4); a1.plot(range(len(tg)), [e4[b] for b in tg], "o-", color=TEAL, lw=3, ms=8)
    a1.set_xticks(range(len(tg))); a1.set_xticklabels(tg); a1.set_xlabel("tag width (bits), table sizes fixed"); a1.set_ylabel("average MPKI")
    i = tg.index(9); a1.plot([i], [e4[9]], "o", ms=14, mfc="none", mec=ORANGE, mew=2.5); style(a1, "E4: tag width"); a1.grid(alpha=0.25)
    labs = ["use_alt_on_na", "no_useful_counters", "no_aging"]; names = ["+ USE_ALT_ON_NA", "no useful\ncounters", "no aging"]
    a2.bar(range(3), [e5mean[l] for l in labs], color=[GREEN, RED, ORANGE], width=0.55, alpha=0.85, label=f"mean of {XN} traces")
    for k, l in enumerate(labs):
        for t in XT: a2.scatter(k + 0.33, e5[l][t], s=22, color=TC[t])
    a2.axhline(0, color="k", lw=0.8); a2.set_xticks(range(3)); a2.set_xticklabels(names); a2.set_ylabel("MPKI change vs default (%)")
    style(a2, "E5: switch off one mechanism (up = worse)")
    from matplotlib.lines import Line2D
    a2.legend([Line2D([], [], marker="o", ls="", color=TC[t]) for t in XT], XT, frameon=False, fontsize=8.5, ncol=min(XN, 7), loc="upper center", bbox_to_anchor=(0.5, -0.12))
    save(fig, "x_e45")


def f_setup():
    fig, ax = canvas()
    B(ax, 2, 27, 20, 16, f"{N} SPEC CPU2006 traces\n" + "\n".join(" · ".join(TRACES[i:i + 2]) for i in range(0, N, 2)), fc=NAVY, fs=9.5, bold=True)
    A(ax, 22, 35, 26, 35)
    B(ax, 26, 24, 36, 22, "", fc=LIGHT, ec=NAVY, lw=2); T(ax, 44, 43, "ChampSim", fs=13, bold=True, c=NAVY)
    B(ax, 29, 32, 30, 6, "out-of-order core, redirect penalty 15 cycles", fc="white", tc=NAVY, ec=GRAY, fs=9.5)
    B(ax, 29, 25.5, 30, 5.5, "plug-in: bimodal | gshare | TAGE", fc=TEAL, fs=9.5, bold=True)
    A(ax, 62, 35, 69, 35)
    B(ax, 69, 30, 28, 10, "MPKI (misses / 1000 instr)\nIPC (instr / cycle)", fc=ORANGE, fs=10.5, bold=True)
    T(ax, 50, 21, f"5 M warm-up + 20 M measured instructions per run · {nruns} runs · one binary, parameters via env variables", fs=10, c="#444")
    ex = [("E1", "Equal storage", "3 predictors\n4 – 64 KB"), ("E2", "Tables", "1, 2, 3, 4, 6, 8\nat 16 KB"), ("E3", "History lengths", "longest 20–600\nshortest 2–20, linear"),
          ("E4", "Tag width", "4 – 13 bits"), ("E5", "Policy", "USE_ALT_ON_NA,\nno u, no aging")]
    for i, (n, t, d) in enumerate(ex):
        x = 2 + i * 19.5
        B(ax, x, 3, 18, 15, "", fc="white", ec=TEAL, lw=2); B(ax, x, 13, 18, 5, f"{n}  {t}", fc=TEAL, fs=10, bold=True); T(ax, x + 9, 7.8, d, fs=9.5)
    save(fig, "x_setup")


def f_conclusion():
    fig, ax = canvas()
    lo, hi = min(red_vs_gs_all), max(red_vs_gs_all)
    nb = sum(1 for t in TRACES if beat64[t] == 4)
    cards = [(f"{lo:.0f}–{hi:.0f} %", f"fewer mispredictions than gshare\nat equal storage ({N} traces, 4–64 KB)", TEAL),
             (f"+{(ipc16['tage'] / ipc16['gshare'] - 1) * 100:.1f} %", f"geomean IPC vs gshare at 16 KB\n(+{(ipc16['tage'] / ipc16['bimodal'] - 1) * 100:.1f} % vs bimodal)", NAVY),
             (f"{nb} of {N}", "traces where a 4 KB TAGE beats\na 64 KB gshare (16× less storage)", ORANGE)]
    for i, (big, small, col) in enumerate(cards):
        x = 3 + i * 32.5
        B(ax, x, 15, 30, 28, "", fc="white", ec=col, lw=3); T(ax, x + 15, 34, big, fs=30, bold=True, c=col); T(ax, x + 15, 22, small, fs=11.5, c="#333")
    best_nt = min(e2, key=e2.get)
    B(ax, 3, 3, 94, 8.5, f"Several geometric lengths (5 → 130) beat one length or linear spacing · 8–9-bit tags are enough ·\nuseful counters are the key policy piece (+{e5mean['no_useful_counters']:.0f} % MPKI without them) · best table count here: {best_nt}", fc=NAVY, fs=11, bold=True)
    save(fig, "x_conclusion")


for f in [f_e1_traces, f_e1_scaling, f_ipc, f_e2, f_e3, f_e45, f_setup, f_conclusion]: f()
print("ok")
