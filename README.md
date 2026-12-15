# VSDBabySoC: Gate-Level Simulation and Multi-Corner Static Timing Analysis

## 1. Overview

This repository documents a gate-level simulation (GLS) and a multi-corner static timing analysis (STA) of the VSDBabySoC design (RISC-V core `rvmyth`, PLL model `avsdpll`, DAC model `avsddac`), running my own square-wave firmware. The design is synthesized with Yosys using the sky130 `tt_025C_1v80` library, simulated before and after synthesis, and then timed with OpenSTA at all 13 sky130 PVT corners, first with a reference constraint set and then with my own clock period and uncertainties. The setup and hold slack at the focus corner were predicted by hand before the second STA run and compared with the measured values.

### Design under test (scope of the results)

The GLS and the STA were run on **my own square-wave firmware from Task 02**, not on the original BabySoC program (which writes a changing value to the DAC and produces a staircase on `OUT`). The firmware is compiled into the instruction memory of `rvmyth`, so it is part of the synthesized netlist. Consequently the checkpoint values (`RV_TO_DAC` = `3ff`, `OUT` at its high level at 14.57 us) and all slack, WNS and TNS values in this report belong to this firmware and this netlist. They are not comparable with results obtained with the original program, with another firmware, or with a different SandPiper version (Section 9).

### Assigned parameters

| Parameter | Value |
|---|---|
| Clock period on `pll/CLK` | 11.25 ns |
| `set_clock_uncertainty -setup` | 0.25 ns |
| `set_clock_uncertainty -hold` | 0.05 ns |
| Focus corner | `ff_100C_1v65` |
| GLS checkpoint time | 14.57 us (14570 ns) |

### Contents

| Section | Topic |
|---|---|
| 2 | Summary of results |
| 3 | Flow diagram (hand-drawn) |
| 4 | Environment and repository structure |
| 5 | Reproducing the flow |
| Step 1 | GLS: Yosys synthesis, pre- and post-synthesis simulation |
| Step 2 | Reference STA (10 ns, 13 corners) |
| Step 3 | Hand predictions at the focus corner |
| Step 4 | STA with my parameters and the four graphs |
| Step 5 | Deep dive at the focus corner |
| Step 6 | Temperature inversion |
| 6 | Conclusion |
| 7 | Notes, deviations and limitations |
| 8 | Hand-drawn material and references |
| 9 | Generator version and comparison with the original BabySoC program |

## 2. Summary of results

| Step | Result |
|---|---|
| 1. GLS | At 14570 ns, `RV_TO_DAC` = `3ff` and `OUT` is at its high level in both the RTL and the gate-level simulation. All later changes of both signals match in time and value. In both runs `RV_TO_DAC` is `x` until 162.5 ns, because the core's registers are undefined until reset has been clocked through. |
| 2. Reference STA (10 ns, no uncertainty) | Setup fails in the seven `ss_*` corners and passes in `tt` and the five `ff_*` corners. Hold passes in all 13 corners. Worst setup slack -43.5770 ns at `ss_n40C_1v28`. At the focus corner: setup +3.8820 ns, hold +0.2491 ns. |
| 3. Prediction | At `ff_100C_1v65`: setup slack 4.8820 ns and hold slack 0.1991 ns (setup +1.00 ns, hold -0.05 ns relative to the reference). |
| 4. My STA (11.25 ns, 0.25 / 0.05 ns) | Measured 4.8820 ns setup and 0.1991 ns hold at the focus corner, identical to the prediction. Worst setup slack changed by exactly +1.0000 ns and worst hold slack by exactly -0.0500 ns at all 13 corners. WNS improved by 1.0 ns at the failing corners. TNS improved by 570.9 to 985.6 ns depending on the corner. |
| 5. Deep dive | The worst paths are the same as in the reference run. The setup path is dominated by `nor2_1` (fanout 132) and `nand3_1` (fanout 59), about 86% of the data arrival. The hold path is a flop-to-flop connection with no logic. |
| 6. Temperature inversion | `ss_n40C_1v28` (-42.5770 ns) is worse than `ss_100C_1v60` (-4.1054 ns). At equal voltage the -40 C corner has the lower setup slack, which is temperature inversion. |

## 3. Flow diagram

![Hand-drawn flow diagram of the GLS and STA flow](images/flow_diagram.jpeg)
*Hand-drawn block diagram of the complete flow. GLS half: RTL sources (`vsdbabysoc.v`, `rvmyth.v` with my firmware, `clk_gate.v`) are simulated with iverilog (`-DPRE_SYNTH_SIM`) to give the RTL waveform, and synthesized with Yosys (sky130 tt library, PLL and DAC as blackboxes) into `vsdbabysoc.synth.v`, which is simulated with iverilog (`-DPOST_SYNTH_SIM`, sky130 cell models, PLL and DAC models) to give the gate-level waveform; both waveforms are compared in GTKWave at 14.57 us. STA half: the netlist, the 13 corner libraries and the SDC (reference 10 ns, then mine at 11.25 ns) feed OpenSTA, which is run once per corner; its outputs are worst setup slack, worst hold slack, WNS and TNS per corner, the four graphs and the path reports.*

## 4. Environment and repository structure

| Tool | Version |
|---|---|
| Operating system | Ubuntu 18.04 (VirtualBox VM) |
| Yosys | 0.7 |
| Icarus Verilog | 10.3 |
| GTKWave | as installed on the VM |
| OpenSTA | 3.2.0, built from source (g++-12, CUDD 3.0.0, CMake 3.28.3, Bison 3.8.2) |
| SandPiper (TL-Verilog compiler) | 1.14-2022/10/10 produced the `rvmyth.v` used in Steps 1 to 6 |
| Python | 3 with matplotlib (plots and comparison scripts) |

```
.
├── README.md
├── images/                screenshots, graphs and hand-drawn photos
├── docs/                  saved text evidence (sta version, library listing, summaries)
├── scripts/
│   ├── synth.ys           Yosys synthesis script
│   ├── compare_vcd.py     RTL vs gate-level waveform comparison
│   ├── compare_sta.py     reference vs my setup/hold comparison
│   ├── compare_wns_tns.py reference vs my WNS/TNS comparison
│   ├── plot_sta.py        the four Step 4 graphs
│   └── run_variant.sh     full flow for one compiled rvmyth.v (Section 9)
├── src/
│   ├── include/           sp_verilog.vh, sandpiper.vh
│   └── module/            vsdbabysoc.v, avsdpll.v, avsddac.v, clk_gate.v, testbench.v,
│                          analog_stubs.v, rvmyth.tlv (my firmware)
├── output/
│   ├── compiled_tlv/      rvmyth.v generated from my firmware
│   ├── vsdbabysoc.synth.v synthesized netlist (STA input)
│   ├── synth_stat.rpt     Yosys statistics
│   └── gls_compare.txt    output of scripts/compare_vcd.py
└── sta/
    ├── libs/              cleaned avsdpll.lib and avsddac.lib (corner libraries are downloaded, see Step 2)
    ├── sdc/               ref_period10.sdc, my_period11p25.sdc
    ├── scripts/           run_corner.tcl, run_all.sh, collect.sh, corners.txt, step5_deepdive.tcl
    ├── ref_results/       reference STA reports, logs and summary.csv
    └── my_results/        my STA reports, logs, summary.csv and comparisons
```

The waveform files (`*.vcd`) and the 13 corner libraries (about 12.8 MB each) are not stored in the repository.

## 5. Reproducing the flow

Run all commands from the repository root. The detailed explanation of each stage is in the step sections below.

```bash
# Step 1: pre-synthesis simulation, synthesis, post-synthesis simulation, comparison
mkdir -p output/pre_synth_sim output/post_synth_sim
iverilog -o output/pre_synth_sim/pre_synth_sim.out -DPRE_SYNTH_SIM \
  -I src/include -I src/module -I output/compiled_tlv src/module/testbench.v
(cd output/pre_synth_sim && ./pre_synth_sim.out)

yosys -s scripts/synth.ys

iverilog -o output/post_synth_sim/post_synth_sim.out -DPOST_SYNTH_SIM -DFUNCTIONAL -DUNIT_DELAY=#0 \
  -I src/include -I src/module -I output -I src/gls_model src/module/testbench.v
(cd output/post_synth_sim && ./post_synth_sim.out)

python3 scripts/compare_vcd.py output/pre_synth_sim/pre_synth_sim.vcd \
  output/post_synth_sim/post_synth_sim.vcd 14570

# Steps 2 and 4: STA at 13 corners (corner libraries must be downloaded first, see Step 2)
./sta/scripts/run_all.sh sta/sdc/ref_period10.sdc   sta/ref_results
./sta/scripts/run_all.sh sta/sdc/my_period11p25.sdc sta/my_results
./sta/scripts/collect.sh sta/ref_results > sta/ref_results/summary.csv
./sta/scripts/collect.sh sta/my_results  > sta/my_results/summary.csv

# Step 4: comparisons and graphs
python3 scripts/compare_sta.py
python3 scripts/compare_wns_tns.py
python3 scripts/plot_sta.py

# Step 5: deep dive at ff_100C_1v65
sta -no_splash -exit sta/scripts/step5_deepdive.tcl
```

`output/compiled_tlv/rvmyth.v` in this repository is the SandPiper 1.14 compile of my firmware, which the results depend on (Section 9). Recompiling `rvmyth.tlv` with a different SandPiper version changes the results.

The Step 1 simulation also needs the sky130 cell models in `src/gls_model/` from the original VSDBabySoC repository (with the one-line patch described in Step 1).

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

### Yosys script (`scripts/synth.ys`)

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

![Yosys stat after synth](images/yosys_stat.png)
*What it shows: the design hierarchy from `stat` after `synth`: `vsdbabysoc` containing one `rvmyth` (with 7 `clk_gate` instances) and one each of `avsddac` and `avsdpll` left as untouched blackboxes.*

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

![RTL waveform at 14.57 us](images/gls_pre_synth_14570.png)
*What it shows: GTKWave, pre-synthesis (RTL) run, marker at 14570 ns: `RV_TO_DAC` = 3ff and `OUT` at its high level.*

![Gate-level waveform at 14.57 us](images/gls_post_synth_14570.png)
*What it shows: GTKWave, post-synthesis (gate-level) run, marker at 14570 ns: `RV_TO_DAC` = 3ff and `OUT` at its high level, the same as the RTL run.*

### Comparison script

`scripts/compare_vcd.py` parses both VCD files, finds the top-level `RV_TO_DAC` and `OUT`, prints their value at the checkpoint and when `RV_TO_DAC` first becomes defined, and compares every later change in time and value (1 ps tolerance).

```bash
python3 scripts/compare_vcd.py output/pre_synth_sim/pre_synth_sim.vcd \
  output/post_synth_sim/post_synth_sim.vcd 14570 | tee output/gls_compare.txt
```

![Output of compare_vcd.py](images/gls_compare_output.png)
*What it shows: the terminal output of `compare_vcd.py`: values at 14570 ns in both runs, the time each run first becomes defined (162500 ps), and "all common edges match in time and value" for both signals.*

## 1.5 Differences at the start of the run

- `RV_TO_DAC` is `x` at the start of **both** simulations and becomes defined at 162500 ps (162.5 ns) in both (`compare_vcd.py` reports the same first-defined time for the RTL and the gate-level run). There is therefore **no difference between the RTL and the gate-level run at the start**, and the `x` is expected in both waveforms. It is not caused by synthesis: the core's registers have no defined value until reset has been clocked through the core.
- `OUT` is a `real` signal. VCD real values have no `x` state, so the script reports it as defined from 0 ps. That says nothing about the DAC being valid at time 0.
- Edges match exactly because this is a zero-delay functional GLS. Back-annotated gate delays would shift them.

![Pre-synth start of run](images/gls_pre_synth_start_x.png)
*What it shows: the first ~200 ns of the RTL run: `RV_TO_DAC` is `x` until reset has been clocked through the core (about 162.5 ns).*

![Post-synth start of run](images/gls_post_synth_start_x.png)
*What it shows: the first ~200 ns of the gate-level run: `RV_TO_DAC` is `x` until about 162.5 ns, the same as in the RTL run, so the start-up `x` is not caused by synthesis.*

---

# Step 2: Reference STA (period 10 ns, no uncertainty, no I/O delays)

Goal: run OpenSTA on the synthesized VSDBabySoC netlist at all 13 PVT corners with a plain reference SDC, and record worst setup slack, worst hold slack, WNS and TNS per corner. These numbers are the baseline for the Step 3 predictions and the Step 4 comparison.

## 2.1 Tool: OpenSTA 3.2.0

Built from source on Ubuntu 18.04 (system GCC 7, so OpenSTA was built explicitly with g++-12; CUDD 3.0.0, CMake 3.28.3, Bison 3.8.2). Check with `sta -version`.

![OpenSTA version](images/sta_version.png)
*What it shows: `which sta` and `sta -version` confirming OpenSTA 3.2.0 is installed and on the PATH.*

## 2.2 Liberty files (13 corners)

The 13 corner libraries are the ones listed in the Day 19 reference. The `google/skywater-pdk-libs-sky130_fd_sc_hd` repo only ships `.lib.json` files, which OpenSTA cannot read, so the `.lib` files were downloaded from the efabless fork (`master` branch, `timing/` folder). Each file is about 12.8 MB, so `sta/libs/*.lib` is git-ignored.

```bash
mkdir -p sta/libs && cd sta/libs
BASE=https://raw.githubusercontent.com/efabless/skywater-pdk-libs-sky130_fd_sc_hd/master/timing
for c in tt_025C_1v80 ff_100C_1v65 ff_100C_1v95 ff_n40C_1v56 ff_n40C_1v65 \
         ff_n40C_1v76 ss_100C_1v40 ss_100C_1v60 ss_n40C_1v28 ss_n40C_1v35 \
         ss_n40C_1v40 ss_n40C_1v44 ss_n40C_1v76; do
  wget -nc $BASE/sky130_fd_sc_hd__$c.lib
done
```

![Liberty files](images/sta_libs_listing.png)
*What it shows: `ls -l sta/libs` listing the 13 corner libraries (about 12.8 MB each) and the cleaned `avsdpll.lib` and `avsddac.lib`.*

### Difference between the synthesis tt lib and the STA tt lib

The tt library used for Yosys (`src/lib/sky130_fd_sc_hd__tt_025C_1v80.lib`) is not byte-identical to the downloaded one (`sta/libs/...`). Both have the same 428 cells. The differences found with `diff`:
- The downloaded file defines `wire_load("Small"/"Medium"/"Large")` tables and sets `default_wire_load : "Small"` (mode `top`). The `src/lib` file has no wire-load model.
- `default_fanout_load` is 0 in `src/lib` and 1 in the downloaded file.
- About 850 `related_bias_pin` / `pg_type` lines changed on each side (looks like formatting).

All 13 downloaded files have `default_wire_load : "Small"` (checked with `grep -H "default_wire_load " sta/libs/*.lib`). STA uses the `sta/libs` files for all 13 corners, including tt, so the sweep is consistent. The netlist was synthesized with the `src/lib` tt file; STA only needs the cells to exist in each lib.

### PLL and DAC liberty files

`avsdpll.lib` and `avsddac.lib` contain `//` comment lines (disabled pins). OpenSTA's Liberty parser rejected the first one (`Error: ... avsdpll.lib line 54, syntax error`). STA therefore uses copies in `sta/libs/` with the whole-line `//` comments removed; the originals in `src/lib` are untouched and no model data was changed.

```bash
cp src/lib/avsdpll.lib sta/libs/avsdpll.lib
cp src/lib/avsddac.lib sta/libs/avsddac.lib
sed -i '/^[[:space:]]*\/\//d' sta/libs/avsdpll.lib sta/libs/avsddac.lib
```

## 2.3 Reference SDC

`sta/sdc/ref_period10.sdc`:
```tcl
set_units -time ns
create_clock -name clk -period 10 [get_pins pll/CLK]
```
No clock uncertainty and no input or output delays. The clock is ideal.

![Reference SDC](images/sta_ref_sdc.png)
*What it shows: the reference SDC: a 10 ns clock on `pll/CLK` and nothing else.*

## 2.4 Scripts

Each corner runs in its own `sta` process, so every run starts from a clean state. Run everything from the repo root.

`sta/scripts/run_corner.tcl`:
```tcl
set corner $::env(CORNER)
set sdc    $::env(SDC)
set out    $::env(OUTDIR)

read_liberty ./sta/libs/sky130_fd_sc_hd__${corner}.lib
read_liberty ./sta/libs/avsdpll.lib
read_liberty ./sta/libs/avsddac.lib
read_verilog ./output/vsdbabysoc.synth.v
link_design vsdbabysoc
read_sdc $sdc

check_setup -verbose > $out/${corner}_check_setup.txt
report_checks -path_delay min_max -fields {slew cap input_pins fanout} -digits 4 > $out/${corner}_paths.txt
report_worst_slack -max -digits 4 > $out/${corner}_worst_setup.txt
report_worst_slack -min -digits 4 > $out/${corner}_worst_hold.txt
report_wns -digits 4 > $out/${corner}_wns.txt
report_tns -digits 4 > $out/${corner}_tns.txt
```

`sta/scripts/corners.txt`: one corner name per line (the 13 names listed above).

`sta/scripts/run_all.sh`:
```bash
#!/bin/bash
# usage: run_all.sh <sdc file> <output dir>   (run from the repo root)
SDC=$1; OUT=$2
mkdir -p "$OUT"
while read c; do
  echo "== $c"
  CORNER=$c SDC=$SDC OUTDIR=$OUT sta -no_splash -exit sta/scripts/run_corner.tcl > "$OUT/log_$c.txt" 2>&1
done < sta/scripts/corners.txt
```

`sta/scripts/collect.sh`:
```bash
#!/bin/bash
# usage: collect.sh <results dir>  -> CSV on stdout
D=$1
echo "corner,worst_setup,worst_hold,wns,tns"
while read c; do
  s=$(tail -n 1 $D/${c}_worst_setup.txt | awk '{print $NF}')
  h=$(tail -n 1 $D/${c}_worst_hold.txt  | awk '{print $NF}')
  w=$(tail -n 1 $D/${c}_wns.txt         | awk '{print $NF}')
  t=$(tail -n 1 $D/${c}_tns.txt         | awk '{print $NF}')
  echo "$c,$s,$h,$w,$t"
done < sta/scripts/corners.txt
```

Run:
```bash
./sta/scripts/run_all.sh sta/sdc/ref_period10.sdc sta/ref_results
./sta/scripts/collect.sh sta/ref_results | tee sta/ref_results/summary.csv
```

## 2.5 Warnings from `check_setup`

The reference SDC has no I/O constraints, so OpenSTA reports (same in every corner):
- 6 input ports missing `set_input_delay`: `ENb_CP`, `ENb_VCO`, `REF`, `VCO_IN`, `VREFH`, `reset`
- 1 output port missing `set_output_delay`: `OUT`
- 2 unconstrained endpoints: `OUT` and `_9725_/D`

Only flop-to-flop paths on `clk` are timed.

![check_setup warnings](images/sta_ref_checksetup.png)
*What it shows: the `check_setup -verbose` output for the reference run: the six inputs without input delay, `OUT` without output delay, and the two unconstrained endpoints.*

## 2.6 Reference results (period 10 ns)

| Corner | Worst setup slack (ns) | Worst hold slack (ns) | WNS (ns) | TNS (ns) |
|---|---|---|---|---|
| tt_025C_1v80 | 2.1330 | 0.3096 | 0.0000 | 0.0000 |
| **ff_100C_1v65 (focus)** | **3.8820** | **0.2491** | **0.0000** | **0.0000** |
| ff_100C_1v95 | 4.8040 | 0.1960 | 0.0000 | 0.0000 |
| ff_n40C_1v56 | 1.6943 | 0.2915 | 0.0000 | 0.0000 |
| ff_n40C_1v65 | 2.8740 | 0.2551 | 0.0000 | 0.0000 |
| ff_n40C_1v76 | 3.9343 | 0.2243 | 0.0000 | 0.0000 |
| ss_100C_1v40 | -11.9939 | 0.9053 | -11.9939 | -7974.0386 |
| ss_100C_1v60 | -5.1054 | 0.6420 | -5.1054 | -2600.7454 |
| ss_n40C_1v28 | -43.5770 | 1.8296 | -43.5770 | -36780.2148 |
| ss_n40C_1v35 | -29.9485 | 1.3475 | -29.9485 | -22907.0684 |
| ss_n40C_1v40 | -23.0861 | 1.1249 | -23.0861 | -16870.6113 |
| ss_n40C_1v44 | -18.4640 | 0.9909 | -18.4640 | -13463.3945 |
| ss_n40C_1v76 | -3.5460 | 0.5038 | -3.5460 | -1170.8998 |

Raw data: `sta/ref_results/summary.csv`

WNS and TNS are zero at `tt` and the `ff` corners because the worst setup slack is positive there (no violating endpoint); the explanation is given in Section 4.4.

![Reference STA summary](images/sta_ref_summary_csv.png)
*What it shows: the collected reference table (worst setup, worst hold, WNS, TNS) for all 13 corners at 10 ns.*

### Observations

- Setup fails in the 7 `ss_*` corners and passes in `tt` and all 5 `ff_*` corners. Hold passes in all 13 corners.
- Worst setup slack: -43.5770 ns at ss_n40C_1v28. Smallest hold slack: +0.1960 ns at ff_100C_1v95.
- The reference setup slack at tt (+2.1330 ns) belongs to my netlist, which contains my firmware compiled with SandPiper 1.14. Section 9 shows that a netlist generated by SandPiper 1.15 has about twice as many cells (10809 for my firmware, 10963 for the original program) and negative setup slack at tt (-10.7490 ns and -10.4406 ns); the SandPiper version has a much larger effect (12.88 ns) than the firmware (0.31 ns).
- Focus corner ff_100C_1v65: setup +3.8820 ns, hold +0.2491 ns, WNS and TNS are zero.
- Focus-corner reference paths (`sta/ref_results/ff_100C_1v65_paths.txt`):
  - Worst hold path: `_9813_` (dfxtp_1) Q straight into `_9607_` D with no logic in between. Data arrival 0.2213 ns, library hold time -0.0277 ns, slack +0.2491 ns.
  - Worst setup path: `_9719_` to `_9028_`. Data arrival 6.0002 ns, required 9.8822 ns (library setup 0.1178 ns), slack +3.8820 ns. The path passes through `_4321_` (nor2_1, fanout 132, slew 4.48 ns, delay 3.21 ns) and `_6551_` (nand3_1, fanout 59, slew 1.58 ns, delay 1.97 ns); these two cells account for most of the path delay.

![Single-corner run at ff_100C_1v65](images/sta_ref_ff_100C_1v65.png)
*What it shows: the reference run at the focus corner: the worst hold path (flop to flop, slack 0.2491 ns) and the worst setup path (arrival 6.0002 ns, slack 3.8820 ns) with fanout, slew and delay per cell.*

# Step 3: Hand predictions (setup/hold at ff_100C_1v65)

The prediction was written by hand on paper **before** running Step 4. Photos: `images/step3_prediction.jpeg` (page 1 and 2) and `images/step3_sketch.jpeg` (graph sketch).

## 3.1 What is on the paper

**Page 1: prediction at ff_100C_1v65**
1. Given parameters: reference STA (period 10 ns, setup and hold uncertainty 0 ns, worst setup slack 3.8820 ns, worst hold slack 0.2491 ns) and my STA (period 11.25 ns, setup uncertainty 0.25 ns, hold uncertainty 0.05 ns).
2. Timing equations for an ideal clock with zero launch and capture clock latency, with every symbol defined:
   - Setup slack = T - t_setup - U_setup - (t_clk->Q + t_comb)
   - Hold slack = (t_clk->Q + t_comb) - t_hold - U_hold
3. Prediction calculations:
   - Delta setup = (T_new - T_ref) - (U_setup,new - U_setup,ref) = (11.25 - 10) - (0.25 - 0) = **+1.00 ns**, so predicted setup slack = 3.8820 + 1.00 = **4.8820 ns**
   - Delta hold = -(U_hold,new - U_hold,ref) = -(0.05 - 0) = **-0.05 ns**, so predicted hold slack = 0.2491 - 0.05 = **0.1991 ns**

**Page 2: verification and graph**
4. Verification with the reference worst setup path (data arrival 6.0002 ns, library setup time 0.1178 ns):
   - Reference: 10 - 0.1178 - 6.0002 = 3.8820 ns
   - Mine: 11.25 - 0.25 - 0.1178 - 6.0002 = 4.8820 ns
5. Expected setup slack vs corner graph: title "Reference vs Predicted Worst Setup Slack Across 13 PVT Corners"; x-axis the 13 corners in the same order as the reference STA table; y-axis worst setup slack (ns), about -45 ns to +6 ns; reference line dashed, predicted line solid.

![Hand-written prediction](images/step3_prediction.jpeg)
*What it shows: the hand-written given values, the setup and hold equations with each symbol defined, the delta calculations, the predictions (4.8820 ns setup, 0.1991 ns hold) and the verification against the reference setup path report.*

![Hand-drawn setup-slack-vs-corner sketch](images/step3_sketch.jpeg)
*What it shows: the hand-drawn sketch of worst setup slack across the 13 corners in table order, reference line dashed and predicted line solid.*

## 3.2 Explanation of the prediction

**What the terms mean**

| Term | Meaning | Changes between my two runs? |
|---|---|---|
| T | Clock period: the time between the launch edge and the next capture edge | Yes (10 ns to 11.25 ns) |
| U_setup, U_hold | Clock uncertainty (margin for jitter and skew) applied to the setup and hold checks | Yes (0 to 0.25 ns and 0 to 0.05 ns) |
| t_clk->Q | Delay from the launching flop's clock edge to its Q output | No (same netlist and library) |
| t_comb | Delay of the logic cells between the two flops | No |
| t_setup, t_hold | Library setup and hold requirements of the capturing flop | No |

- The clock is ideal, so launch and capture clock latency are both 0 and do not appear in the equations.
- Setup slack grows with the period because the data gets a longer time to arrive. Setup uncertainty is margin taken away from that time.
- The period is absent from the hold equation: hold checks the launch and capture on the **same** clock edge. Hold uncertainty makes the check stricter, so it reduces hold slack.
- Because t_clk->Q, t_comb, t_setup and t_hold are identical in both runs, they cancel in the difference form. This is why the prediction only needs the two parameter changes: Delta setup = +1.25 - 0.25 and Delta hold = -0.05.

**Assumptions**
1. The worst path stays the same: every setup path shifts by the same +1.00 ns and every hold path by the same -0.05 ns, so the ranking of paths does not change.
2. Same netlist, same libraries, same wire-load model, ideal clock, one clock, no I/O constraints.
3. Agreement is expected to within the rounding of the 4-digit reports (+/-0.0001 ns).

**Expected shape of the graph**
- The same shift applies at every corner, so the predicted (solid) line is the reference (dashed) line moved up by a constant 1.0 ns: two parallel lines.
- tt and the five ff corners are above zero and the seven ss corners below zero in the reference table; with +1.0 ns no corner changes sides.
- The lines zigzag because the table order is not sorted by speed (for example ff_n40C_1v56 has lower setup slack than ff_100C_1v65).

**Limit of the prediction**
WNS follows directly from the worst slack, but TNS sums every failing endpoint. Each failing endpoint gains 1.0 ns, and endpoints with slack between -1.0 and 0 stop failing, so the TNS change cannot be computed from the worst slack alone. Step 4 checks this.

---

# Step 4: My STA (period 11.25 ns, setup uncertainty 0.25 ns, hold uncertainty 0.05 ns)

Same netlist, same libraries, same wire-load model and same scripts as Step 2. Only the SDC changed, so any difference from the reference run comes from the period and the uncertainties.

## 4.1 SDC

`sta/sdc/my_period11p25.sdc`:
```tcl
set_units -time ns
create_clock -name clk -period 11.25 [get_pins pll/CLK]
set_clock_uncertainty -setup 0.25 [get_clocks clk]
set_clock_uncertainty -hold  0.05 [get_clocks clk]
```

![My SDC](images/step4_my_sdc.png)
*What it shows: the contents of `my_period11p25.sdc` with the 11.25 ns period and the two uncertainty settings.*

## 4.2 Focus-corner check (is the SDC really applied?)

```bash
CORNER=ff_100C_1v65 SDC=sta/sdc/my_period11p25.sdc OUTDIR=sta/my_results \
  sta -no_splash -exit sta/scripts/run_corner.tcl
cat sta/my_results/ff_100C_1v65_worst_setup.txt sta/my_results/ff_100C_1v65_worst_hold.txt
grep -n "uncertainty\|clock clk (rise edge)" sta/my_results/ff_100C_1v65_paths.txt
```

The report shows the setup capture edge at 11.2500 ns with `-0.2500 clock uncertainty`, and `0.0500 clock uncertainty` in the hold path.

![Focus corner check](images/step4_focus_check.png)
*What it shows: worst setup slack 4.8820 and worst hold slack 0.1991 at ff_100C_1v65, plus the path-report lines proving the 11.25 ns capture edge and the setup and hold uncertainties were applied.*

## 4.3 Running all 13 corners

```bash
./sta/scripts/run_all.sh sta/sdc/my_period11p25.sdc sta/my_results
./sta/scripts/collect.sh sta/my_results | tee sta/my_results/summary.csv
```

![My run summary](images/step4_summary_csv.png)
*What it shows: the collected table of worst setup slack, worst hold slack, WNS and TNS for all 13 corners in my run.*

## 4.4 Results (my run)

| Corner | Worst setup slack (ns) | Worst hold slack (ns) | WNS (ns) | TNS (ns) |
|---|---|---|---|---|
| tt_025C_1v80 | 3.1330 | 0.2596 | 0.0000 | 0.0000 |
| **ff_100C_1v65 (focus)** | **4.8820** | **0.1991** | **0.0000** | **0.0000** |
| ff_100C_1v95 | 5.8040 | 0.1460 | 0.0000 | 0.0000 |
| ff_n40C_1v56 | 2.6943 | 0.2415 | 0.0000 | 0.0000 |
| ff_n40C_1v65 | 3.8740 | 0.2051 | 0.0000 | 0.0000 |
| ff_n40C_1v76 | 4.9343 | 0.1743 | 0.0000 | 0.0000 |
| ss_100C_1v40 | -10.9939 | 0.8553 | -10.9939 | -7032.0386 |
| ss_100C_1v60 | -4.1054 | 0.5920 | -4.1054 | -1693.0955 |
| ss_n40C_1v28 | -42.5770 | 1.7796 | -42.5770 | -35794.6094 |
| ss_n40C_1v35 | -28.9485 | 1.2975 | -28.9485 | -21955.0840 |
| ss_n40C_1v40 | -22.0861 | 1.0749 | -22.0861 | -15921.0312 |
| ss_n40C_1v44 | -17.4640 | 0.9409 | -17.4640 | -12515.5020 |
| ss_n40C_1v76 | -2.5460 | 0.4538 | -2.5460 | -600.0425 |

Raw data: `sta/my_results/summary.csv`

Why WNS and TNS are 0.0000 at `tt` and all `ff` corners: both columns are for the setup check (`report_wns` and `report_tns` use the max check by default). WNS is the worst *negative* setup slack and TNS is the sum of all *negative* setup endpoint slacks. At these corners the worst setup slack is positive, so no endpoint violates and OpenSTA reports 0.0000 for both. At the seven `ss` corners the worst setup slack is negative, so WNS equals the worst setup slack and TNS is the (large, negative) sum over all failing endpoints. Hold slack is positive at all 13 corners, so there are no hold violations either.

## 4.5 Prediction vs result

Comparison script `scripts/compare_sta.py` (reference vs mine, per corner):

![Setup and hold comparison](images/step4_compare_output.png)
*What it shows: per-corner reference value, new value and difference for worst setup and worst hold slack. The setup difference is +1.0000 and the hold difference is -0.0500 at every one of the 13 corners.*

At the focus corner ff_100C_1v65:

| | Predicted | Measured |
|---|---|---|
| Worst setup slack | 4.8820 ns | 4.8820 ns |
| Worst hold slack | 0.1991 ns | 0.1991 ns |

WNS and TNS comparison (`scripts/compare_wns_tns.py`):

| Corner | WNS change (ns) | TNS change (ns) |
|---|---|---|
| tt and the 5 ff corners | 0.0000 | 0.0000 |
| ss_100C_1v40 | +1.0000 | +942.0000 |
| ss_100C_1v60 | +1.0000 | +907.6499 |
| ss_n40C_1v28 | +1.0000 | +985.6054 |
| ss_n40C_1v35 | +1.0000 | +951.9844 |
| ss_n40C_1v40 | +1.0000 | +949.5801 |
| ss_n40C_1v44 | +1.0000 | +947.8925 |
| ss_n40C_1v76 | +1.0000 | +570.8573 |

![WNS and TNS comparison](images/step4_wns_tns_compare.png)
*What it shows: per-corner WNS and TNS for the reference and my run with the differences. WNS improves by exactly 1.0 ns at the failing corners; the TNS improvement differs from corner to corner.*

### Observations

- Worst setup slack improved by exactly +1.0000 ns and worst hold slack dropped by exactly 0.0500 ns at all 13 corners, matching the prediction, so the assumption of an unchanged worst path held.
- WNS improved by exactly 1.0 ns at the seven failing corners and stayed 0 at the six passing corners.
- TNS did **not** change by a constant: the improvement ranges from 570.9 ns (ss_n40C_1v76) to 985.6 ns (ss_n40C_1v28). Each failing endpoint gains 1.0 ns, and endpoints that were failing by less than 1.0 ns stop failing, so the TNS change is roughly the number of endpoints still failing. At ss_n40C_1v28 a rough count of failing endpoints in my run (`report_checks -path_delay max -format end -slack_max 0`, counted with `grep -c`, so approximate) gave 985, against a TNS change of 985.6 ns. This confirms the limit stated in Section 3.2: worst slack alone cannot predict TNS.

![TNS endpoint count](images/step4_tns_endpoint_count.png)
*What it shows: the OpenSTA run listing the endpoints with negative setup slack at ss_n40C_1v28 in my run, and the count (about 985) used to explain the TNS change.*

## 4.6 Plot and graphs

`scripts/plot_sta.py` reads `sta/ref_results/summary.csv` and `sta/my_results/summary.csv` and writes four graphs, each with the reference and my run on the same axes, corners in table order, a zero line, and the focus corner marked.

```bash
python3 scripts/plot_sta.py
```

![Worst setup slack](images/step4_worst_setup.png)
*What it shows: worst setup slack per corner, reference vs mine. The two lines are parallel with a constant 1.0 ns gap; tt and ff corners are above zero and the ss corners below.*

![Worst hold slack](images/step4_worst_hold.png)
*What it shows: worst hold slack per corner, reference vs mine. Hold is positive at every corner in both runs, and my line sits 0.05 ns below the reference everywhere.*

![WNS](images/step4_wns.png)
*What it shows: WNS per corner. It is zero where setup passes, and equals the worst setup slack where it fails; my line is 1.0 ns above the reference at the failing corners.*

![TNS](images/step4_tns.png)
*What it shows: TNS per corner. It is zero where setup passes and large and negative at the ss corners; my line moves toward zero by an amount that differs between corners.*

---

# Step 5: Deep dive at ff_100C_1v65 (my run: 11.25 ns, uncertainty 0.25 / 0.05 ns)

## 5.1 Reports

`sta/scripts/step5_deepdive.tcl` (my SDC, focus corner, max and min reported separately):
```tcl
read_liberty ./sta/libs/sky130_fd_sc_hd__ff_100C_1v65.lib
read_liberty ./sta/libs/avsdpll.lib
read_liberty ./sta/libs/avsddac.lib
read_verilog ./output/vsdbabysoc.synth.v
link_design vsdbabysoc
read_sdc ./sta/sdc/my_period11p25.sdc
report_checks -path_delay max -fields {slew cap input_pins fanout} -digits 4 > ./sta/my_results/step5_ff_100C_1v65_setup.txt
report_checks -path_delay min -fields {slew cap input_pins fanout} -digits 4 > ./sta/my_results/step5_ff_100C_1v65_hold.txt
```
```bash
sta -no_splash -exit sta/scripts/step5_deepdive.tcl
```

![Setup path report](images/step5_setup_report.png)
*What it shows: `report_checks -path_delay max` at ff_100C_1v65: the worst setup path from `_9719_` to `_9028_` with fanout, cap, slew and delay for every stage, data arrival 6.0002 ns, data required time 10.8822 ns and slack +4.8820 ns (MET).*

![Hold path report](images/step5_hold_report.png)
*What it shows: `report_checks -path_delay min` at ff_100C_1v65: the worst hold path from `_9813_` to `_9607_`, data arrival 0.2213 ns, data required time 0.0223 ns and slack +0.1991 ns (MET).*

## 5.2 How to read a path report

| Item in the report | Meaning |
|---|---|
| Fanout | Number of cell inputs driven by that output pin |
| Cap | Capacitance the output pin drives (pF): the pin capacitances of the loads plus wire capacitance estimated by OpenSTA |
| Slew | Transition time of the signal at that pin (ns); a large slew means a slow edge |
| Delay | Delay added by that line (ns). Cell output lines hold the cell delay; the input-pin lines show 0.0000 because no wire delay is modelled |
| Time | Running arrival time since the launch edge (ns) |
| `^` / `v` | Rising / falling transition at that pin |
| clock network delay (ideal) | Clock latency; 0 because the clock is ideal |
| clock uncertainty | The margin from my SDC: -0.2500 on the setup check, +0.0500 on the hold check |
| clock reconvergence pessimism | Clock path pessimism removal; 0 here |
| library setup / hold time | Requirement of the capturing flop (from the .lib) |
| data arrival time | When the launched data reaches the capturing flop's D pin |
| data required time | The latest (setup) or earliest (hold) time the data is allowed to arrive |
| slack (MET) | Setup: required - arrival. Hold: arrival - required. Positive means the check passes |

## 5.3 Worst setup path

Startpoint `_9719_` (dfxtp_1) to endpoint `_9028_` (dfxtp_1), path group `clk`.

| Stage | Cell | Fanout | Cap (pF) | Slew (ns) | Delay (ns) | Arrival (ns) | Share of arrival |
|---|---|---|---|---|---|---|---|
| `_9719_` CLK to Q | dfxtp_1 | 3 | 0.0082 | 0.0764 | 0.2576 | 0.2576 | 4.3% |
| `_4319_` | clkinv_1 | 2 | 0.0045 | 0.0493 | 0.0662 | 0.3238 | 1.1% |
| `_4321_` | nor2_1 | **132** | **0.3245** | **4.4837** | **3.2072** | 3.5309 | **53.5%** |
| `_6551_` | nand3_1 | **59** | 0.1164 | 1.5807 | **1.9679** | 5.4988 | **32.8%** |
| `_6552_` | nand2_1 | 6 | 0.0148 | 0.8796 | 0.4167 | 5.9155 | 6.9% |
| `_6554_` | a21oi_1 | 1 | 0.0018 | 0.1324 | 0.0847 | 6.0002 | 1.4% |

Calculation:
- Data arrival time = 6.0002 ns
- Capture edge = 11.2500 ns (clock period)
- Clock uncertainty = -0.2500 ns, so 11.0000 ns
- Library setup time = -0.1178 ns, so data required time = 10.8822 ns
- Slack = 10.8822 - 6.0002 = **+4.8820 ns**, equal to the predicted value

## 5.4 Worst hold path

Startpoint `_9813_` (dfxtp_1) to endpoint `_9607_` (dfxtp_1), path group `clk`.

| Stage | Cell | Fanout | Cap (pF) | Slew (ns) | Delay (ns) | Arrival (ns) |
|---|---|---|---|---|---|---|
| `_9813_` CLK to Q | dfxtp_1 | 1 | 0.0017 | 0.0302 | 0.2213 | 0.2213 |
| `_9607_` D pin | (endpoint) | | | 0.0302 | 0.0000 | 0.2213 |

Calculation:
- Data arrival time = 0.2213 ns (clock-to-Q only)
- Capture edge = 0.0000 ns (same edge as the launch)
- Clock uncertainty = +0.0500 ns, so 0.0500 ns
- Library hold time = -0.0277 ns, so data required time = 0.0223 ns
- Slack = 0.2213 - 0.0223 = **+0.1991 ns**, equal to the predicted value

## 5.5 Observations

- **Same worst paths as the reference run.** The setup path is `_9719_` to `_9028_` with arrival 6.0002 ns and the hold path is `_9813_` to `_9607_` with arrival 0.2213 ns in both runs. Only the required times changed, so the assumption that the worst path does not change held.
- **Two cells dominate the setup path.** `_4321_` (nor2_1 driving 132 loads, 0.3245 pF) and `_6551_` (nand3_1 driving 59 loads) account for about 86% of the data arrival. The netlist has no buffers on these nets, so a weak size-1 cell drives a very large load directly. That gives a very slow output edge (slew 4.4837 ns) and a long delay (3.2072 ns).
- **The slow edge also slows the next cell.** `_6551_` has a smaller load (0.1164 pF) than `_4321_` but its delay is still 1.9679 ns, because its input slew is the 4.4837 ns coming from the nor2: a slow input transition lengthens the delay of the following cell.
- **The hold path has no logic.** The launching flop's Q drives the next flop's D directly, so the arrival is only the flop's clk-to-Q (0.2213 ns). Both flops are on the same ideal clock edge, so hold slack is set by clk-to-Q against the hold requirement.
- **Why the uncertainty is added to the hold required time.** Hold uncertainty makes the check stricter: the capture clock may arrive up to 0.05 ns later, so the data must stay stable longer, and the required time rises from -0.0277 to 0.0223 ns. For setup, the uncertainty is subtracted, which shortens the available time.
- **Negative library hold time.** The hold time of -0.0277 ns means the flop does not need the data to stay stable after the clock edge, which relaxes the hold requirement slightly.
- **Setup is far from limiting at this corner.** +4.8820 ns of setup slack at the focus corner, against +0.1991 ns of hold slack. Hold is the tighter check at this fast corner.

## 5.6 Hand-drawn paths

![Hand-drawn worst setup and hold paths](images/step5_paths.jpeg)
*What it shows: the worst setup path (`_9719_` through clkinv, nor2, nand3, nand2 and a21oi to `_9028_`) and the worst hold path (`_9813_` to `_9607_`), with the delay on every stage and the arrival, required time and slack calculation below each path.*

How to read the values on the drawing:

| Value on the drawing | What it means |
|---|---|
| 0.2576 / 0.2213 | clk-to-Q delay of the launching flop (setup path / hold path) |
| 0.0662, 3.2072, 1.9679, 0.4167, 0.0847 | Delay of the clkinv, nor2, nand3, nand2 and a21oi cells on the setup path |
| 132, 59 | Fanout of the nor2 and the nand3 outputs |
| 4.4837, 1.5807 | Output slew (ns) of the nor2 and the nand3 |
| 6.0002 | Setup data arrival time: the sum of the stage delays |
| 11.25 | Capture clock edge: one clock period after the launch edge |
| -0.25 | Setup clock uncertainty |
| -0.1178 | Library setup time of the capturing flop `_9028_` |
| 10.8822 | Setup data required time = 11.25 - 0.25 - 0.1178 |
| +4.8820 | Setup slack = 10.8822 - 6.0002 |
| 0.2213 | Hold data arrival time (clk-to-Q only) |
| 0 | Hold capture edge (same edge as the launch) |
| +0.05 | Hold clock uncertainty |
| -0.0277 | Library hold time of the capturing flop `_9607_` |
| 0.0223 | Hold data required time = 0 + 0.05 - 0.0277 |
| +0.1991 | Hold slack = 0.2213 - 0.0223 |

## 5.7 Why no corner shows a hold violation, and what changes after CTS

**Why hold is easy with an ideal clock.** The hold slack of a path is (launch clock latency + clk-to-Q + logic delay) - (capture clock latency + library hold time + uncertainty). With an ideal clock both latencies are 0, so the launch and capture flops see the clock edge at the same instant (zero skew). The data then only has to beat the library hold time (-0.0277 ns, negative) plus the 0.05 ns uncertainty, a requirement of 0.0223 ns, while even a path with no logic at all takes at least the flop's clk-to-Q (0.2213 ns at the focus corner). Every path therefore has margin. The smallest hold slack in my run is +0.1460 ns at `ff_100C_1v95`, the fastest corner, and it is still positive.

**What changes after clock tree synthesis (CTS).** The clock becomes a real network with insertion delay and skew, so the two latency terms no longer cancel:
- If the capture flop receives the clock later than the launch flop by more than about the clk-to-Q delay plus the logic delay minus the hold requirement, the path violates hold. The most exposed paths are the flop-to-flop connections with no logic, like the worst hold path here (`_9813_` to `_9607_`, slack +0.1991 ns), where a skew of only a few tenths of a nanosecond would be enough.
- The ideal uncertainty is replaced or complemented by real skew, jitter and on-chip-variation derates, and wires add delay and variation.
- Hold is worst at the fast corners, where clk-to-Q and gate delays are smallest, so `ff_*` corners are where violations would appear first.
- Hold violations are repaired after CTS, for example by inserting delay buffers on the short paths (hold fixing or ECO), while setup is recovered by sizing and buffering.

---

# Step 6: Temperature inversion (ss_100C_1v60 vs ss_n40C_1v28)

Question: compare the setup slack at `ss_100C_1v60` and `ss_n40C_1v28` in my graph (the 11.25 ns run); which is worse, and why does cold make it slower here?

## 6.1 Values from my Step 4 results

| Corner | Voltage | Temperature | Worst setup slack (ns) |
|---|---|---|---|
| ss_100C_1v60 | 1.60 V | 100 C | -4.1054 |
| ss_n40C_1v28 | 1.28 V | -40 C | -42.5770 |

`ss_n40C_1v28` is worse by 42.5770 - 4.1054 = **38.4716 ns**, and it is the worst setup corner of all 13.

## 6.2 Separating voltage from temperature

The two corners differ in both voltage and temperature, so the gap cannot be attributed to temperature alone. Corners with the same voltage and different temperature isolate the temperature effect:

| Voltage | Setup slack at 100 C (ns) | Setup slack at -40 C (ns) | Cold is lower by (ns) | Hold slack at 100 C (ns) | Hold slack at -40 C (ns) |
|---|---|---|---|---|---|
| 1.65 V (`ff_100C_1v65` / `ff_n40C_1v65`) | 4.8820 | 3.8740 | 1.0080 | 0.1991 | 0.2051 |
| 1.40 V (`ss_100C_1v40` / `ss_n40C_1v40`) | -10.9939 | -22.0861 | 11.0922 | 0.8553 | 1.0749 |

At the same voltage the -40 C corner has lower setup slack and higher hold slack. Both indicate slower cells when cold.

## 6.3 Rough size of the two effects (estimate)

Approximating the data path delay as 11 ns minus the setup slack (the 11.25 ns period minus the 0.25 ns uncertainty, ignoring the small library setup time):

| Corner | Approximate path delay |
|---|---|
| ss_100C_1v60 | 15.1 ns |
| ss_n40C_1v28 | 53.6 ns |
| ss_100C_1v40 | 22.0 ns |
| ss_n40C_1v40 | 33.1 ns |

- Total slowdown from `ss_100C_1v60` to `ss_n40C_1v28`: about 3.5x.
- Temperature alone (1.40 V pair): about 1.5x.
- The remaining factor of about 2.4x comes from the lower supply voltage.

This is an estimate and assumes that the temperature effect at 1.28 V and 1.60 V is similar to that measured at 1.40 V. At 1.65 V the cold penalty is smaller, about 1.2x, so the temperature effect grows as the voltage drops.

## 6.4 Explanation: temperature inversion

The drive current of a transistor depends on carrier mobility and on the overdrive (Vdd - Vt). Cooling the circuit has two opposite effects:
1. Mobility increases, which makes the cell faster.
2. The threshold voltage Vt increases, which reduces the overdrive and makes the cell slower.

At a high supply voltage the overdrive is large, so the mobility gain dominates and cold is faster. At a low supply voltage Vt is a large fraction of Vdd, the overdrive is small, and the Vt increase dominates, so cold becomes slower. This is temperature inversion. The data above shows it at 1.65 V and 1.40 V, with a larger penalty at the lower voltage.

**Answer:** `ss_n40C_1v28` is worse, mainly because of its low supply voltage; its low temperature makes it worse still through temperature inversion.

![Hand-written Step 6 answer](images/step6_answer.jpeg)
*What it shows: the hand-written answer: the two setup slack values, the same-voltage comparison used to isolate temperature, the rough size of the voltage and temperature effects, and the mobility versus threshold-voltage explanation of temperature inversion.*

---

# 6. Conclusion

- Prediction against result: the predicted setup slack (4.8820 ns) and hold slack (0.1991 ns) at `ff_100C_1v65` equal the measured values, and the predicted shifts of +1.0000 ns (setup) and -0.0500 ns (hold) hold at all 13 corners.
- Why they agree: only the period and the uncertainties changed between the two runs. With an ideal single clock, the same netlist, libraries and wire-load model, every path delay and library requirement is identical, so each slack shifts by the same amount and the worst paths (`_9719_` to `_9028_` for setup, `_9813_` to `_9607_` for hold) do not change.
- Where the simple model does not extend: TNS did not shift by a constant (improvement of 570.9 to 985.6 ns), because it sums over all failing endpoints, each gaining 1.0 ns, and endpoints with less than 1.0 ns of violation stop failing; WNS followed the worst slack exactly.
- Findings: setup is limited by two unbuffered high-fanout cells (`nor2_1` with fanout 132 and `nand3_1` with fanout 59), the slowest corners fail setup by large margins, and the low-temperature corners are slower at equal voltage, which is temperature inversion.

# 7. Notes, deviations and limitations

1. **Gate-level simulation is functional and zero-delay.** It uses the sky130 cell models in functional mode (`-DFUNCTIONAL -DUNIT_DELAY=#0`); with the full timing models the output `RV_TO_DAC` stayed at `x`. Gate delays are checked by STA, not by the simulation.
2. **Cell model patch.** `src/gls_model/sky130_fd_sc_hd.v` contains invalid declarations `wire 1 ;`; these lines were deleted so that iverilog accepts the file.
3. **Analog macros in synthesis.** Yosys 0.7 cannot parse the bus pins of `avsddac.lib`, so `avsddac` and `avsdpll` are read as blackbox stubs (`src/module/analog_stubs.v`).
4. **Liberty comments.** OpenSTA rejected the `//` comment lines in `avsdpll.lib` and `avsddac.lib`; the STA uses copies without those lines (no model data changed).
5. **Two versions of the tt library.** The synthesis used `src/lib/sky130_fd_sc_hd__tt_025C_1v80.lib`; STA uses the downloaded file for all 13 corners. They have the same 428 cells and differ in the wire-load model (`default_wire_load "Small"`) and the default fanout load.
6. **STA scope.** The clock is ideal, there are no I/O constraints and no extracted parasitics; only flop-to-flop paths on `clk` are timed. The PLL and DAC are used only as library cells.
7. **`clk_gate`** in this repository is a pass-through (`assign gated_clk = free_clk`), so there is no clock gating.
8. **Approximate numbers.** The count of failing endpoints in Step 4 and the voltage and temperature split in Step 6 are estimates and are labelled as such.
9. **Firmware and generator specific results.** All results in Steps 1 to 6 use my Task 02 square-wave firmware compiled with SandPiper 1.14-2022/10/10 (Section 9). The SandPiper version changes the netlist more than the firmware does, so the slack values are not comparable with results obtained from a different SandPiper version or from another firmware. SandPiper 1.15 injects `x` into the simulation unless `SP_PHYS` is defined, and its synthesized netlists give `x` at the gate-level checkpoint; the reasons for the doubled cell count and for the gate-level `x` of the SandPiper 1.15 netlists were not investigated.

# 8. Hand-drawn material and references

## Hand-drawn items (compulsory)

| Item | File | Section |
|---|---|---|
| Block diagram of the GLS and STA flow | `images/flow_diagram.jpeg` | 3 |
| Step 3 predictions and verification | `images/step3_prediction.jpeg` | Step 3 |
| Step 3 setup-slack-vs-corner sketch | `images/step3_sketch.jpeg` | Step 3 |
| Step 5 worst setup and hold path drawings | `images/step5_paths.jpeg` | Step 5 |
| Step 6 answer | `images/step6_answer.jpeg` | Step 6 |

## References

- OpenSTA: https://github.com/The-OpenROAD-Project/OpenSTA
- Multi-corner STA reference script (Day 19): https://github.com/arunkpv/vsd-hdp/blob/main/docs/Day_19.md
- Design sources, testbench and the PLL and DAC models: the original VSDBabySoC repository (files taken from it keep their original licences and notices)
- sky130 corner libraries: efabless `skywater-pdk-libs-sky130_fd_sc_hd`, `master` branch, `timing/` folder

# 9. SandPiper version and comparison with the original BabySoC program

## 9. SandPiper version and comparison with the original BabySoC program

## 9.1 SandPiper versions (verified)

- `output/compiled_tlv/rvmyth.v` used for Steps 1 to 6 was generated by SandPiper **1.14-2022/10/10** (first line of the file).
- Recompiling a TL-Verilog file today with SandPiper **1.15-2026/12/06** gives different Verilog: the decode and register-index signals are wrapped in the macro `` `WHEN(valid) ``. In `src/include/sandpiper.vh` this macro is defined as `!valid_sig ? 'x :` (it injects `x` whenever the valid condition is false), unless the macro `SP_PHYS` is defined, in which case the injection is disabled.

## 9.2 Differences between the two compiles of my firmware

Comparing the generated `rvmyth.v` files of my firmware (comments removed) gives 44 differing lines. In the SandPiper 1.15 file the assignments of the decode fields (`rs1`, `rs2`, `rd`, `funct3`, `funct7`), of the register-file read indices and read data, of the instruction-memory read data and of the register-file write index are prefixed with `` `WHEN(valid) ``; the SandPiper 1.14 file has no such prefix, names the stage-1 wires `w_CPU_rs1_a1`, `w_CPU_rs2_a1`, `w_CPU_rd_a1` and the data-memory read `w_CPU_dmem_rd_data_a4`, and includes `sp_verilog.vh` in its first line. After synthesis the two netlists differ in size: 5713 cells with 1127 `dfxtp_1` flip-flops (SandPiper 1.14) against 10809 cells with 1795 flip-flops (SandPiper 1.15).

## 9.3 Without `SP_PHYS` (SandPiper 1.15)

At 14570 ns the RTL simulation gives `RV_TO_DAC` = `x` for **both** programs when they are compiled with SandPiper 1.15 and simulated without `SP_PHYS` (3 value changes, `OUT` = 0): my own square-wave firmware as well as the original BabySoC program. The unknown values therefore come from the generator's `x` injection, not from either program.

## 9.4 Three variants with the same flow

`scripts/run_variant.sh` runs the complete flow on one compiled `rvmyth.v` (RTL simulation, Yosys synthesis with `scripts/synth.ys`, gate-level simulation, comparison at 14570 ns, and STA at the tt corner with the 10 ns reference SDC). The two SandPiper 1.15 compiles were run with `SP_PHYS` defined for the RTL simulation and for the synthesis.

| | Mine, SandPiper 1.14 (Steps 1 to 6) | Mine, SandPiper 1.15 | Original program, SandPiper 1.15 |
|---|---|---|---|
| RTL `RV_TO_DAC` at 14570 ns | `3ff` (19 changes) | `3ff` (19 changes) | `1111` (491 changes) |
| RTL `OUT` at 14570 ns | high | high | 0 (13 changes) |
| Gate-level `RV_TO_DAC` at 14570 ns | `3ff`, all edges match RTL | `x` (3 changes) | `x` (3 changes) |
| Total cells (Yosys `stat`) | 5713 | 10809 | 10963 |
| tt worst setup slack (10 ns) | +2.1330 ns | -10.7490 ns | -10.4406 ns |
| tt worst hold slack | +0.3096 ns | +0.3096 ns | +0.3096 ns |
| Worst setup path | `_9719_` to `_9028_` | `_18164_` to `_18269_` | `_18315_` to `_18574_` |
| Worst hold path | `_9813_` to `_9607_` | `_18662_` to `_18167_` | `_18971_` to `_18478_` |

## 9.5 Findings

1. **Effect of the SandPiper version (same firmware).** Compiling my firmware with SandPiper 1.15 instead of 1.14 raises the cell count from 5713 to 10809 (about 1.9 times) and changes the tt worst setup slack from +2.1330 ns to -10.7490 ns (12.88 ns). The worst setup and hold paths are different cells. This is the dominant difference between the numbers in this report and numbers obtained from a netlist generated by SandPiper 1.15.
2. **Effect of the firmware (same SandPiper version).** With SandPiper 1.15 the original program gives 10963 cells against 10809 for my firmware (154 more) and a tt worst setup slack of -10.4406 ns against -10.7490 ns (0.31 ns different), with a different worst setup path. Both firmwares therefore change the netlist and the critical path, but the firmware effect is small compared with the effect of the generator version.
3. **Hold slack is identical in all three variants (+0.3096 ns)** because the worst hold path is a flop-to-flop connection whose slack is set by the clk-to-Q delay against the hold requirement; it does not depend on the program or on the generator.
4. **RTL simulation with `SP_PHYS`.** With the `x` injection switched off the original program runs correctly in RTL (`RV_TO_DAC` changes 491 times after reset; its value at 14570 ns is `1111`) and my firmware gives the same waveform as with SandPiper 1.14 (`3ff`, 19 changes).
5. **Gate-level simulation.** The synthesized netlists from the SandPiper 1.15 compiles give `x` on `RV_TO_DAC` at the checkpoint, for both programs, while the netlist from the SandPiper 1.14 compile reproduces the RTL waveform exactly. The GLS checkpoint comparison of this report is therefore based on the SandPiper 1.14 compile, and no gate-level checkpoint value could be obtained for the original program.
6. **Reading of the tt setup slack of this report.** The +2.1330 ns at tt belongs to a netlist of 5713 cells generated by SandPiper 1.14; netlists generated by SandPiper 1.15 have about 10800 to 10960 cells and negative setup slack at 10 ns, for either program.

**Scope.** The SandPiper 1.15 netlists are used only for the comparison in this section; every result in Steps 1 to 6 comes from the SandPiper 1.14 netlist.

**Evidence:** `docs/generator_comparison.txt` (tool output for the three variants and the runs without `SP_PHYS`) and `scripts/run_variant.sh`.


