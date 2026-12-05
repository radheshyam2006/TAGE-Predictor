"""Extra intuition-first diagrams (analogies + worked examples). Run: python diagrams2.py"""
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from diagrams import *   # helpers, palette, data (re-renders the base diagrams, harmless)


def n01():
    fig, ax = canvas()
    steps = [("1", "Why predict?", "pipelines hate waiting", NAVY), ("2", "Learn from the past", "2-bit counter", TEAL), ("3", "Use context", "history: bimodal → gshare", NAVY),
             ("4", "The TAGE idea", "a team of experts", ORANGE), ("5", "How TAGE works", "predict · learn · forget", TEAL), ("6", "Does it work?", "our experiments", NAVY)]
    pos = [(4, 28), (36, 28), (68, 28), (4, 6), (36, 6), (68, 6)]
    for (n, t, s, c), (x, y) in zip(steps, pos):
        B(ax, x, y, 28, 14, "", fc="white", ec=c, lw=3)
        ax.add_patch(Circle((x + 4, y + 10), 2.6, fc=c)); T(ax, x + 4, y + 10, n, fs=15, c="white", bold=True)
        T(ax, x + 17, y + 9.5, t, fs=14, bold=True, c=c); T(ax, x + 17, y + 4.2, s, fs=11, c="#444")
    A(ax, 32, 35, 36, 35, c=GRAY); A(ax, 64, 35, 68, 35, c=GRAY); A(ax, 32, 13, 36, 13, c=GRAY); A(ax, 64, 13, 68, 13, c=GRAY)
    A(ax, 82, 28, 18, 20.5, c=GRAY, rad=0.0)
    T(ax, 50, 44.2, "Today's story in six steps", fs=15, bold=True, c=NAVY)
    save(fig, "n01_roadmap")


def n02():
    fig, ax = canvas()
    T(ax, 28, 43, "Analogy: driving to a fork you cannot see past", fs=14, bold=True, c=NAVY)
    ax.plot([4, 30], [24, 24], color="#555", lw=14, solid_capstyle="butt")
    ax.plot([30, 58], [24, 36], color="#555", lw=14, solid_capstyle="butt"); ax.plot([30, 58], [24, 12], color="#555", lw=14, solid_capstyle="butt")
    B(ax, 6, 21, 9, 6, "CAR", fc=ORANGE, fs=11, bold=True)
    T(ax, 30, 31, "FORK\n(branch)", fs=12, bold=True, c=NAVY)
    T(ax, 36, 38, "taken path", fs=11, c=TEAL, bold=True, ha="left"); T(ax, 36, 8, "not-taken path", fs=11, c=ORANGE, bold=True, ha="left")
    T(ax, 28, 3, "Sign says which way — but you only see it after you've already driven on.\nStop and wait = waste time.  Guess and keep driving = fast if right.", fs=11, c="#333")
    rows = [("Car driving", "instructions entering the pipeline"), ("Fork in the road", "a branch (if / loop)"), ("Sign you read too late", "branch result known at Execute"),
            ("Guess & keep driving", "prediction + speculation"), ("Wrong guess → U-turn", "flush: ~15 cycles lost")]
    T(ax, 79, 43, "Analogy  →  CPU", fs=14, bold=True, c=NAVY)
    for i, (a, b) in enumerate(rows):
        y = 36 - i * 7.2
        B(ax, 60, y - 2.8, 17, 5.6, a, fc=LIGHT, tc=NAVY, ec=GRAY, fs=9, bold=True); T(ax, 78.2, y, "=", fs=14, bold=True, c=GRAY)
        B(ax, 79.8, y - 2.8, 19.5, 5.6, b.replace(" entering", "\nentering").replace(" known", "\nknown"), fc=NAVY, fs=8.5, bold=False)
    save(fig, "n02_fork")


def n03():
    fig, ax = canvas()
    T(ax, 50, 44, "A loop branch: taken 9 times, then falls out (N) — repeated", fs=14, bold=True, c=NAVY)
    seq = ("T" * 9 + "N") * 2
    cw = 4.6; x0 = 4
    def row(y, label, cells, bad):
        T(ax, 3.5, y + 2.5, label, fs=10.5, bold=True, c=NAVY, ha="left", va="center")
        for i, c in enumerate(cells):
            col = (RED if i in bad else (TEAL if c == "T" else ORANGE))
            B(ax, x0 + i * cw, y - 3.2, cw - 0.5, 4.6, c, fc=col, fs=11, bold=True, r=0.4)
    # shift label out
    ax.set_xlim(0, 100)
    T(ax, 50, 38.5, "what really happens", fs=11, c=GRAY)
    row(34, "", seq, set())
    one = ["T"] + list(seq[:-1]); b1 = {i for i in range(20) if one[i] != seq[i]}
    T(ax, 50, 28.5, "1-bit predictor (\"same as last time\")   →  2 misses per loop", fs=11.5, bold=True, c=RED)
    row(24, "", one, b1)
    c = 3; two = []; b2 = set()
    for i, o in enumerate(seq):
        p = "T" if c >= 2 else "N"; two.append(p)
        if p != o: b2.add(i)
        c = min(3, c + 1) if o == "T" else max(0, c - 1)
    T(ax, 50, 18.5, "2-bit predictor (hysteresis)   →  1 miss per loop", fs=11.5, bold=True, c=GREEN)
    row(14, "", two, b2)
    B(ax, 6, 2.5, 88, 6, "Red = wrong guess.  Hysteresis means one surprise (the loop exit) does not change the habit.", fc=LIGHT, tc=NAVY, ec=GRAY, fs=12)
    save(fig, "n03_pattern")


def n04():
    fig, ax = canvas()
    T(ax, 50, 44, "2-bit counter, step by step  (starts at 2 = weakly taken)", fs=14, bold=True, c=NAVY)
    seq = "TTNTNNNTTT"; c = 2; cols = []
    for o in seq:
        p = "T" if c >= 2 else "N"; cols.append((o, c, p)); c = min(3, c + 1) if o == "T" else max(0, c - 1)
    labs = ["actual outcome", "counter before", "predicts", "result"]
    for r, l in enumerate(labs): T(ax, 12, 34 - r * 7.5, l, fs=11, bold=True, c=NAVY, ha="right")
    for i, (o, cc, p) in enumerate(cols):
        x = 14 + i * 8.4
        B(ax, x, 31.5, 7.4, 5.4, o, fc=TEAL if o == "T" else ORANGE, fs=13, bold=True)
        B(ax, x, 24, 7.4, 5.4, str(cc), fc=LIGHT, tc=NAVY, ec=GRAY, fs=13, bold=True)
        B(ax, x, 16.5, 7.4, 5.4, p, fc=TEAL if p == "T" else ORANGE, fs=13, bold=True)
        ok = o == p
        B(ax, x, 9, 7.4, 5.4, "✓" if ok else "✗", fc=GREEN if ok else RED, fs=14, bold=True)
    hit = sum(1 for o, _, p in cols if o == p)
    T(ax, 50, 3.5, f"{hit}/10 correct. It follows the majority but needs two surprises in a row to change its mind — ideal for noisy branches.", fs=11.5, c="#333")
    save(fig, "n04_counter")


def n05():
    fig, ax = canvas()
    T(ax, 50, 44.3, "Why history helps: branches copy each other", fs=14, bold=True, c=NAVY)
    B(ax, 3, 20, 26, 20, "", fc="#F6F7F9", ec=GRAY)
    T(ax, 4.5, 37, "if (a > 0)   ← branch A", fs=11, c=NAVY, ha="left", bold=True); T(ax, 4.5, 31, "   …", fs=11, ha="left")
    T(ax, 4.5, 26, "if (a > 0)   ← branch B", fs=11, c=ORANGE, ha="left", bold=True); T(ax, 4.5, 21.5, "B is always the same as A!", fs=10, c="#444", ha="left")
    B(ax, 33, 26, 30, 14, "", fc="#FBEAE6", ec=RED, lw=2)
    T(ax, 48, 37.5, "Bimodal (no history)", fs=12, bold=True, c=RED)
    T(ax, 48, 32, "B's counter sees T,N,T,N…\nstays near the middle", fs=10.5); T(ax, 48, 27.8, "≈ 50 % wrong", fs=12, bold=True, c=RED)
    B(ax, 67, 26, 30, 14, "", fc="#E7F4EC", ec=GREEN, lw=2)
    T(ax, 82, 37.5, "History-based (gshare / TAGE)", fs=12, bold=True, c=GREEN)
    T(ax, 82, 32, "index includes \"A was T / N\"\n→ two separate counters", fs=10.5); T(ax, 82, 27.8, "≈ 0 % wrong", fs=12, bold=True, c=GREEN)
    # two counters
    for i, (h, p, c) in enumerate([("history ends in T", "predict T", TEAL), ("history ends in N", "predict N", ORANGE)]):
        B(ax, 18 + i * 40, 6, 36, 10, "", fc="white", ec=c, lw=2.5)
        T(ax, 36 + i * 40, 12.8, h, fs=11, c="#333"); T(ax, 36 + i * 40, 8.5, "→ " + p, fs=13, bold=True, c=c)
    T(ax, 50, 19, "the history acts as the key that selects the right counter", fs=11, c=NAVY, bold=True)
    save(fig, "n05_correlation")


def n06():
    fig, ax = canvas()
    T(ax, 50, 44.3, "How much history? Every length has a catch", fs=14, bold=True, c=NAVY)
    for k, (H, ttl, c, ctx, pro, con) in enumerate([(2, "SHORT history (2 bits)", ORANGE, "4 possible situations", "learns fast — each situation seen often", "different cases look the same → confused"),
                                                   (16, "LONG history (16 bits)", TEAL, "65,536 possible situations", "very precise — knows the exact path", "each situation seen rarely → slow to learn")]):
        x0 = 3 + k * 49
        T(ax, x0 + 22, 40, ttl, fs=13, bold=True, c=c)
        for i in range(16):
            vis = i >= 16 - H
            B(ax, x0 + i * 2.75, 31, 2.5, 5, "", fc=c if vis else LIGHT, ec=c if vis else GRAY, r=0.3)
        T(ax, x0 + 22, 28.3, "← older        recent →", fs=9, c=GRAY)
        T(ax, x0 + 22, 23.5, ctx, fs=11.5, bold=True, c="#333")
        B(ax, x0, 13.5, 44, 6, "✔  " + pro, fc="#E7F4EC", tc=GREEN, ec=GREEN, fs=10.5, bold=True)
        B(ax, x0, 6, 44, 6, "✘  " + con, fc="#FBEAE6", tc=RED, ec=RED, fs=10.5, bold=True)
    B(ax, 30, 0.6, 40, 4, "→ use SEVERAL lengths at once = TAGE", fc=NAVY, fs=12, bold=True)
    save(fig, "n06_lengths")


def n07():
    fig, ax = canvas()
    T(ax, 50, 44.3, "TAGE = a team of experts, from general to very specific", fs=14, bold=True, c=NAVY)
    ex = [("T0", "knows only the\nbranch address", 4, GRAY), ("T1", "address + last 5 outcomes", 11, NAVY), ("T2", "address + last 15", 20, NAVY), ("T3", "address + last 44", 31, NAVY), ("T4", "address + last 130", 44, TEAL)]
    for i, (n, d, w, c) in enumerate(ex):
        y = 35 - i * 6.3
        B(ax, 3, y - 2.7, 7, 5.4, n, fc=c, fs=12, bold=True)
        B(ax, 11, y - 1.8, w, 3.6, "", fc=c, r=0.4)
        T(ax, 12 + w + 1, y, d, fs=10.5, c="#333", ha="left")
    T(ax, 11, 41, "how much context each expert looks at  →", fs=10.5, c=GRAY, ha="left")
    B(ax, 78, 10, 20, 28, "", fc=LIGHT, ec=NAVY, lw=2)
    T(ax, 88, 35, "The rule", fs=13, bold=True, c=NAVY)
    T(ax, 88, 22, "1. Ask everyone at once\n\n2. Only experts who\n    RECOGNISE the\n    situation answer\n    (tag match)\n\n3. The most specific\n    one wins", fs=9.5, c="#222")
    B(ax, 3, 0.8, 70, 4.2, "Nobody recognises it?  →  fall back to the generalist T0.", fc=NAVY, fs=12, bold=True)
    save(fig, "n07_experts")


def n08():
    fig, ax = canvas()
    T(ax, 26, 44.3, "1. PREDICT", fs=14, bold=True, c=TEAL); T(ax, 75, 44.3, "2. LEARN  (actual outcome = NOT taken)", fs=14, bold=True, c=ORANGE)
    rows = [("T4  (H=130)", "tag ✗ no match", None, GRAY), ("T3  (H=44)", "tag ✓  ctr=+2 (T)  u=1", "PROVIDER", TEAL), ("T2  (H=15)", "tag ✓  ctr=−1 (N)", "ALTERNATE", GOLD), ("T1  (H=5)", "tag ✗ no match", None, GRAY), ("T0  (base)", "ctr=2 (T)", None, GRAY)]
    for i, (n, d, role, c) in enumerate(rows):
        y = 36 - i * 6.6
        B(ax, 2, y - 2.6, 13, 5.2, n, fc=NAVY if role != None else GRAY, fs=9.5, bold=True)
        B(ax, 16, y - 2.6, 25, 5.2, d, fc="white", tc="#222", ec=c, lw=2 if role else 1, fs=9.5)
        if role: B(ax, 42, y - 2.0, 11.5, 4, role, fc=c, tc="#222" if c == GOLD else "white", fs=8.5, bold=True, r=0.5)
    B(ax, 2, 1.8, 51, 5.2, "Provider T3 says TAKEN → predict TAKEN", fc=TEAL, fs=11.5, bold=True)
    A(ax, 56, 24, 60, 24, c=GRAY, lw=3)
    steps = [("Provider T3 was wrong, alternate T2 was right", "ctr: +2 → +1   (moves toward N)", ORANGE), ("Provider ≠ alternate and provider wrong", "u of T3: 1 → 0  (less trusted)", ORANGE), ("Mispredicted → allocate in a LONGER table", "T4 gets a new entry: tag, ctr=−1, u=0", TEAL), ("Next time this exact situation", "T4 recognises it and predicts N", GREEN)]
    for i, (a, b, c) in enumerate(steps):
        y = 36 - i * 9.6
        B(ax, 61, y - 3.8, 37, 8, "", fc="white", ec=c, lw=2.5)
        T(ax, 79.5, y + 1.6, a, fs=9.5, bold=True, c=c); T(ax, 79.5, y - 1.8, b, fs=10, c="#333")
        if i < 3: A(ax, 79.5, y - 3.9, 79.5, y - 5.8, c=GRAY, lw=1.5)
    save(fig, "n08_worked")


def n09():
    fig, ax = canvas()
    f = lambda p: avg(lambda r: r["exp"] == "E1" and r["predictor"] == p and r["budget_kb"] == 16, "mpki")
    b, g, t = f("bimodal"), f("gshare"), f("tage")
    T(ax, 50, 44.3, "Each step fixed the previous step's main weakness  (avg MPKI, 16 KB, 3 traces)", fs=13.5, bold=True, c=NAVY)
    items = [("Bimodal", b, "no history", "only knows each\nbranch's own habit", GRAY, 6), ("gshare", g, "one length, no tags", f"adds history\n−{(1-g/b)*100:.0f}% misses vs bimodal", NAVY, 36), ("TAGE", t, "complex hardware", f"many lengths + tags\n−{(1-t/g)*100:.0f}% misses vs gshare", TEAL, 66)]
    for name, v, weak, fix, c, x in items:
        h = 6 + v * 2.0
        B(ax, x, 6, 28, h, "", fc=c)
        T(ax, x + 14, 6 + h - 4, name, fs=15, bold=True, c="white"); T(ax, x + 14, 6 + h - 10, f"{v:.1f} MPKI", fs=17, bold=True, c="white")
        T(ax, x + 14, 3.2, fix, fs=10, c="#333")
        if name != "TAGE": pass
    T(ax, 21, 40, "problem: blind to correlation", fs=10.5, c=RED, bold=True); T(ax, 51, 40, "problem: same length for all,\naliasing", fs=10.5, c=RED, bold=True); T(ax, 81, 40, "cost: more hardware, more\ncomplexity", fs=10.5, c=GRAY, bold=True)
    save(fig, "n09_steps")


def n10():
    fig, ax = canvas()
    T(ax, 50, 44.3, "Every design choice has a reason", fs=14, bold=True, c=NAVY)
    cards = [("4 tagged tables", "enough lengths to cover short\nand long patterns; more = tiny gain", TEAL), ("Geometric lengths\n5 · 15 · 44 · 130", "most branches need short history,\nfew need long → dense at short end", NAVY),
             ("9-bit partial tag", "kills most aliasing; full tags\ntoo costly (false match 1/512)", ORANGE), ("3-bit counter", "signed: sign = prediction,\nsmall = weak / newly learned", TEAL),
             ("2-bit useful (u)", "marks entries that proved better\nthan alternate → protect them", NAVY), ("XOR folding", "long history → short index:\n1 gate, balanced 0/1, no extra bits", ORANGE),
             ("Aging of u", "halve all u every 2^18 updates\n→ stale entries can be replaced", TEAL), ("Base T0 ≈ 1/8 budget", "always gives an answer when\nno tag matches; cheap bimodal", NAVY)]
    for i, (a, b, c) in enumerate(cards):
        x = 2 + (i % 4) * 24.5; y = 24 - (i // 4) * 21
        B(ax, x, y, 23, 18.5, "", fc="white", ec=c, lw=3)
        B(ax, x, y + 11, 23, 7.5, "", fc=c, r=0.8); T(ax, x + 11.5, y + 14.8, a, fs=10.5, c="white", bold=True)
        T(ax, x + 11.5, y + 5.5, b, fs=9.3, c="#222")
    save(fig, "n10_choices")


for f in [n01, n02, n03, n04, n05, n06, n07, n08, n09, n10]: f()
print("ok")
