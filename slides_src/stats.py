"""Key numbers for the dense deck, computed from results/results.csv (all traces present for every config)."""
import csv, os, math, collections
HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.environ.get("RESULTS_CSV", os.path.join(HERE, "..", "results", "results.csv")))))
for r in rows:
    r["ipc"], r["mpki"], r["budget_kb"] = float(r["ipc"]), float(r["mpki"]), float(r["budget_kb"])
    r["tr"] = r["trace"].split(".")[1].split("-")[0]
ORDER = ["perlbench", "bzip2", "gcc", "gobmk", "astar"]   # the 5 traces used (sjeng, xalancbmk only had partial E1 runs; not used)
_e1 = collections.Counter(r["tr"] for r in rows if r["exp"] == "E1")
_ex = collections.Counter(r["tr"] for r in rows if r["exp"] != "E1")
TRACES = [t for t in ORDER if _e1[t] and _e1[t] == max(_e1.values())]   # E1 (main comparison): every trace with all 15 E1 runs
XT = [t for t in ORDER if _ex[t] and _ex[t] == max(_ex.values())]       # E2-E5 (sweeps): traces with all sweep runs
XN = len(XT)
N = len(TRACES)

def v(exp, label, tr, key="mpki", kb=None):
    for r in rows:
        if r["exp"] == exp and r["label"] == label and r["tr"] == tr and (kb is None or r["budget_kb"] == kb): return r[key]
    return None

def mean(exp, label, key="mpki", kb=None): return sum(v(exp, label, t, key, kb) for t in XT) / XN
def gmean(xs): return math.exp(sum(math.log(x) for x in xs) / len(xs))
E1 = lambda p, kb, tr, key="mpki": v("E1", {"tage": "tage_nt4"}.get(p, p), tr, key, kb)
KBS = [4, 8, 16, 32, 64]
mp16 = {p: sum(E1(p, 16, t) for t in TRACES) / N for p in ("bimodal", "gshare", "tage")}
red_vs_gs = {t: 100 * (1 - E1("tage", 16, t) / E1("gshare", 16, t)) for t in TRACES}           # % fewer mispredictions at 16 KB
red_vs_gs_all = [100 * (1 - E1("tage", k, t) / E1("gshare", k, t)) for k in KBS for t in TRACES]
ipc16 = {p: gmean([E1(p, 16, t, "ipc") for t in TRACES]) for p in ("bimodal", "gshare", "tage")}
ipc_gain = {t: 100 * (E1("tage", 16, t, "ipc") / E1("gshare", 16, t, "ipc") - 1) for t in TRACES}
# smallest TAGE budget that beats the 64 KB gshare on each trace
beat64 = {t: next((k for k in KBS if E1("tage", k, t) < E1("gshare", 64, t)), None) for t in TRACES}
e2 = {n: mean("E2", f"nt={n}") for n in (1, 2, 3, 4, 6, 8)}
e3max = {m: mean("E3a_maxh", f"maxh={m}") for m in (20, 60, 130, 300, 600)}
e3min = {m: (mean("E3b_minh", f"minh={m}") if m != 5 else e3max[130]) for m in (2, 5, 10, 20)}
geo, lin = e2[4], mean("E3c_linear", "linear 5,47,88,130")
e4 = {b: mean("E4_tag", f"tag={b}") for b in (4, 6, 8, 9, 11, 13)}
def abl(label): return {t: 100 * (v("E5_policy", label, t) / v("E5_policy", "default", t) - 1) for t in XT}
e5 = {l: abl(l) for l in ("use_alt_on_na", "no_useful_counters", "no_aging")}
e5mean = {l: 100 * (mean("E5_policy", l) / mean("E5_policy", "default") - 1) for l in e5}
# MPKI -> IPC: least-squares slope of IPC change (%) vs extra MPKI over all TAGE runs, per trace
def slope(t):
    ref = [r for r in rows if r["exp"] == "E1" and r["label"] == "tage_nt4" and r["budget_kb"] == 16 and r["tr"] == t][0]
    pts = [(r["mpki"] - ref["mpki"], 100 * (r["ipc"] / ref["ipc"] - 1)) for r in rows if r["tr"] == t and r["predictor"] != "x"]
    sx = sum(x for x, _ in pts); sy = sum(y for _, y in pts); sxx = sum(x * x for x, _ in pts); sxy = sum(x * y for x, y in pts); n = len(pts)
    return (n * sxy - sx * sy) / (n * sxx - sx * sx) if n * sxx - sx * sx else 0
slopes = {t: slope(t) for t in TRACES}
worst_bimodal = max(TRACES, key=lambda t: E1("bimodal", 16, t))
nruns = sum(1 for r in rows if r["tr"] in ORDER)

if __name__ == "__main__":
    print("traces", TRACES, "sweep traces", XT, "runs", nruns)
    for k in ["mp16", "red_vs_gs", "ipc16", "ipc_gain", "beat64", "e2", "e3max", "e3min", "e4", "e5mean", "slopes"]:
        x = globals()[k]; print(k, {a: (round(b, 2) if isinstance(b, float) else b) for a, b in x.items()})
    print("geo/lin", round(geo, 2), round(lin, 2), "range vs gshare", round(min(red_vs_gs_all)), round(max(red_vs_gs_all)))
    print({l: {t: round(x, 1) for t, x in d.items()} for l, d in e5.items()})
