import csv
def load(p): return {r["corner"]: r for r in csv.DictReader(open(p))}
ref = load("sta/ref_results/summary.csv")
mine = load("sta/my_results/summary.csv")
print("%-14s %11s %11s %8s | %12s %12s %10s" % ("corner","wns_ref","wns_new","d_wns","tns_ref","tns_new","d_tns"))
for c in ref:
    wr, wn = float(ref[c]["wns"]), float(mine[c]["wns"])
    tr, tn = float(ref[c]["tns"]), float(mine[c]["tns"])
    print("%-14s %11.4f %11.4f %8.4f | %12.4f %12.4f %10.4f" % (c, wr, wn, wn-wr, tr, tn, tn-tr))
