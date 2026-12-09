import csv
def load(p): return {r["corner"]: r for r in csv.DictReader(open(p))}
ref = load("sta/ref_results/summary.csv")
mine = load("sta/my_results/summary.csv")
print("%-14s %10s %10s %8s | %9s %9s %8s" % ("corner","setup_ref","setup_new","d_setup","hold_ref","hold_new","d_hold"))
for c in ref:
    sr, sn = float(ref[c]["worst_setup"]), float(mine[c]["worst_setup"])
    hr, hn = float(ref[c]["worst_hold"]),  float(mine[c]["worst_hold"])
    print("%-14s %10.4f %10.4f %8.4f | %9.4f %9.4f %8.4f" % (c, sr, sn, sn-sr, hr, hn, hn-hr))
print()
c = "ff_100C_1v65"
print("Focus corner:", c)
print("  predicted setup 4.8820, measured %s" % mine[c]["worst_setup"])
print("  predicted hold  0.1991, measured %s" % mine[c]["worst_hold"])
