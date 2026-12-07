import sys, re

vcd = sys.argv[1] if len(sys.argv) > 1 else "output/pre_synth_sim/pre_synth_sim.vcd"
clk_ns = 25.0  # baseline CLK period measured earlier

ids = set(); scale = 1.0; unit = "ps"
units = {"s":1e12,"ms":1e9,"us":1e6,"ns":1e3,"ps":1.0,"fs":1e-3}
events = []; t = 0; in_defs = True; header = []

with open(vcd) as f:
    for line in f:
        line = line.strip()
        if in_defs:
            header.append(line)
            m = re.match(r"\$var\s+\w+\s+\d+\s+(\S+)\s+RV_TO_DAC\b", line)
            if m: ids.add(m.group(1))
            if line.startswith("$enddefinitions"):
                txt = " ".join(header)
                m = re.search(r"\$timescale\s+(\d+)\s*(\w+)", txt)
                if m: scale = int(m.group(1)) * units[m.group(2)]
                in_defs = False
            continue
        if line.startswith("#"):
            t = int(line[1:]) * scale  # in ps
        elif line.startswith("b"):
            val, ident = line.split()
            if ident in ids:
                events.append((t, int(val[1:].replace("x","0").replace("z","0"), 2)))

# keep only changes between 0x000 and 0x3FF
edges = []
prev = None
for tm, v in events:
    if v in (0, 0x3FF) and v != prev:
        edges.append((tm, v)); prev = v

rises = [tm for tm, v in edges if v == 0x3FF]
falls = [tm for tm, v in edges if v == 0]
print(f"Rising edges found: {len(rises)}, falling edges found: {len(falls)}")

periods = [b - a for a, b in zip(rises, rises[1:])]
highs = []; lows = []
for r in rises:
    nf = [x for x in falls if x > r]
    if nf: highs.append(nf[0] - r)
for fl in [x for x in falls if x > rises[0]]:
    nr = [x for x in rises if x > fl]
    if nr: lows.append(nr[0] - fl)

def avg(l): return sum(l)/len(l) if l else 0
for name, l in (("Period", periods), ("High", highs), ("Low", lows)):
    print(f"{name}: avg {avg(l)/1000:.2f} ns over {len(l)} samples "
          f"(min {min(l)/1000:.2f}, max {max(l)/1000:.2f}) = {avg(l)/1000/clk_ns:.1f} cycles")
if periods:
    p = avg(periods)
    print(f"Frequency: {1e12/p/1000:.3f} kHz")
    print(f"Duty cycle: {100*avg(highs)/p:.2f} %")
