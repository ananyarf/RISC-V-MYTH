import re, sys
path = sys.argv[1]; lo = float(sys.argv[2]) * 1000; hi = float(sys.argv[3]) * 1000
units = {"s": 1e12, "ms": 1e9, "us": 1e6, "ns": 1e3, "ps": 1.0, "fs": 1e-3}
ids, scope, tscale, t, last, events = {}, [], 1.0, 0.0, {}, []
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
        prev = last.get(ident)
        if prev is not None and "x" not in prev and "x" in v and lo <= t <= hi:
            events.append((t, ids.get(ident, [ident])[0], prev, v))
        last[ident] = v
    i += 1
events.sort()
for t, n, pv, v in events[:40]:
    print("%9.1f ns  %-60s %s -> %s" % (t / 1000, n, pv[:12], v[:12]))
print(len(events), "defined->x transitions in the window")
