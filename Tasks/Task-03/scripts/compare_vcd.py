import sys, re

def load(path, names):
    """Return {name: [(time_ps, value_str), ...]} for signals whose
    hierarchical name ends with one of `names`."""
    ids, scope, tscale = {}, [], 1.0
    units = {"s": 1e12, "ms": 1e9, "us": 1e6, "ns": 1e3, "ps": 1.0, "fs": 1e-3}
    data, t = {}, 0.0
    with open(path) as f:
        text = f.read().split("\n")
    i = 0
    while i < len(text):
        line = text[i].strip()
        if line.startswith("$timescale"):
            s = line
            while "$end" not in s:
                i += 1; s += " " + text[i]
            m = re.search(r"(\d+)\s*(s|ms|us|ns|ps|fs)", s)
            tscale = int(m.group(1)) * units[m.group(2)]
        elif line.startswith("$scope"):
            scope.append(line.split()[2])
        elif line.startswith("$upscope"):
            scope.pop()
        elif line.startswith("$var"):
            p = line.split()
            full = ".".join(scope + [p[4]])
            for n in names:
                if full.endswith("." + n) or full == n:
                    ids.setdefault(p[3], []).append(full)
                    data.setdefault(full, [])
        elif line.startswith("#"):
            t = int(line[1:]) * tscale
        elif line and line[0] in "brBR":
            val, ident = line[1:].split()
            for full in ids.get(ident, []):
                data[full].append((t, val.lower()))
        elif line and line[0] in "01xXzZ" and len(line) > 1:
            for full in ids.get(line[1:], []):
                data[full].append((t, line[0].lower()))
        i += 1
    return data

def pick(data, name):
    c = sorted([k for k in data if k.endswith("." + name) or k == name], key=len)
    return c[0], data[c[0]]

def at(changes, t):
    v = None
    for ct, cv in changes:
        if ct <= t: v = cv
        else: break
    return v

def first_defined(changes):
    for ct, cv in changes:
        if "x" not in cv and "z" not in cv:
            return ct
    return None

if __name__ == "__main__":
    pre, post, check_ns = sys.argv[1], sys.argv[2], float(sys.argv[3])
    chk = check_ns * 1000.0  # ps
    runs = {}
    for tag, path in (("PRE", pre), ("POST", post)):
        d = load(path, ["RV_TO_DAC", "OUT"])
        runs[tag] = {n: pick(d, n) for n in ("RV_TO_DAC", "OUT")}
        for n in ("RV_TO_DAC", "OUT"):
            full, ch = runs[tag][n]
            print(f"{tag} {n:10s} ({full}): value at {check_ns} ns = {at(ch, chk)}, "
                  f"first defined at {first_defined(ch)} ps, {len(ch)} changes")
    for n in ("RV_TO_DAC", "OUT"):
        a = runs["PRE"][n][1]; b = runs["POST"][n][1]
        start = max(first_defined(a) or 0, first_defined(b) or 0)
        a = [(t, v) for t, v in a if t >= start]
        b = [(t, v) for t, v in b if t >= start]
        print(f"\n{n}: {len(a)} PRE vs {len(b)} POST changes after {start} ps")
        for k in range(min(len(a), len(b))):
            if a[k][1] != b[k][1] or abs(a[k][0] - b[k][0]) > 1:
                print(f"  first mismatch at index {k}: PRE {a[k]} vs POST {b[k]}")
                break
        else:
            print("  all common edges match in time and value")
