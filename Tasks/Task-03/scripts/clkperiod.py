import re
vcd = "output/pre_synth_sim/pre_synth_sim.vcd"
units = {"s":1e12,"ms":1e9,"us":1e6,"ns":1e3,"ps":1.0,"fs":1e-3}
txt = open(vcd).read()
head, body = txt.split("$enddefinitions", 1)
m = re.search(r"\$timescale\s+(\d+)\s*(\w+)", head)
scale = int(m.group(1)) * units[m.group(2)]
for cid in re.findall(r"\$var\s+\w+\s+1\s+(\S+)\s+CLK\b", head):
    t = 0
    prev = "0"
    rises = []
    for line in body.splitlines():
        line = line.strip()
        if line.startswith("#"):
            t = int(line[1:]) * scale
        elif line[1:] == cid:
            if line[0] == "1" and prev == "0":
                rises.append(t)
            prev = line[0]
    d = [(b - a) / 1000 for a, b in zip(rises, rises[1:])]
    if d:
        print(cid, len(rises), "rising edges: avg %.2f ns, min %.2f, max %.2f" % (sum(d)/len(d), min(d), max(d)))
