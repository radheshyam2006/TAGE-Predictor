"""Technical diagrams for the dense deck (no analogies; straight, unambiguous arrows). Run: python diagrams4.py"""
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from diagrams import canvas, B, T, A, save, NAVY, TEAL, ORANGE, GOLD, GRAY, LIGHT, RED, GREEN
from matplotlib.patches import Circle
from stats import *

DARK = "#333"


def y_why():
    fig, ax = canvas()
    st = ["Fetch", "Decode", "Rename /\nDispatch", "Execute", "Retire"]
    for i, s in enumerate(st):
        x = 3 + i * 19.5
        B(ax, x, 33, 15, 7, s, fc=ORANGE if i == 3 else NAVY, fs=12, bold=True)
        if i < 4: A(ax, x + 15, 36.5, x + 19.5, 36.5)
    T(ax, 3, 44.3, "branch fetched: next PC needed now", fs=10.5, c=NAVY, bold=True, ha="left")
    A(ax, 10.5, 43, 10.5, 40.3, c=NAVY)
    T(ax, 69, 44.3, "direction known only here", fs=10.5, c=ORANGE, bold=True)
    A(ax, 69, 43, 69, 40.3, c=ORANGE)
    A(ax, 69, 33, 10.5, 33, c=RED, rad=-0.13, lw=2.2)
    T(ax, 40, 27.6, "mispredicted → squash younger instructions, redirect fetch", fs=10.5, c=RED, bold=True)
    ax.plot([0, 100], [24.5, 24.5], color=GRAY, lw=1, ls=":")
    T(ax, 2, 21.5, "Time after the branch is fetched →", fs=11, c=NAVY, bold=True, ha="left")
    T(ax, 2, 15, "correct\nprediction", fs=10.5, c=GREEN, bold=True, ha="left")
    B(ax, 16, 12.3, 81, 5.4, "useful instructions keep flowing", fc=GREEN, fs=10.5, bold=True)
    T(ax, 2, 6, "wrong\nprediction", fs=10.5, c=RED, bold=True, ha="left")
    B(ax, 16, 3.3, 39, 5.4, "wait until the branch executes\n(varies: depth, queues, operands)", fc=GRAY, fs=9.5, bold=True)
    B(ax, 55.4, 3.3, 18.6, 5.4, "redirect penalty\n(fixed parameter)", fc=RED, fs=9.5, bold=True)
    B(ax, 74.4, 3.3, 22.6, 5.4, "useful work resumes", fc=GREEN, fs=10, bold=True)
    save(fig, "y_why")


def y_base():
    fig, ax = canvas()
    def table(x, hi, vals):
        for i, v in enumerate(vals):
            y = 37 - i * 4.4
            B(ax, x, y, 10, 3.7, v, fc=ORANGE if i == hi else LIGHT, tc="white" if i == hi else NAVY, ec=ORANGE if i == hi else GRAY, fs=10, bold=i == hi, r=0.4)
        T(ax, x + 5, 43.3, "2^n × 2-bit\ncounters", fs=9.5, c=NAVY, bold=True)
        return 37 - hi * 4.4 + 1.85
    # bimodal
    B(ax, 1, 0.8, 47, 45, "", fc="white", ec=GRAY, lw=1.2)
    T(ax, 3, 42.5, "Bimodal", fs=14, c=NAVY, bold=True, ha="left")
    yc = table(22, 3, ["01", "10", "11", "00", "10", "01"])
    B(ax, 3.5, yc - 3.5, 10, 7, "PC", fc=NAVY, fs=13, bold=True)
    A(ax, 13.5, yc, 21.8, yc); T(ax, 17.6, yc + 1.6, "low n bits", fs=8.5, c=DARK)
    B(ax, 37, yc - 3.5, 9, 7, "MSB\n→ T / N", fc=TEAL, fs=10, bold=True)
    A(ax, 32.2, yc, 36.8, yc)
    T(ax, 24.5, 4.5, "index = PC mod 2^n · learns each branch's bias", fs=10, c=DARK)
    # gshare
    B(ax, 52, 0.8, 47, 45, "", fc="white", ec=GRAY, lw=1.2)
    T(ax, 54, 42.5, "gshare", fs=14, c=NAVY, bold=True, ha="left")
    yc = table(78, 3, ["01", "10", "11", "00", "10", "01"])
    B(ax, 54, yc - 3.5, 8.5, 7, "PC", fc=NAVY, fs=13, bold=True)
    ax.add_patch(Circle((68.5, yc), 2.6, fc=GOLD, ec=GOLD)); T(ax, 68.5, yc, "⊕", fs=16, bold=True, c=DARK)
    A(ax, 62.5, yc, 65.8, yc)
    B(ax, 64, yc - 13, 9, 6, "GHR\n(n bits)", fc=TEAL, fs=10, bold=True)
    A(ax, 68.5, yc - 7, 68.5, yc - 2.7)
    A(ax, 71.2, yc, 77.8, yc)
    B(ax, 91, yc - 3.5, 7.5, 7, "MSB\n→ T/N", fc=TEAL, fs=9.5, bold=True)
    A(ax, 88.2, yc, 90.8, yc)
    T(ax, 75.5, 4.5, "index = (PC ⊕ GHR) mod 2^n · bias per (branch, path)", fs=10, c=DARK)
    save(fig, "y_base")


def y_lengths():
    fig, ax = canvas()
    for k, (H, ttl, c, ctx, pro, con) in enumerate([(2, "Short history (2 outcomes)", ORANGE, "2^2 = 4 contexts per branch", "each context seen often → trains fast", "different paths map to one context"),
                                                   (16, "Long history (16 outcomes)", TEAL, "2^16 = 65,536 contexts per branch", "separates paths precisely", "each context rare → slow training, more entries")]):
        x0 = 3 + k * 49
        T(ax, x0 + 22, 43.5, ttl, fs=13, bold=True, c=c)
        for i in range(16):
            vis = i >= 16 - H
            B(ax, x0 + i * 2.75, 34, 2.5, 5, "", fc=c if vis else LIGHT, ec=c if vis else GRAY, r=0.3)
        T(ax, x0 + 22, 31.2, "← older outcomes                newest →", fs=9, c=GRAY)
        T(ax, x0 + 22, 26.5, ctx, fs=11.5, bold=True, c=DARK)
        B(ax, x0, 16.5, 44, 6, "+  " + pro, fc="#E7F4EC", tc=GREEN, ec=GREEN, fs=10.5, bold=True)
        B(ax, x0, 9, 44, 6, "−  " + con, fc="#FBEAE6", tc=RED, ec=RED, fs=10.5, bold=True)
    B(ax, 13, 0.8, 74, 5.5, "TAGE: one tagged table per history length; the longest table that matches predicts", fc=NAVY, fs=11.5, bold=True)
    save(fig, "y_lengths")


def y_arch():
    fig, ax = canvas()
    rows_ = [("T4", 130), ("T3", 44), ("T2", 15), ("T1", 5)]
    hit = {"T3": True, "T2": True}
    ys = [40, 32, 24, 16]
    B(ax, 0.5, 3.3, 10, 40.2, "PC\n+\nglobal\nhistory", fc=NAVY, fs=11.5, bold=True)
    for (name, L), y in zip(rows_, ys):
        h = hit.get(name, False); col = GREEN if h else GRAY
        A(ax, 10.5, y, 13.8, y, c=DARK, lw=1.6)
        B(ax, 14, y - 2.7, 15, 5.4, f"PC ⊕ fold(h, {L})", fc=LIGHT, tc=NAVY, ec=GRAY, fs=9.5, bold=True)
        A(ax, 29, y, 31.8, y, c=DARK, lw=1.6)
        B(ax, 32, y - 2.7, 4.5, 5.4, name, fc=NAVY, fs=10, bold=True, r=0.3)
        B(ax, 36.5, y - 2.7, 8, 5.4, "tag", fc=GOLD, tc=DARK, fs=10, r=0.3)
        B(ax, 44.5, y - 2.7, 5, 5.4, "ctr", fc=TEAL, fs=10, r=0.3)
        B(ax, 49.5, y - 2.7, 3.5, 5.4, "u", fc=ORANGE, fs=10, r=0.3)
        A(ax, 53, y, 55.6, y, c=DARK, lw=1.6)
        ax.add_patch(Circle((58, y), 2.3, fc="white", ec=NAVY, lw=1.6)); T(ax, 58, y, "=?", fs=9.5, bold=True, c=NAVY)
        A(ax, 60.3, y, 67.8, y, c=col, lw=2.6 if h else 1.4)
        T(ax, 64, y + 1.4, "hit" if h else "miss", fs=9, c=col, bold=True)
    T(ax, 22.5, 44.6, "index and tag hash", fs=9.5, c=NAVY, bold=True)
    T(ax, 42.5, 44.6, "tagged table (1K entries)", fs=9.5, c=NAVY, bold=True)
    T(ax, 58, 44.6, "tag match", fs=9.5, c=NAVY, bold=True)
    y0 = 6.5
    A(ax, 10.5, y0, 13.8, y0, c=DARK, lw=1.6)
    B(ax, 14, y0 - 2.7, 39, 5.4, "T0: base bimodal, 8K × 2-bit, PC-indexed, no tag", fc=GRAY, fs=10, bold=True)
    A(ax, 53, y0, 67.8, y0, c=DARK, lw=1.6); T(ax, 61, y0 + 1.4, "always", fs=9, c=DARK, bold=True)
    B(ax, 68, 2.5, 13, 41, "", fc=NAVY)
    T(ax, 74.5, 30, "priority\nselect", fs=12, c="white", bold=True)
    T(ax, 74.5, 18, "provider =\nlongest hit\n\nalternate =\nnext hit\n(or T0)", fs=9.5, c="white")
    A(ax, 81, 24, 86.8, 24, lw=2.4)
    B(ax, 87, 19.5, 12, 9, "prediction\n= sign of\nprovider ctr", fc=TEAL, fs=9.5, bold=True)
    T(ax, 93, 13, "here: T3 provides,\nT2 is the alternate", fs=9, c=GREEN, bold=True)
    save(fig, "y_arch")


def y_worked():
    fig, ax = canvas()
    T(ax, 26, 45, "1. Predict", fs=13, c=TEAL, bold=True)
    rows_ = [("T4 (130)", "tag miss", GRAY, None), ("T3 (44)", "tag hit · ctr = +2 · u = 1", TEAL, "PROVIDER"), ("T2 (15)", "tag hit · ctr = −1", GOLD, "ALTERNATE"),
             ("T1 (5)", "tag miss", GRAY, None), ("T0 (base)", "ctr = 2", GRAY, None)]
    for i, (n, d, c, tag) in enumerate(rows_):
        y = 37 - i * 6.6
        B(ax, 1, y, 10, 5.2, n, fc=NAVY if tag else GRAY, fs=10, bold=True, r=0.4)
        B(ax, 12, y, 25, 5.2, d, fc="white", tc=DARK, ec=c, lw=2.2 if tag else 1.2, fs=10, r=0.4)
        if tag: B(ax, 38, y + 0.6, 11.5, 4, tag, fc=c, tc="white" if c == TEAL else DARK, fs=9.5, bold=True, r=0.4)
    B(ax, 1, 1.5, 48.5, 5.5, "T3 ctr = +2 ≥ 0 → predict TAKEN", fc=TEAL, fs=11.5, bold=True)
    T(ax, 77, 45, "2. Update (actual outcome: NOT taken)", fs=13, c=ORANGE, bold=True)
    A(ax, 50.5, 26, 54, 26, c=GRAY, lw=3)
    steps = [("Provider counter moves toward the outcome", "T3 ctr: +2 → +1 (still weakly taken)", ORANGE),
             ("u changes only when provider ≠ alternate", "they differ and T3 was wrong → T3 u: 1 → 0", ORANGE),
             ("Mispredicted → allocate in a longer table", "T4 entry (u = 0): new tag, ctr = −1, u = 0", TEAL)]
    for i, (a, b, c) in enumerate(steps):
        y = 34.5 - i * 8.6
        B(ax, 55, y, 44, 7.2, "", fc="white", ec=c, lw=2.2)
        T(ax, 77, y + 4.9, a, fs=10.3, c=c, bold=True); T(ax, 77, y + 2.0, b, fs=10.3, c=DARK)
        if i < 2: A(ax, 77, y, 77, y - 1.3, c=GRAY, lw=2)
    T(ax, 77, 13.2, "3-bit signed counter (T1–T4): sign = prediction", fs=10, c=NAVY, bold=True)
    for j, v in enumerate(range(-4, 4)):
        x = 56 + j * 5.35
        B(ax, x, 6.3, 5, 5, f"{v:+d}" if v else "0", fc=ORANGE if v < 0 else TEAL, fs=10.5, bold=True, r=0.3)
    T(ax, 66.7, 4.6, "predict NOT taken", fs=9, c=ORANGE, bold=True); T(ax, 88.1, 4.6, "predict TAKEN", fs=9, c=TEAL, bold=True)
    T(ax, 77, 1.6, "new entry starts weak: −1 if outcome N, 0 if T", fs=9.3, c=DARK)
    save(fig, "y_worked")


def y_choices():
    fig, ax = canvas()
    cards = [("4 tagged tables", "1 → 4 tables: biggest gain;\n8 tables: small extra gain", TEAL), ("Lengths 5 · 15 · 44 · 130", "ratio ≈ 3 per table: dense\nat short end, still reaches 130", NAVY),
             ("9-bit tag", "false match ≈ 1/512;\nwider tags gain almost nothing", ORANGE), ("3-bit signed counter", "−4 … +3; sign = prediction;\nnew entries start at 0 / −1", TEAL),
             ("2-bit useful counter u", "+1 if provider right and alt\nwrong; protects good entries", NAVY), ("Allocate only on a miss", "one new entry in a longer\ntable with u = 0", ORANGE),
             ("Aging", "halve every u each 2^18\nbranches: stale entries free up", TEAL), ("Base T0: 8K × 2-bit", "answers when no tag matches;\n2 KB of the 9 KB total", NAVY)]
    for i, (a, b, c) in enumerate(cards):
        x = 1.5 + (i % 4) * 24.5; y = 24 - (i // 4) * 23
        B(ax, x, y, 23, 21, "", fc="white", ec=c, lw=3)
        B(ax, x, y + 14, 23, 7, a, fc=c, fs=10.5, bold=True, r=0.8)
        T(ax, x + 11.5, y + 7, b, fs=10, c=DARK)
    save(fig, "y_choices")


def y_compare():
    fig, ax = canvas()
    cols = [("Bimodal", GRAY), ("gshare", GOLD), ("TAGE", TEAL)]
    avg = lambda p: sum(E1(p, 16, t) for t in TRACES) / N
    rowsd = [("Index", ["PC", "PC ⊕ GHR", "PC ⊕ fold(h, Li) per table"]),
             ("History", ["none", "one fixed length", "5, 15, 44, 130 (geometric)"]),
             ("Tags", ["no", "no", "9-bit per entry"]),
             ("Aliasing", ["high", "high (paths share entries)", "low (tag check)"]),
             ("Hardware", ["1 table read", "1 table read + XOR", "5 parallel reads + select"]),
             ("Update", ["1 counter", "1 counter", "ctr, u, allocate, aging"]),
             (f"MPKI @16 KB ({N} tr.)", [f"{avg('bimodal'):.2f}", f"{avg('gshare'):.2f}", f"{avg('tage'):.2f}"]),
             ("Strength", ["tiny, fast, per-branch bias", "branch correlation", "right length per branch"]),
             ("Weakness", ["no context", "one length; aliasing", "area, power, complexity"])]
    x0, w0, wc, top, rh = 1, 19, 26.3, 42.5, 4.55
    for j, (n, c) in enumerate(cols):
        B(ax, x0 + w0 + j * wc + 0.3, top, wc - 0.6, 3.8, n, fc=c, tc="white" if c != GOLD else DARK, fs=12.5, bold=True, r=0.4)
    for i, (k, vals) in enumerate(rowsd):
        y = top - (i + 1) * rh
        if i % 2 == 0: B(ax, x0, y, w0 + 3 * wc, rh, "", fc=LIGHT, r=0.2)
        T(ax, x0 + 1, y + rh / 2, k, fs=10.5, c=NAVY, bold=True, ha="left")
        for j, val in enumerate(vals):
            T(ax, x0 + w0 + j * wc + wc / 2, y + rh / 2, val, fs=10.3, c=TEAL if (j == 2 and i == 6) else DARK, bold=(i == 6))
    save(fig, "y_compare")


for f in [y_why, y_base, y_lengths, y_arch, y_worked, y_choices, y_compare]: f()
print("ok")
