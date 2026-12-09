import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def load(path):
    rows = list(csv.DictReader(open(path)))
    return [r["corner"] for r in rows], rows

corners, ref = load("sta/ref_results/summary.csv")
_, mine = load("sta/my_results/summary.csv")

graphs = [
    ("worst_setup", "Worst setup slack (ns)", "step4_worst_setup.png"),
    ("worst_hold",  "Worst hold slack (ns)",  "step4_worst_hold.png"),
    ("wns",         "WNS (ns)",               "step4_wns.png"),
    ("tns",         "TNS (ns)",               "step4_tns.png"),
]
focus = corners.index("ff_100C_1v65")
x = list(range(len(corners)))

for key, ylabel, fname in graphs:
    r = [float(row[key]) for row in ref]
    m = [float(row[key]) for row in mine]
    plt.figure(figsize=(11, 5.5))
    plt.plot(x, r, "o-", label="Reference (10 ns, no uncertainty)")
    plt.plot(x, m, "s--", label="Mine (11.25 ns, setup 0.25, hold 0.05)")
    plt.axhline(0, color="k", linewidth=0.8)
    plt.axvline(focus, color="gray", linestyle=":", linewidth=1)
    plt.xticks(x, corners, rotation=60, ha="right")
    plt.ylabel(ylabel)
    plt.xlabel("PVT corner (table order)")
    plt.title(ylabel + " vs corner (dotted line: focus corner ff_100C_1v65)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig("images/" + fname, dpi=150)
    plt.close()
    print("wrote images/" + fname)
