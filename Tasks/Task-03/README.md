# BabySoC GLS + Multi-Corner STA (OpenSTA)

Gate-level simulation (GLS) and multi-corner static timing analysis of VSDBabySoC, running my own square-wave firmware.

## My unique parameters

| Parameter | Value |
|---|---|
| Clock period on `pll/CLK` | 11.25 ns |
| `set_clock_uncertainty -setup` | 0.25 ns |
| `set_clock_uncertainty -hold` | 0.05 ns |
| Focus corner | `ff_100C_1v65` |
| GLS checkpoint time | 14.57 us (14570 ns) |

## Status

| Stage | State |
|---|---|
| Step 1: GLS (Yosys + iverilog) | DONE |
| Step 2: Reference STA (period 10, no uncertainty, 13 corners) | TODO |
| Step 3: Hand predictions | TODO |
| Step 4: My STA + 4 graphs | TODO |
| Step 5: Deep dive at ff_100C_1v65 | TODO |
| Step 6: Temperature inversion answer | TODO |
| Conclusion | TODO |

## Repo layout (as in my clone)

```
VSDBabySoC/
├── code/                  older TL-Verilog variants (not used)
├── images/                screenshots and hand-drawn photos (to add)
├── output/
│   ├── compiled_tlv/      rvmyth.v generated from my modified firmware
│   ├── pre_synth_sim/     RTL simulation outputs (pre_synth_sim.vcd)
│   ├── post_synth_sim/    gate-level simulation outputs (post_synth_sim.vcd)
│   ├── vsdbabysoc.synth.v synthesized netlist
│   └── gls_compare.txt    output of scripts/compare_vcd.py
├── scripts/               compare_vcd.py (and later the STA / plotting scripts)
├── src/
│   ├── gls_model/         primitives.v, sky130_fd_sc_hd.v
│   ├── include/           sp_verilog.vh, sandpiper.vh
│   ├── lib/               avsdpll.lib, avsddac.lib, sky130 tt_025C_1v80 lib
│   ├── module/            vsdbabysoc.v, avsdpll.v, avsddac.v, clk_gate.v, testbench.v, analog_stubs.v
│   └── sdc/               SDC files (to add)
```

## Tools

- Yosys 0.7 (very old, see the PLL/DAC stub note below)
- Icarus Verilog 10.3
- GTKWave
- OpenSTA (to be filled in at Step 2)

---

# Step 1: GLS

Goal: show that the Yosys-synthesized netlist behaves like the RTL at the 14.57 us checkpoint, and explain the differences at the start of the run.

## 1.1 Pre-synthesis (RTL) simulation

The testbench picks its files with `` `ifdef PRE_SYNTH_SIM `` and includes `rvmyth.v` by name, so the folder holding the compiled firmware (`output/compiled_tlv`) is added with `-I`.

```bash
cd ~/VSDBabySoC
mkdir -p output/pre_synth_sim
iverilog -o output/pre_synth_sim/pre_synth_sim.out -DPRE_SYNTH_SIM \
  -I src/include -I src/module -I output/compiled_tlv src/module/testbench.v
cd output/pre_synth_sim
./pre_synth_sim.out          # writes pre_synth_sim.vcd here
```

Simulation length: 80 us. Testbench timescale is `1ns/1ps`, so the checkpoint is 14570 ns.

My firmware alternates between two DAC codes, so `OUT` is a two-level square wave instead of the staircase of the original program.

## 1.2 Synthesis with Yosys (tt_025C_1v80)

### PLL/DAC blackbox stubs

`avsdpll` and `avsddac` are analog macros and must not be synthesized. Normally they would be read with `read_liberty -lib`, but Yosys 0.7 fails to parse the bus pins (`pin (D[0])`) in `avsddac.lib` (syntax error at line 61). The workaround is a hand-written blackbox stub with the same port names and widths as the real models. `real` types are dropped because Yosys cannot handle them.

`src/module/analog_stubs.v`:
```verilog
(* blackbox *)
module avsddac (
    output       OUT,
    input  [9:0] D,
    input        VREFH,
    input        VREFL
);
endmodule

(* blackbox *)
module avsdpll (
    output CLK,
    input  VCO_IN,
    input  ENb_CP,
    input  ENb_VCO,
    input  REF
);
endmodule
```
The real `avsddac.v` / `avsdpll.v` are used only in simulation, never read by Yosys.

### Yosys script (`synth.ys`)

`vsdbabysoc.v` does not include `rvmyth.v` or `clk_gate.v`, so both are read explicitly.

```tcl
read_liberty -lib ./src/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_verilog ./src/module/analog_stubs.v
read_verilog -I src/include -I src/module -I output/compiled_tlv ./src/module/vsdbabysoc.v
read_verilog -I src/include -I output/compiled_tlv ./output/compiled_tlv/rvmyth.v
read_verilog -I src/include ./src/module/clk_gate.v
synth -top vsdbabysoc
dfflibmap -liberty ./src/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
opt
abc -liberty ./src/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
flatten
setundef -zero
clean -purge
rename -enumerate
tee -o ./output/synth_stat.rpt stat
write_verilog -noattr ./output/vsdbabysoc.synth.v
```

### Synthesis observations

- After `synth`, `stat` showed `avsddac` x1 and `avsdpll` x1 untouched as blackboxes, and `rvmyth` as real logic (1662 `$_DFF_P_`, 3166 `$_MUX_`, about 6900 cells in total).
- `clk_gate` synthesizes to 0 cells: in this repo it is a pass-through (`assign gated_clk = free_clk;`), so there is no real clock gating and the clock reaches all flops through plain wires.
- The netlist has one instance each of `avsddac` and `avsdpll` (`grep -n "avsddac\|avsdpll" output/vsdbabysoc.synth.v`).
- Many `OPT_CLEAN` "removing unused cell" lines are normal cleanup, not errors.

## 1.3 Post-synthesis (gate-level) simulation

The testbench includes `vsdbabysoc.synth.v`, `avsddac.v`, `avsdpll.v`, `primitives.v` and `sky130_fd_sc_hd.v` under `` `elsif POST_SYNTH_SIM ``, so every folder that holds one of them is added with `-I`.

### Fix 1: invalid line in the sky130 cell model

`iverilog` stopped with a syntax error at `src/gls_model/sky130_fd_sc_hd.v:67667`. The line was `wire 1 ;`, which is not valid Verilog (a signal cannot be named `1`). The code only uses `1` as a number (`VPWR === 1`), so the declaration is unused and was deleted:

```bash
cp src/gls_model/sky130_fd_sc_hd.v src/gls_model/sky130_fd_sc_hd.v.bak
sed -i '/^ *wire 1 *;/d' src/gls_model/sky130_fd_sc_hd.v
```

### Fix 2: `RV_TO_DAC` stuck at `x`

With the full cell models, `RV_TO_DAC` stayed `x` for the whole run, although `CLK` toggled and `reset` pulsed. `-gno-specify` alone did not fix it. Compiling the cell models in their functional mode did:

```bash
cd ~/VSDBabySoC
mkdir -p output/post_synth_sim
iverilog -o output/post_synth_sim/post_synth_sim.out -DPOST_SYNTH_SIM \
  -DFUNCTIONAL -DUNIT_DELAY=#0 \
  -I src/include -I src/module -I output -I src/gls_model \
  src/module/testbench.v
cd output/post_synth_sim
./post_synth_sim.out         # writes post_synth_sim.vcd here
```

This is therefore a functional, zero-delay GLS. Real timing is checked by STA in the later steps.

## 1.4 Result: RTL vs gate level at 14.57 us

Read in GTKWave and confirmed with `scripts/compare_vcd.py`:

| Signal | Pre-synth @ 14570 ns | Post-synth @ 14570 ns |
|---|---|---|
| `RV_TO_DAC` | `3ff` (1111111111) | `3ff` (1111111111) |
| `OUT` | high level | high level |

Whole-run comparison (script output, `output/gls_compare.txt`):
- `RV_TO_DAC`: 18 changes after start-up in both runs, all match in time and value.
- `OUT`: 18 changes in both runs, all match in time and value.

Snapshots (to add): `images/gls_pre_synth_14570.png`, `images/gls_post_synth_14570.png`

![RTL waveform at 14.57 us](images/gls_pre_synth_14570.png)
![Gate-level waveform at 14.57 us](images/gls_post_synth_14570.png)

### Comparison script

`scripts/compare_vcd.py` parses both VCD files, finds the top-level `RV_TO_DAC` and `OUT`, prints their value at the checkpoint and when `RV_TO_DAC` first becomes defined, and compares every later change in time and value (1 ps tolerance).

```bash
python3 scripts/compare_vcd.py output/pre_synth_sim/pre_synth_sim.vcd \
  output/post_synth_sim/post_synth_sim.vcd 14570 | tee output/gls_compare.txt
```

## 1.5 Differences at the start of the run

- `RV_TO_DAC` is `x` at the start and becomes defined at 162500 ps (162.5 ns) in **both** the RTL and the gate-level run. The `x` is not caused by synthesis: the core's registers have no defined value until reset has been clocked through the core.
- `OUT` is a `real` signal. VCD real values have no `x` state, so the script reports it as defined from 0 ps. That says nothing about the DAC being valid at time 0.
- Edges match exactly because this is a zero-delay functional GLS. Back-annotated gate delays would shift them.

---

# Step 2: Reference STA (period 10 ns, no uncertainty, no I/O delays)

TODO. Fill in: OpenSTA install and version, location of the 13 corner `.lib` files, the reference SDC, the Day 19 loop script, and the per-corner table (worst setup slack, worst hold slack, WNS, TNS).

# Step 3: Hand predictions (setup/hold at ff_100C_1v65)

TODO. Photo of the hand-written equations and the sketch of the setup-slack-vs-corner graph: `images/step3_prediction.jpg`

# Step 4: My STA and graphs

TODO. SDC with period 11.25 ns, setup uncertainty 0.25 ns, hold uncertainty 0.05 ns. Plot script and the 4 graphs (worst setup slack, worst hold slack, WNS, TNS vs corner, reference and mine on each graph).

# Step 5: Deep dive at ff_100C_1v65

TODO. `report_checks -path_delay max` and `-path_delay min` with `-fields {slew cap input_pins fanout}`, report snapshots, and photos of the hand-drawn worst setup path and worst hold path.

# Step 6: Temperature inversion (ss_100C_1v60 vs ss_n40C_1v28)

TODO. Answer with the numbers from my graph, and a photo of the hand-written answer.

---

# Hand-drawn material (compulsory)

- [ ] Block diagram of the GLS + STA flow: `images/flow_diagram.jpg`
- [ ] Step 3 predictions: `images/step3_prediction.jpg`
- [ ] Step 5 path drawings: `images/step5_paths.jpg`
- [ ] Step 6 answer: `images/step6_answer.jpg`

# Conclusion (3 to 5 lines)

TODO after Step 4: prediction vs result, and why they differ.
