"""Draws every slide diagram into slides_src/img/*.png (data diagrams read results/results.csv)."""
import csv, os, collections
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, FancyArrowPatch, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "img"); os.makedirs(OUT, exist_ok=True)
NAVY, TEAL, ORANGE, GOLD, GRAY, LIGHT, RED, GREEN = "#1F3A5F", "#2A9D8F", "#E76F51", "#E9C46A", "#8D99AE", "#EEF1F5", "#C8553D", "#3A9D5D"
plt.rcParams["font.family"] = "DejaVu Sans"


def canvas():
    fig, ax = plt.subplots(figsize=(12, 5.6))
    ax.set_xlim(0, 100); ax.set_ylim(0, 46.7); ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    return fig, ax


def B(ax, x, y, w, h, t="", fc=NAVY, tc="white", fs=11, ec=None, bold=False, lw=1.4, ls="-", r=0.8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec or fc, lw=lw, ls=ls))
    if t:
        ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", color=tc, fontsize=fs, fontweight="bold" if bold else "normal", linespacing=1.25)


def T(ax, x, y, t, fs=11, c="#222", ha="center", va="center", bold=False, **k):
    ax.text(x, y, t, ha=ha, va=va, fontsize=fs, color=c, fontweight="bold" if bold else "normal", linespacing=1.3, **k)


def A(ax, x1, y1, x2, y2, c="#333", lw=2, rad=0.0, style="-|>", ls="-"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=16, color=c, lw=lw, connectionstyle=f"arc3,rad={rad}", ls=ls))


def save(fig, name):
    fig.savefig(os.path.join(OUT, name + ".png"), dpi=150, facecolor="white"); plt.close(fig)


# ---------- data ----------
rows = list(csv.DictReader(open(os.path.join(HERE, "..", "results", "results.csv"))))
for r in rows:
    r["ipc"], r["mpki"], r["budget_kb"] = float(r["ipc"]), float(r["mpki"]), float(r["budget_kb"])
    r["tr"] = r["trace"].split(".")[1].split("-")[0]


def avg(sel, key):
    v = [r[key] for r in rows if sel(r)]
    return sum(v) / len(v)


# 02 why predict -----------------------------------------------------------------------------------
def d02():
    fig, ax = canvas()
    stages = ["Fetch", "Decode", "Rename /\nDispatch", "Execute", "Retire"]
    for i, s in enumerate(stages):
        B(ax, 4 + i * 17, 33, 14, 8, s, fc=NAVY if i != 3 else ORANGE, fs=12, bold=True)
        if i < 4: A(ax, 18 + i * 17, 37, 21 + i * 17, 37)
    B(ax, 2, 24.5, 22, 5.5, "if (x > 0)  ← branch enters", fc=LIGHT, tc=NAVY, ec=GRAY, fs=11)
    T(ax, 24, 31.3, "Which instruction comes next?\nThe CPU must fetch it NOW.", fs=11, c=RED, bold=True, ha="left")
    A(ax, 77, 32.5, 77, 29, c=ORANGE)
    T(ax, 77, 27.5, "Direction is only known here\n(many cycles later)", fs=11, c=ORANGE, bold=True)
    ax.plot([0, 100], [21, 21], color=GRAY, lw=1, ls=":")
    B(ax, 3, 3, 44, 15, "", fc="#E7F4EC", ec=GREEN, lw=2)
    T(ax, 25, 15.3, "PREDICT + keep fetching", fs=13, c=GREEN, bold=True)
    for i in range(6): B(ax, 6 + i * 6.3, 5.5, 5.5, 5, "", fc=GREEN)
    T(ax, 25, 13, "", fs=9)
    T(ax, 25, 3.0 + 0.0, "", fs=9)
    T(ax, 25, 8, "", fs=9)
    T(ax, 25, 12.3, "guess right → pipeline stays full", fs=10.5, c=GREEN)
    B(ax, 53, 3, 44, 15, "", fc="#FBEAE6", ec=RED, lw=2)
    T(ax, 75, 15.3, "…but a WRONG guess", fs=13, c=RED, bold=True)
    for i in range(6): B(ax, 56 + i * 6.3, 5.5, 5.5, 5, "✕" if i > 1 else "", fc=RED if i > 1 else GRAY, fs=11, bold=True)
    T(ax, 75, 12.3, "wrong-path work is flushed → ~15 cycles lost", fs=10.5, c=RED)
    save(fig, "d02_why")


# 03 cost -------------------------------------------------------------------------------------------
def d03():
    fig, ax = canvas()
    # left: timeline
    T(ax, 24, 43, "One misprediction (penalty = 15 cycles)", fs=13, bold=True, c=NAVY)
    B(ax, 2, 30, 8, 7, "Branch\nfetched", fc=NAVY, fs=9.5)
    for i in range(4): B(ax, 12 + i * 5, 30, 4.4, 7, "wrong\npath", fc=GRAY, fs=6.5)
    B(ax, 33, 30, 8, 7, "Resolved:\nWRONG", fc=RED, fs=9.5, bold=True)
    A(ax, 37, 29, 37, 23, c=RED)
    B(ax, 5, 14, 36, 8, "Flush + refetch correct path", fc=ORANGE, fs=11, bold=True)
    T(ax, 24, 9, "Cycles lost per instruction ≈ MPKI/1000 × 15", fs=10.5, c=RED, bold=True)
    T(ax, 24, 5, "(e.g. gobmk bimodal: 24.6 × 15 / 1000 ≈ 0.37 cycles/instr)", fs=9.5, c="#444")
    # right: IPC bars at 16 KB
    axb = fig.add_axes([0.56, 0.16, 0.41, 0.66])
    traces = ["perlbench", "gcc", "gobmk"]
    w = 0.26
    for j, (lab, col) in enumerate([("bimodal", GRAY), ("gshare", GOLD), ("tage_nt4", TEAL)]):
        vals = [avg(lambda r, t=t, lab=lab: r["label"] == lab and r["budget_kb"] == 16 and r["exp"] == "E1" and r["tr"] == t, "ipc") for t in traces]
        axb.bar([i + (j - 1) * w for i in range(3)], vals, w, color=col, label={"tage_nt4": "TAGE"}.get(lab, lab))
    axb.set_xticks(range(3)); axb.set_xticklabels(traces); axb.set_ylabel("IPC (higher = better)")
    axb.set_title("Better prediction = higher IPC (16 KB predictors)", fontsize=12, color=NAVY, fontweight="bold")
    axb.legend(frameon=False); axb.spines[["top", "right"]].set_visible(False)
    save(fig, "d03_cost")


# 04 building blocks --------------------------------------------------------------------------------
def d04():
    fig, ax = canvas()
    T(ax, 50, 44, "Block 1: 2-bit saturating counter", fs=14, bold=True, c=NAVY)
    names = [("0", "Strongly\nNot-taken"), ("1", "Weakly\nNot-taken"), ("2", "Weakly\nTaken"), ("3", "Strongly\nTaken")]
    xs = [14, 38, 62, 86]
    for i, (n, s) in enumerate(names):
        ax.add_patch(Circle((xs[i], 32), 5, fc=(ORANGE if i < 2 else TEAL), ec="white", lw=2))
        T(ax, xs[i], 32, n, fs=18, c="white", bold=True)
        T(ax, xs[i], 24.5, s, fs=10)
        T(ax, xs[i], 40, "predict NT" if i < 2 else "predict T", fs=10, c=ORANGE if i < 2 else TEAL, bold=True)
    for i in range(3):
        A(ax, xs[i] + 5.3, 34, xs[i + 1] - 5.3, 34, c=TEAL, rad=-0.35)
        A(ax, xs[i + 1] - 5.3, 30, xs[i] + 5.3, 30, c=ORANGE, rad=-0.35)
    T(ax, 50, 20, "taken → count up   |   not taken → count down   |   flipping needs 2 wrong outcomes in a row (hysteresis)", fs=10.5, c="#444")
    ax.plot([2, 98], [17, 17], color=GRAY, lw=1, ls=":")
    T(ax, 50, 14, "Block 2: Global History Register (GHR) = last n branch outcomes", fs=14, bold=True, c=NAVY)
    bits = ["T", "T", "N", "T"]
    for i, b in enumerate(bits): B(ax, 31 + i * 9, 4.5, 8, 6, b, fc=TEAL if b == "T" else ORANGE, fs=15, bold=True)
    T(ax, 22, 7.5, "oldest", fs=10, c="#444"); T(ax, 75, 7.5, "newest", fs=10, c="#444")
    A(ax, 92, 7.5, 80, 7.5, c=NAVY); T(ax, 91, 11, "new outcome\nshifts in", fs=9.5, c=NAVY)
    A(ax, 31, 3.3, 24, 3.3, c=GRAY, ls="--"); T(ax, 21, 3.0, "drops out", fs=9, c=GRAY)
    save(fig, "d04_blocks")


# 05 bimodal ----------------------------------------------------------------------------------------
def d05():
    fig, ax = canvas()
    B(ax, 3, 28, 16, 8, "PC\n(branch address)", fc=NAVY, fs=11, bold=True)
    B(ax, 28, 28, 18, 8, "low n bits\nindex = PC mod 2ⁿ", fc=GOLD, tc="#222", fs=10.5)
    A(ax, 19, 32, 28, 32); A(ax, 46, 32, 56, 32)
    for i in range(5):
        B(ax, 56, 38 - i * 5.0, 14, 4.4, ["00", "11", "01", "10", "11"][i], fc=LIGHT, tc=NAVY, ec=GRAY, fs=10)
        T(ax, 53.5, 40.2 - i * 5.0, str(i), fs=8.5, c="#555")
    T(ax, 63, 44.3, "table of 2ⁿ counters", fs=10.5, c=NAVY, bold=True)
    A(ax, 70, 32, 80, 32); B(ax, 80, 28, 16, 8, "MSB = 1 → Taken\nMSB = 0 → Not taken", fc=TEAL, fs=10, bold=True)
    B(ax, 3, 5, 44, 15, "", fc="#FBEAE6", ec=RED, lw=2)
    T(ax, 25, 17, "Aliasing", fs=13, c=RED, bold=True)
    T(ax, 25, 10.5, "Branch A (loop, always taken) and branch B\n(rarely taken) share ONE counter → they\nfight and both get mispredicted", fs=10)
    T(ax, 78, 12.5, "Learns each branch's own bias.\nCannot see relationships\nBETWEEN branches.", fs=11.5, c=NAVY, bold=True)
    save(fig, "d05_bimodal")


# 06 gshare -----------------------------------------------------------------------------------------
def d06():
    fig, ax = canvas()
    B(ax, 4, 31, 16, 8, "PC", fc=NAVY, fs=13, bold=True)
    B(ax, 4, 12, 16, 8, "GHR\n(history)", fc=TEAL, fs=12, bold=True)
    ax.add_patch(Circle((40, 25.5), 4.2, fc=GOLD, ec=GOLD)); T(ax, 40, 25.5, "XOR", fs=13, bold=True)
    A(ax, 20, 35, 37, 27.5); A(ax, 20, 16, 37, 23.5)
    A(ax, 44.2, 25.5, 56, 25.5)
    for i in range(6):
        B(ax, 56, 39 - i * 5.2, 14, 4.6, ["01", "10", "11", "00", "10", "01"][i], fc=LIGHT, tc=NAVY, ec=GRAY, fs=10)
    T(ax, 63, 42.5 + 1.5, "one shared counter table", fs=10.5, c=NAVY, bold=True)
    A(ax, 70, 25.5, 80, 25.5); B(ax, 80, 21.5, 16, 8, "Taken /\nNot taken", fc=TEAL, fs=11, bold=True)
    B(ax, 4, 2, 44, 6.5, "✔ sees correlation between branches", fc="#E7F4EC", tc=GREEN, ec=GREEN, fs=11, bold=True)
    B(ax, 52, 2, 44, 6.5, "✘ ONE fixed history length · no tags (aliasing)", fc="#FBEAE6", tc=RED, ec=RED, fs=11, bold=True)
    save(fig, "d06_gshare")


# 07 comparison cards -------------------------------------------------------------------------------
def d07():
    fig, ax = canvas()
    cards = [
        ("Bimodal", GRAY, ["Index: PC", "History: none", "Tags: no"], ["Tiny, fast, simple", "Great for strongly biased branches"], ["Blind to branch correlation", "Aliasing"]),
        ("gshare", GOLD, ["Index: PC ⊕ history", "History: 1 fixed length", "Tags: no"], ["Captures correlation", "Still one table"], ["Same length for every branch", "Aliasing, long history dilutes table"]),
        ("TAGE", TEAL, ["Index: PC ⊕ folded history", "History: several, geometric", "Tags: yes (partial)"], ["Right history length per branch", "Few aliases (tags)", "Best accuracy per bit"], ["More complex (tags, u bits)", "Longer lookup / more hardware"]),
    ]
    for i, (n, col, how, pro, con) in enumerate(cards):
        x = 2 + i * 33
        B(ax, x, 40, 31, 5, n, fc=col, tc="white" if n != "gshare" else "#222", fs=14, bold=True)
        B(ax, x, 29, 31, 10, "", fc=LIGHT, ec=GRAY, lw=1)
        T(ax, x + 1.5, 34, "\n".join(how), fs=10, ha="left", c=NAVY)
        B(ax, x, 15, 31, 13, "", fc="#E7F4EC", ec=GREEN, lw=1)
        T(ax, x + 1.5, 26.3, "PROS", fs=10, ha="left", c=GREEN, bold=True)
        T(ax, x + 1.5, 20.2, "\n".join("+ " + p for p in pro), fs=9.5, ha="left")
        B(ax, x, 1, 31, 13, "", fc="#FBEAE6", ec=RED, lw=1)
        T(ax, x + 1.5, 12.3, "CONS", fs=10, ha="left", c=RED, bold=True)
        T(ax, x + 1.5, 6.6, "\n".join("− " + c for c in con), fs=9.5, ha="left")
    A(ax, 33, 42.5, 35, 42.5, c="#555", lw=1.5); A(ax, 66, 42.5, 68, 42.5, c="#555", lw=1.5)
    save(fig, "d07_compare")


# 08 TAGE architecture ------------------------------------------------------------------------------
def d08():
    fig, ax = canvas()
    B(ax, 1.5, 33, 11, 7, "PC", fc=NAVY, fs=13, bold=True)
    B(ax, 1.5, 9, 11, 7, "GHR", fc=TEAL, fs=13, bold=True)
    rows_ = [("T4", "H = 130", 38), ("T3", "H = 44", 29.5), ("T2", "H = 15", 21), ("T1", "H = 5", 12.5)]
    for name, h, y in rows_:
        B(ax, 20, y - 3, 8, 7, f"{name}\n{h}", fc=NAVY, fs=8.5, bold=True)
        for k, (lab, w, col) in enumerate([("tag", 12, GOLD), ("ctr", 7, TEAL), ("u", 5, ORANGE)]):
            B(ax, 30 + [0, 12, 19][k], y - 3, w, 7, lab, fc=col, tc="#222" if lab == "tag" else "white", fs=9.5)
        ax.add_patch(Circle((57, y + 0.5), 2.2, fc="white", ec=NAVY, lw=1.5)); T(ax, 57, y + 0.5, "=?", fs=9, c=NAVY, bold=True)
        A(ax, 12.5, 36.5, 20, y + 0.5, c="#BBB", lw=1); A(ax, 12.5, 12.5, 20, y + 0.5, c="#BBB", lw=1)
    B(ax, 20, 1.2, 8, 6.5, "T0", fc=GRAY, fs=11, bold=True); B(ax, 30, 1.2, 24, 6.5, "base bimodal (no tag)", fc=LIGHT, tc=NAVY, ec=GRAY, fs=9.5)
    T(ax, 24, 0.0, "", fs=8)
    for y, hit in [(38, False), (29.5, True), (21, True), (12.5, False)]:
        T(ax, 63, y + 0.5, "HIT" if hit else "miss", fs=9.5, c=GREEN if hit else GRAY, bold=True)
        A(ax, 59.4, y + 0.5, 72, 22 if y > 20 else 20, c=GREEN if hit else "#CCC", lw=2 if hit else 1)
    A(ax, 54, 4.5, 72, 17, c="#CCC", lw=1)
    B(ax, 72, 11, 12, 20, "Longest\nmatching\ntable wins", fc=NAVY, fs=10.5, bold=True)
    A(ax, 84, 21, 90, 21); B(ax, 90, 16.5, 9, 9, "Pred.", fc=TEAL, fs=11, bold=True)
    T(ax, 77, 8.5, "example: T3 = provider\nT2 = alternate", fs=9.5, c=GREEN, bold=True)
    T(ax, 50, 44.5, "All tables are looked up in parallel; each is indexed with a different history length", fs=11, c=NAVY, bold=True)
    save(fig, "d08_tage_arch")


# 09 geometric lengths ------------------------------------------------------------------------------
def d09():
    fig, ax = canvas()
    T(ax, 50, 44, "Global history: newest ← → oldest", fs=12, c=NAVY, bold=True)
    B(ax, 6, 34, 88, 5, "", fc=LIGHT, ec=GRAY)
    for i in range(0, 88, 2): ax.plot([6 + i, 6 + i], [34, 39], color="#D0D6DE", lw=0.6)
    for L, y, col in [(5, 28, GOLD), (15, 22, TEAL), (44, 16, NAVY), (130, 10, ORANGE)]:
        w = 88 * (L / 130) ** 0.5  # sqrt scale so short ones stay visible
        B(ax, 6, y, w, 4.2, f"last {L} branches", fc=col, tc="#222" if col == GOLD else "white", fs=10.5, bold=True)
        T(ax, 6 + w + 3, y + 2.1, f"T{[5,15,44,130].index(L)+1}", fs=11, c=col, bold=True, ha="left")
    T(ax, 50, 4.3, "5 → 15 → 44 → 130   (each ≈ 3× the previous: geometric)", fs=12.5, c=NAVY, bold=True)
    T(ax, 50, 1, "(bar lengths drawn on a square-root scale so the short ones stay visible)", fs=8.5, c="#666")
    B(ax, 70, 26, 28, 6.5, "Short: learns fast,\nlocal patterns", fc="#FFF4D6", tc="#222", fs=10)
    B(ax, 70, 17.2, 28, 6.5, "Long: rare, distant\ncorrelation", fc="#FBEAE6", tc=RED, fs=10)
    save(fig, "d09_geometric")


# 10 folding ----------------------------------------------------------------------------------------
def d10():
    fig, ax = canvas()
    T(ax, 50, 44, "A long history must fit a short index → XOR-fold it", fs=13.5, bold=True, c=NAVY)
    bits = "10111011"
    T(ax, 4, 36, "T3 history\n(8 bits)", fs=10, ha="left", c=NAVY)
    for i, b in enumerate(bits): B(ax, 20 + i * 5.2, 33.5, 4.6, 5.5, b, fc=NAVY if (i // 2) % 2 == 0 else TEAL, fs=13, bold=True)
    for k in range(4):
        x = 20 + k * 10.4
        T(ax, x + 4.7, 30.5, ["10", "11", "10", "11"][k], fs=12.5, c=NAVY if k % 2 == 0 else TEAL, bold=True)
        A(ax, x + 4.7, 29, 38 + 0.0 * k, 22.5 - 0.0, c="#AAA", lw=1)
    ax.add_patch(Circle((40, 20.5), 3.5, fc=GOLD, ec=GOLD)); T(ax, 40, 20.5, "XOR", fs=11, bold=True)
    A(ax, 43.5, 20.5, 55, 20.5); B(ax, 55, 17.5, 10, 6, "10", fc=ORANGE, fs=15, bold=True); T(ax, 60, 14.3, "folded history", fs=10, c=ORANGE, bold=True)
    T(ax, 4, 20.5, "split into\n2-bit chunks", fs=10, ha="left", c="#444")
    ax.plot([2, 98], [11.5, 11.5], color=GRAY, lw=1, ls=":")
    B(ax, 4, 2, 44, 8, "Index = PC bits  ⊕  folded history", fc=NAVY, fs=12, bold=True)
    B(ax, 52, 2, 44, 8, "Tag = PC ⊕ fold(H) ⊕ (fold'(H) << 1)", fc=TEAL, fs=12, bold=True)
    T(ax, 26, 12.7, "WHERE to look", fs=10, c=NAVY, bold=True); T(ax, 74, 12.7, "WHO this entry belongs to", fs=10, c=TEAL, bold=True)
    T(ax, 82, 24, "130 history bits → 10-bit index\nkept up to date incrementally\n(no re-folding every branch)", fs=10, c="#333")
    save(fig, "d10_folding")


# 11 why xor ----------------------------------------------------------------------------------------
def d11():
    fig, ax = canvas()
    T(ax, 50, 44, "Why XOR to combine PC and history?", fs=14, bold=True, c=NAVY)
    ops = [("AND", [0, 0, 0, 1], "25 % ones", RED), ("OR", [0, 1, 1, 1], "75 % ones", RED), ("XOR", [0, 1, 1, 0], "50 % ones", GREEN)]
    for i, (n, out, lab, col) in enumerate(ops):
        x = 6 + i * 32
        T(ax, x + 11, 38, n, fs=16, bold=True, c=col)
        T(ax, x + 3, 33, "a", fs=11, bold=True); T(ax, x + 11, 33, "b", fs=11, bold=True); T(ax, x + 19, 33, "out", fs=11, bold=True)
        for j, (a, b) in enumerate([(0, 0), (0, 1), (1, 0), (1, 1)]):
            y = 28.5 - j * 4.6
            T(ax, x + 3, y, str(a), fs=12); T(ax, x + 11, y, str(b), fs=12)
            B(ax, x + 16.5, y - 1.8, 5, 3.6, str(out[j]), fc=col if out[j] else LIGHT, tc="white" if out[j] else "#333", fs=11, bold=True, r=0.5)
        T(ax, x + 11, 8.7, lab, fs=11.5, c=col, bold=True)
    B(ax, 4, 1, 92, 5, "XOR output is 0/1 equally often → table entries are used evenly, and every output bit depends on BOTH PC and history", fc=NAVY, fs=10.5, bold=True)
    save(fig, "d11_xor")


# 12 entry & tag match ------------------------------------------------------------------------------
def d12():
    fig, ax = canvas()
    T(ax, 25, 44, "One tagged entry = 14 bits", fs=13, bold=True, c=NAVY)
    B(ax, 4, 34, 22, 6, "tag  (9 bits)", fc=GOLD, tc="#222", fs=11, bold=True)
    B(ax, 27, 34, 13, 6, "ctr (3)", fc=TEAL, fs=11, bold=True); B(ax, 41, 34, 8, 6, "u (2)", fc=ORANGE, fs=11, bold=True)
    T(ax, 15, 31, "who owns this entry", fs=9, c="#444"); T(ax, 33.5, 31, "T / N strength", fs=9, c="#444"); T(ax, 45, 28.5, "useful?", fs=9, c="#444")
    T(ax, 75, 44, "Tag compare", fs=13, bold=True, c=NAVY)
    B(ax, 55, 34, 18, 6, "stored tag\n101101001", fc=LIGHT, tc=NAVY, ec=GRAY, fs=9.5)
    B(ax, 77, 34, 20, 6, "computed tag\n(PC ⊕ history)", fc=LIGHT, tc=NAVY, ec=GRAY, fs=9.5)
    T(ax, 75, 31.5, "equal → HIT (use it)    different → MISS (ignore)", fs=10, c=NAVY, bold=True)
    ax.plot([2, 98], [26, 26], color=GRAY, lw=1, ls=":")
    T(ax, 25, 23, "Without tags (gshare)", fs=12, bold=True, c=RED)
    B(ax, 4, 11, 20, 5.5, "branch X", fc=NAVY, fs=10); B(ax, 4, 4, 20, 5.5, "branch Y", fc=NAVY, fs=10)
    B(ax, 34, 7, 14, 6.5, "ONE\ncounter", fc=RED, fs=10, bold=True)
    A(ax, 24, 13.5, 34, 11.5, c=RED); A(ax, 24, 6.8, 34, 9, c=RED)
    T(ax, 75, 23, "With partial tags (TAGE)", fs=12, bold=True, c=GREEN)
    B(ax, 54, 11, 16, 5.5, "branch X", fc=NAVY, fs=10); B(ax, 54, 4, 16, 5.5, "branch Y", fc=NAVY, fs=10)
    B(ax, 80, 11, 17, 5.5, "same slot, tag ≠ → X hit", fc="#E7F4EC", tc=GREEN, ec=GREEN, fs=8.5); B(ax, 80, 4, 17, 5.5, "tag mismatch → Y ignored", fc="#FBEAE6", tc=RED, ec=RED, fs=8.5)
    A(ax, 70, 13.7, 80, 13.7, c=GREEN); A(ax, 70, 6.8, 80, 6.8, c=RED)
    save(fig, "d12_tags")


# 13 prediction flow --------------------------------------------------------------------------------
def d13():
    fig, ax = canvas()
    B(ax, 2, 33, 18, 9, "1. Compute index\n+ tag for every\ntable", fc=NAVY, fs=10.5, bold=True)
    B(ax, 24, 33, 18, 9, "2. Compare tags\n(parallel)", fc=NAVY, fs=10.5, bold=True)
    B(ax, 46, 33, 24, 9, "3. Provider = hit with\nLONGEST history\n   Alternate = next hit / T0", fc=NAVY, fs=10.5, bold=True)
    B(ax, 74, 33, 24, 9, "4. Predict with the\nprovider's counter\n(ctr ≥ 0 → Taken)", fc=TEAL, fs=10.5, bold=True)
    for x in (20, 42, 70): A(ax, x, 37.5, x + 4, 37.5)
    T(ax, 4, 30.2, "Example:", fs=12, bold=True, c=NAVY, ha="left")
    ex = [("T1", "hit", "Taken", GREEN), ("T2", "miss", "—", GRAY), ("T3", "hit", "Not taken", GREEN), ("T4", "miss", "—", GRAY)]
    for i, (t, h, p, c) in enumerate(ex):
        x = 8 + i * 22
        B(ax, x, 14, 19, 10, "", fc=LIGHT, ec=c, lw=2.5 if h == "hit" else 1)
        T(ax, x + 9.5, 21.2, t, fs=13, bold=True, c=NAVY); T(ax, x + 9.5, 17.5, f"{h}: {p}" if h == "hit" else "miss", fs=10.5, c=c, bold=True)
    B(ax, 8 + 44, 24.7, 19, 3, "PROVIDER (longest hit)", fc=TEAL, fs=8, bold=True, r=0.5)
    B(ax, 8, 24.7, 19, 3, "ALTERNATE", fc=GOLD, tc="#222", fs=8, bold=True, r=0.5)
    B(ax, 22, 3, 56, 7, "Final prediction = Not taken   (T0 answers only if no tag matches)", fc=ORANGE, fs=12, bold=True)
    save(fig, "d13_prediction")


# 14 update -----------------------------------------------------------------------------------------
def d14():
    fig, ax = canvas()
    T(ax, 50, 44, "Update when the real outcome arrives", fs=14, bold=True, c=NAVY)
    heads = ["Situation", "Provider", "Alternate", "Actual", "Provider's u"]
    xs = [3, 27, 45, 63, 78]; ws = [22, 16, 16, 13, 19]
    for h, x, w in zip(heads, xs, ws): B(ax, x, 36, w, 5, h, fc=NAVY, fs=10.5, bold=True)
    data = [("1  provider right, alt wrong", "Taken", "Not taken", "Taken", "u ↑  (earned its place)", GREEN),
            ("2  both agree", "Taken", "Taken", "Taken", "u unchanged (no new info)", GRAY),
            ("3  provider wrong, alt right", "Taken", "Not taken", "Not taken", "u ↓  (hurt us)", RED)]
    for i, row in enumerate(data):
        y = 29 - i * 7
        for j, (x, w) in enumerate(zip(xs, ws)):
            B(ax, x, y, w, 5.5, row[j], fc=LIGHT if j < 4 else "white", tc=NAVY if j < 4 else row[5], ec=row[5] if j == 4 else GRAY, fs=9.5, bold=(j == 4), lw=2 if j == 4 else 1)
    ax.plot([2, 98], [11.5, 11.5], color=GRAY, lw=1, ls=":")
    T(ax, 50, 8.5, "Prediction counter ALWAYS moves toward the real outcome:", fs=11.5, bold=True, c=NAVY)
    for i, (t, c) in enumerate([("−4", ORANGE), ("−3", ORANGE), ("−2", ORANGE), ("−1", ORANGE), ("0", TEAL), ("1", TEAL), ("2", TEAL), ("3", TEAL)]):
        B(ax, 24 + i * 6.5, 1.5, 5.8, 4.5, t, fc=c, fs=10, bold=True)
    T(ax, 17, 3.7, "Not taken ◀", fs=9, c=ORANGE, bold=True); T(ax, 85, 3.7, "▶ Taken", fs=9, c=TEAL, bold=True)
    save(fig, "d14_update")


# 15 allocation -------------------------------------------------------------------------------------
def d15():
    fig, ax = canvas()
    T(ax, 50, 45.5, "On a MISPREDICTION: try to learn it with a longer history", fs=13.5, bold=True, c=NAVY)
    for i, (t, st, col) in enumerate([("T1", "", GRAY), ("T2", "PROVIDER\nmispredicted ✕", RED), ("T3", "u = 1 → busy,\nskip", GOLD), ("T4", "u = 0 → FREE\nallocate here", TEAL)]):
        x = 4 + i * 24
        B(ax, x, 22, 20, 14, "", fc=LIGHT, ec=col, lw=3)
        T(ax, x + 10, 33, t, fs=15, bold=True, c=NAVY)
        T(ax, x + 10, 26.5, st, fs=10, c=col if col != GOLD else "#8A6D00", bold=True)
        T(ax, x + 10, 19.5, f"H = {[5, 15, 44, 130][i]}", fs=9.5, c="#444")
    A(ax, 38, 37.2, 62, 37.2, c=RED, rad=-0.25); A(ax, 38, 37.2, 86, 37.2, c=RED, rad=-0.18)
    T(ax, 62, 41.7, "look at LONGER tables only", fs=10, c=RED, bold=True)
    B(ax, 4, 3, 44, 12, "", fc="#E7F4EC", ec=GREEN, lw=2)
    T(ax, 26, 12.3, "Free slot found (u = 0)", fs=11.5, c=GREEN, bold=True)
    T(ax, 26, 7, "new entry: tag = computed tag,\ncounter = weak, toward actual outcome,  u = 0", fs=9.5)
    B(ax, 52, 3, 44, 12, "", fc="#FBEAE6", ec=RED, lw=2)
    T(ax, 74, 12.3, "No free slot (all u > 0)", fs=11.5, c=RED, bold=True)
    T(ax, 74, 7, "don't allocate; decrement u of the candidates\nso a slot frees up next time", fs=9.5)
    save(fig, "d15_alloc")


# 16 aging ------------------------------------------------------------------------------------------
def d16():
    fig, ax = canvas()
    axb = fig.add_axes([0.08, 0.2, 0.52, 0.68])
    x = list(range(0, 13))
    stale = [3, 3, 3, 3, 3, 3, 1, 1, 1, 1, 1, 1, 0]  # halved at ticks
    stale = [3, 3, 3, 3, 1, 1, 1, 1, 0, 0, 0, 0, 0]
    useful = [3, 3, 3, 3, 1, 2, 3, 3, 1, 2, 3, 3, 1]
    axb.step(x, stale, where="post", color=ORANGE, lw=3, label="stale entry (never useful again)")
    axb.step(x, useful, where="post", color=TEAL, lw=3, label="useful entry (keeps earning u ↑)")
    for t in (4, 8, 12): axb.axvline(t, color=GRAY, ls=":", lw=1)
    axb.set_ylim(-0.3, 3.6); axb.set_yticks([0, 1, 2, 3]); axb.set_ylabel("useful counter u")
    axb.set_xticks([4, 8, 12]); axb.set_xticklabels(["halve", "halve", "halve"]); axb.set_xlabel("every 2¹⁸ updates")
    axb.legend(frameon=False, fontsize=9, loc="lower left"); axb.spines[["top", "right"]].set_visible(False)
    axb.axhline(0, color=GREEN, lw=0); axb.annotate("u = 0 → can be replaced", (8.2, 0.12), color=GREEN, fontsize=10, fontweight="bold")
    B(ax, 64, 24, 34, 15, "", fc=LIGHT, ec=GRAY)
    T(ax, 81, 35.5, "Without aging", fs=12, bold=True, c=RED)
    T(ax, 81, 29, "old entries keep u > 0 forever\n→ no free slots → no new\nlearning (table 'freezes')", fs=10)
    B(ax, 64, 5, 34, 15, "", fc=LIGHT, ec=GRAY)
    T(ax, 81, 16.5, "With aging", fs=12, bold=True, c=GREEN)
    T(ax, 81, 10, "periodic halving lets stale\nentries decay to 0 and be\nreplaced by fresh patterns", fs=10)
    save(fig, "d16_aging")


# 17 our implementation -----------------------------------------------------------------------------
def d17():
    fig, ax = canvas()
    T(ax, 28, 44, "Our default configuration = 9 KB", fs=13.5, bold=True, c=NAVY)
    B(ax, 4, 6, 12, 33, "", fc=LIGHT, ec=GRAY)
    T(ax, 10, 22, "GHR\nfolded\nper table", fs=10, c=NAVY)
    for i, (n, h) in enumerate([("T4", 130), ("T3", 44), ("T2", 15), ("T1", 5)]):
        B(ax, 20, 33 - i * 6.5, 28, 5.5, f"{n}   H={h}   1024 × 14 b", fc=NAVY, fs=10, bold=True)
    B(ax, 20, 6, 28, 5.5, "T0   bimodal   8192 × 2 b", fc=GRAY, fs=10, bold=True)
    T(ax, 34, 3.5, "tagged: 4 × 1024 × 14 b = 7 KB   |   base: 2 KB", fs=9.5, c="#444")
    B(ax, 54, 38, 43, 6, "What matches the paper", fc=GREEN, fs=11.5, bold=True)
    T(ax, 55.5, 31.5, "✔ bimodal base + tagged tables\n✔ geometric lengths 5, 15, 44, 130\n✔ partial tags, 3-bit ctr, u counter\n✔ longest match = provider, alt = next\n✔ allocate on mispredict in longer table", fs=10, ha="left")
    B(ax, 54, 21, 43, 6, "Deliberately simplified", fc=ORANGE, fs=11.5, bold=True)
    T(ax, 55.5, 14.5, "• first eligible table (paper: random 2:1)\n• halve all u every 2¹⁸ (paper: alternate clear)\n• USE_ALT_ON_NA optional (E5), 1 alloc per miss\n• no loop predictor / statistical corrector\n• tag 0 may match untouched entries", fs=10, ha="left")
    save(fig, "d17_impl")


# 18 experiment setup -------------------------------------------------------------------------------
def d18():
    fig, ax = canvas()
    B(ax, 2, 30, 17, 10, "SPEC traces\nperlbench\ngcc · gobmk", fc=NAVY, fs=10.5, bold=True)
    A(ax, 19, 35, 26, 35)
    B(ax, 26, 24, 36, 22, "", fc=LIGHT, ec=NAVY, lw=2)
    T(ax, 44, 43, "ChampSim", fs=13, bold=True, c=NAVY)
    B(ax, 29, 32, 30, 6, "out-of-order core, penalty = 15", fc="white", tc=NAVY, ec=GRAY, fs=9.5)
    B(ax, 29, 25.5, 30, 5.5, "plug-in predictor: bimodal | gshare | TAGE", fc=TEAL, fs=9.5, bold=True)
    A(ax, 62, 35, 69, 35)
    B(ax, 69, 30, 28, 10, "MPKI  (misses / 1000 instr)\nIPC   (instr / cycle)", fc=ORANGE, fs=10.5, bold=True)
    T(ax, 50, 21, "5 M warm-up + 20 M measured instructions per run · 84 runs", fs=10.5, c="#444")
    for i, (n, t, d) in enumerate([("E1", "Equal storage", "bimodal · gshare · TAGE\n4, 8, 16, 32, 64 KB"), ("E2", "Number of tables", "1, 2, 3, 4, 6 tagged tables\n(16 KB budget)"), ("E3", "History lengths", "longest 20…600\nshortest 2…20")]):
        x = 3 + i * 32.5
        B(ax, x, 3, 30, 15, "", fc="white", ec=TEAL, lw=2)
        B(ax, x, 13, 30, 5, f"{n}  {t}", fc=TEAL, fs=11, bold=True)
        T(ax, x + 15, 7.5, d, fs=10)
    save(fig, "d18_setup")


# 19 E1 ---------------------------------------------------------------------------------------------
def d19():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5.6))
    fig.subplots_adjust(0.07, 0.14, 0.98, 0.9, wspace=0.22)
    for lab, col, nm in [("bimodal", GRAY, "bimodal"), ("gshare", GOLD, "gshare"), ("tage_nt4", TEAL, "TAGE")]:
        ks = [4, 8, 16, 32, 64]
        m = [avg(lambda r, k=k, lab=lab: r["exp"] == "E1" and r["label"] == lab and r["budget_kb"] == k, "mpki") for k in ks]
        i = [avg(lambda r, k=k, lab=lab: r["exp"] == "E1" and r["label"] == lab and r["budget_kb"] == k, "ipc") for k in ks]
        a1.plot(ks, m, "o-", color=col, lw=3, ms=8, label=nm); a2.plot(ks, i, "o-", color=col, lw=3, ms=8, label=nm)
    for a, yl in [(a1, "average MPKI (lower = better)"), (a2, "average IPC (higher = better)")]:
        a.set_xscale("log", base=2); a.set_xticks([4, 8, 16, 32, 64]); a.set_xticklabels(["4", "8", "16", "32", "64"])
        a.set_xlabel("predictor storage (KB)"); a.set_ylabel(yl); a.spines[["top", "right"]].set_visible(False); a.grid(alpha=0.25)
    a1.legend(frameon=False, fontsize=11)
    a1.set_title("Misprediction rate", fontsize=13, color=NAVY, fontweight="bold"); a2.set_title("Performance", fontsize=13, color=NAVY, fontweight="bold")
    a1.annotate("TAGE 4 KB ≈ gshare 16–32 KB", (4, 8.11), (7.5, 10.3), arrowprops=dict(arrowstyle="->", color=TEAL), color=TEAL, fontsize=10.5, fontweight="bold")
    save(fig, "d19_e1")


# 20 E2 ---------------------------------------------------------------------------------------------
def d20():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5.6), gridspec_kw={"width_ratios": [1, 1.25]})
    fig.subplots_adjust(0.07, 0.14, 0.98, 0.88, wspace=0.2)
    nts = [1, 2, 3, 4, 6, 8]
    m = [avg(lambda r, n=n: r["exp"] == "E2" and r["label"] == f"nt={n}", "mpki") for n in nts]
    bars = a1.bar([str(n) for n in nts], m, color=[TEAL if n in (1, 2, 4, 8) else "white" for n in nts], edgecolor=TEAL, lw=2.5, hatch=None)
    for b, v in zip(bars, m): a1.text(b.get_x() + b.get_width() / 2, v + 0.15, f"{v:.2f}", ha="center", fontsize=10.5, fontweight="bold")
    a1.set_xlabel("tagged tables"); a1.set_ylabel("average MPKI"); a1.set_title("Average over 3 traces (16 KB)", fontsize=12, color=NAVY, fontweight="bold")
    a1.text(0.5, 0.93, "hollow = 3 and 6 tables use 12.5 KB\n(power-of-2 sizes), not equal storage", transform=a1.transAxes, fontsize=9, color="#555", ha="center", va="top")
    a1.spines[["top", "right"]].set_visible(False)
    for t, col in [("perlbench", ORANGE), ("gobmk", NAVY), ("gcc", GREEN)]:
        a2.plot([str(n) for n in nts], [avg(lambda r, n=n, t=t: r["exp"] == "E2" and r["label"] == f"nt={n}" and r["tr"] == t, "mpki") for n in nts], "o-", color=col, lw=2.5, ms=7, label=t)
    a2.set_yscale("log"); a2.set_xlabel("tagged tables"); a2.set_ylabel("MPKI (log scale)"); a2.legend(frameon=False)
    a2.set_title("Per trace: big gains up to 4 tables, small beyond", fontsize=12, color=NAVY, fontweight="bold"); a2.spines[["top", "right"]].set_visible(False)
    save(fig, "d20_e2")


# 21 E3 ---------------------------------------------------------------------------------------------
def d21():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5.6))
    fig.subplots_adjust(0.07, 0.15, 0.98, 0.88, wspace=0.22)
    def series(exp, lab_fmt, vals, default):
        out = []
        for v in vals:
            lab = lab_fmt.format(v)
            if v == default: out.append(avg(lambda r: r["exp"] == "E3a_maxh" and r["label"] == "maxh=130", "mpki"))
            else: out.append(avg(lambda r, lab=lab: r["exp"] == exp and r["label"] == lab, "mpki"))
        return out
    mx = [20, 60, 130, 300, 600]
    mn = [2, 5, 10, 20]
    ym = series("E3a_maxh", "maxh={}", mx, 130)
    yn = [avg(lambda r, v=v: r["exp"] == "E3b_minh" and r["label"] == f"minh={v}", "mpki") if v != 5 else avg(lambda r: r["exp"] == "E3a_maxh" and r["label"] == "maxh=130", "mpki") for v in mn]
    for a, xs, ys, xl, dflt in [(a1, mx, ym, "longest history length", 130), (a2, mn, yn, "shortest history length", 5)]:
        a.plot(range(len(xs)), ys, "o-", color=TEAL, lw=3, ms=9)
        a.set_xticks(range(len(xs))); a.set_xticklabels([str(x) for x in xs]); a.set_xlabel(xl); a.set_ylabel("average MPKI")
        i = xs.index(dflt); a.plot([i], [ys[i]], "o", ms=14, mfc="none", mec=ORANGE, mew=2.5); a.annotate("default", (i, ys[i]), (i, ys[i] + (max(ys) - min(ys)) * 0.35 + 0.05), ha="center", color=ORANGE, fontweight="bold", arrowprops=dict(arrowstyle="->", color=ORANGE))
        a.spines[["top", "right"]].set_visible(False); a.grid(alpha=0.25)
    a1.set_title("Too short misses long patterns; too long adds noise", fontsize=11, color=NAVY, fontweight="bold")
    a2.set_title("Shortest length: 5–10 is the sweet spot", fontsize=11, color=NAVY, fontweight="bold")
    save(fig, "d21_e3")


# 22 pros/cons TAGE ---------------------------------------------------------------------------------
def d22():
    fig, ax = canvas()
    B(ax, 2, 4, 31, 40, "", fc="#E7F4EC", ec=GREEN, lw=2); T(ax, 17.5, 40.5, "PROS", fs=15, bold=True, c=GREEN)
    T(ax, 4, 23, "+ Adapts history length per branch\n\n+ Tags remove most aliasing\n\n+ Best accuracy per storage bit\n   (4 KB TAGE ≈ 16–64 KB gshare)\n\n+ Same idea scales: used in\n   modern real CPUs", fs=10.5, ha="left")
    B(ax, 35, 4, 31, 40, "", fc="#FBEAE6", ec=RED, lw=2); T(ax, 50.5, 40.5, "CONS", fs=15, bold=True, c=RED)
    T(ax, 37, 23, "− Many tables read in parallel →\n   more power, area, latency\n\n− Tags + u bits cost storage\n\n− Needs tuning (lengths, sizes,\n   aging period)\n\n− Slow to learn a brand-new branch", fs=10.5, ha="left")
    B(ax, 68, 4, 30, 40, "", fc=LIGHT, ec=NAVY, lw=2); T(ax, 83, 40.5, "NOT in our version", fs=13, bold=True, c=NAVY)
    for i, s in enumerate(["multi-entry allocation", "path history", "loop predictor", "statistical corrector", "speculative history repair", "more traces (SPEC 2017)"]):
        B(ax, 71, 32 - i * 5.3, 24, 4.2, s, fc="white", tc=NAVY, ec=NAVY, fs=9.5)
    save(fig, "d22_proscons")


# 23 conclusion -------------------------------------------------------------------------------------
def d23():
    fig, ax = canvas()
    for i, (big, small, col) in enumerate([("26–55 %", "fewer mispredictions than gshare\nat equal storage (all 3 traces)", TEAL), ("16×", "less storage: TAGE 4 KB beats\ngshare 64 KB (perlbench, gcc)", NAVY), ("4 tables", "with lengths 5 → 130 is a robust\ndefault; best lengths vary by program", ORANGE)]):
        x = 3 + i * 32.5
        B(ax, x, 15, 30, 28, "", fc="white", ec=col, lw=3)
        T(ax, x + 15, 34, big, fs=32, bold=True, c=col); T(ax, x + 15, 22, small, fs=12, c="#333")
    B(ax, 3, 4, 94, 7, "Lower MPKI → fewer pipeline flushes → higher IPC (up to +57 % on gobmk, TAGE 64 KB vs bimodal)", fc=NAVY, fs=12.5, bold=True)
    save(fig, "d23_conclusion")


def d24():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5.6), gridspec_kw={"width_ratios": [1.2, 1]})
    fig.subplots_adjust(0.07, 0.15, 0.98, 0.88, wspace=0.22)
    tg = [4, 6, 8, 9, 11, 13]
    ys = [avg(lambda r, v=v: r["exp"] == "E4_tag" and r["label"] == f"tag={v}", "mpki") for v in tg]
    a1.plot(range(len(tg)), ys, "o-", color=TEAL, lw=3, ms=9); a1.set_xticks(range(len(tg))); a1.set_xticklabels(tg)
    a1.set_xlabel("tag width (bits)"); a1.set_ylabel("average MPKI")
    i = tg.index(9); a1.plot([i], [ys[i]], "o", ms=14, mfc="none", mec=ORANGE, mew=2.5); a1.annotate("default 9 bits", (i, ys[i]), (i - 0.3, ys[i] + 1.6), color=ORANGE, fontweight="bold", ha="center", arrowprops=dict(arrowstyle="->", color=ORANGE))
    a1.text(2.4, ys[0] - 0.7, "4-bit: false matches\n(1 in 16 lookups)", fontsize=10, color=RED, fontweight="bold")
    a1.set_title("Tag width: 8–9 bits is enough", fontsize=12, color=NAVY, fontweight="bold"); a1.spines[["top", "right"]].set_visible(False); a1.grid(alpha=0.25)
    g = avg(lambda r: r["exp"] == "E1" and r["predictor"] == "tage" and r["budget_kb"] == 16, "mpki"); l = avg(lambda r: r["exp"] == "E3c_linear", "mpki")
    bars = a2.bar(["geometric\n5·15·44·130", "linear\n5·47·88·130"], [g, l], color=[TEAL, GRAY], width=0.55)
    for b, v in zip(bars, [g, l]): a2.text(b.get_x() + b.get_width() / 2, v + 0.15, f"{v:.2f}", ha="center", fontsize=11, fontweight="bold")
    a2.set_ylabel("average MPKI"); a2.set_title(f"Geometric beats linear by {(l/g-1)*100:.0f}%", fontsize=12, color=NAVY, fontweight="bold"); a2.spines[["top", "right"]].set_visible(False)
    save(fig, "d24_tags_linear")


def d25():
    fig, ax = plt.subplots(1, 2, figsize=(12, 5.6), gridspec_kw={"width_ratios": [1.2, 1]})
    fig.subplots_adjust(0.07, 0.17, 0.98, 0.88, wspace=0.22)
    labs = ["default", "use_alt_on_na", "no_useful_counters", "no_aging"]; names = ["default", "+ USE_ALT\n_ON_NA", "no useful\ncounters", "no aging"]
    cols = [GRAY, GREEN, RED, ORANGE]
    ref = {t: avg(lambda r, t=t: r["exp"] == "E5_policy" and r["label"] == "default" and r["tr"] == t, "mpki") for t in ("perlbench", "gcc", "gobmk")}
    w = 0.26
    for k, t in enumerate(("perlbench", "gobmk", "gcc")):
        vals = [(avg(lambda r, l=l, t=t: r["exp"] == "E5_policy" and r["label"] == l and r["tr"] == t, "mpki") / ref[t] - 1) * 100 for l in labs]
        ax[0].bar([i + (k - 1) * w for i in range(4)], vals, w, color=[(ORANGE, NAVY, GREEN)[k]] * 4, label=t)
    ax[0].axhline(0, color="k", lw=0.8); ax[0].set_xticks(range(4)); ax[0].set_xticklabels(names); ax[0].set_ylabel("MPKI change vs default (%)"); ax[0].legend(frameon=False)
    ax[0].set_title("Switch off one mechanism at a time (up = worse)", fontsize=12, color=NAVY, fontweight="bold"); ax[0].spines[["top", "right"]].set_visible(False)
    ax[1].axis("off"); ax[1].set_xlim(0, 10); ax[1].set_ylim(0, 10)
    for i, (h, b, c) in enumerate([("Useful counters matter most", "+13 % MPKI on gobmk without them", RED), ("Aging helps on gobmk", "+5 % on gobmk without it (±1 % elsewhere)", ORANGE), ("USE_ALT_ON_NA", "small: −1.6 % on perlbench, within ±1 % elsewhere", GREEN)]):
        y = 8 - i * 3.2
        ax[1].add_patch(FancyBboxPatch((0.2, y - 1.2), 9.6, 2.6, boxstyle="round,pad=0,rounding_size=0.3", fc="white", ec=c, lw=3))
        ax[1].text(5, y + 0.6, h, ha="center", va="center", fontsize=12, fontweight="bold", color=c); ax[1].text(5, y - 0.45, b, ha="center", va="center", fontsize=10.5, color="#333")
    save(fig, "d25_policy")


for f in [d02, d03, d04, d05, d06, d07, d08, d09, d10, d11, d12, d13, d14, d15, d16, d17, d18, d19, d20, d21, d22, d23, d24, d25]:
    f()
print(sorted(os.listdir(OUT)))
