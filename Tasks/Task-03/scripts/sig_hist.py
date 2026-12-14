import re, sys
path, lo, hi = sys.argv[1], float(sys.argv[2]) * 1000, float(sys.argv[3]) * 1000
pats = sys.argv[4:]
units = {"s": 1e12, "ms": 1e9, "us": 1e6, "ns": 1e3, "ps": 1.0, "fs": 1e-3}
ids, scope, tscale, t = {}, [], 1.0, 0.0
before, inwin = {}, {}
lines = open(path).read().split("\n")
i = 0
while i < len(lines):
    l = lines[i].strip()
    if l.startswith("$timescale"):
        s = l
        while "$end" not in s:
            i += 1; s += " " + lines[i]
        m = re.search(r"(\d+)\s*(s|ms|us|ns|ps|fs)", s)
        tscale = int(m.group(1)) * units[m.group(2)]
    elif l.startswith("$scope"):
        scope.append(l.split()[2])
    elif l.startswith("$upscope"):
        scope.pop()
    elif l.startswith("$var"):
        p = l.split()
        ids.setdefault(p[3], []).append(".".join(scope + [p[4]]))
    elif l.startswith("#"):
        t = int(l[1:]) * tscale
    else:
        if l and l[0] in "bB":
            v, ident = l[1:].split(); v = v.lower()
        elif l and l[0] in "01xXzZ" and len(l) > 1:
            v, ident = l[0].lower(), l[1:]
        else:
            i += 1; continue
        if t < lo: before[ident] = v
        elif t <= hi: inwin.setdefault(ident, []).append((t, v))
    i += 1
names = {}
for ident, ns in ids.items():
    for n in ns:
        if "core." in n and any(p in n for p in pats): names[n] = ident
for n in sorted(names):
    ident = names[n]
    ch = inwin.get(ident, [])
    print("%-38s before:%-9s %s" % (n.split("core.")[-1], before.get(ident, "-")[:9],
          " ".join("%.1f=%s" % (t / 1000, v[:9]) for t, v in ch[:6])))
