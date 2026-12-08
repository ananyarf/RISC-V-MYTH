# Task 02: Square-Wave Generator on VSDBabySoC [Firmware]

Goal: make the DAC output `OUT` alternate between code `0x000` and `0x3FF` at 50% duty cycle using a software delay loop on the RISC-V core (rvmyth) in VSDBabySoC, aiming for 100 kHz at the baseline CLK.

References: [VSDBabySoC source](https://github.com/manili/VSDBabySoC) and the [hint repo](https://github.com/hemanthkumardm/SFAL-VSD-SoC-Journey/tree/main/12.%20VSDBabySoC%20Project).

**Result in one line:** three runs (N = 49, N = 35, and a duty-balanced N = 34 with NOPs). The final run measures **100.13 kHz at 50.0% duty** in steady state, 0.13% from the target.

---

## Repository layout

```
code/         rvmyth_N49.tlv, rvmyth_N35.tlv, rvmyth_N34_balanced.tlv, rvmyth.v (generated), testbench.v
scripts/      measure.py (period / high / low / duty from the VCD), clkperiod.py (CLK period from the VCD)
sim/          measure_N49.txt, measure_N35.txt, measure_N34_balanced.txt
screenshots/  GTKWave and terminal screenshots
images/       hand-drawn pages (block diagram, prediction, Step 4)
```

---

## 1. Hand-drawn block diagram and explanation

![Block diagram](images/page1_block_diagram.jpeg)

*Figure 1. Hand-drawn block diagram: REF feeds the PLL model, which produces CLK for the RISC-V core; the core writes r17, which drives RV_TO_DAC[9:0] into the DAC and gives OUT. The target square wave (0x3FF / 0x000, 10 µs period) is sketched beside the DAC.*

Data path: `REF -> avsdpll -> CLK -> rvmyth core -> r17 -> RV_TO_DAC[9:0] -> avsddac -> OUT`.

- The program writes register `r17`, which is wired to the DAC (`*OUT = |cpu/xreg[17]>>5$value;` in `rvmyth.tlv`).
- Algorithm: write `0x3FF`, delay, write `0x000`, delay, repeat.
- **Where the clock comes from.** In `avsdpll.v` the CLK period starts at a default 25 ns and, after REF edges, is set to REF period / 8. The testbench toggles REF once per loop pass of `100 ns + 83.33/2 ns = 141.665 ns`, so REF period = 283.33 ns and the **steady-state CLK period = 283.33 / 8 = 35.42 ns (about 28.2 MHz)**. The first 15 cycles (up to about 390 ns) run at 25 ns. My first cursor reading in GTKWave fell inside that startup window, which is why the first N = 49 prediction used the wrong clock. `scripts/clkperiod.py` confirms it from the VCD: 2405 rising edges, maximum gap 35.42 ns, and the 25.00 ns gaps occur only between 12.5 ns and 362.5 ns.
- Target: 100 kHz means a 10 µs period, i.e. 10 µs / 35.42 ns = about 282 CLK cycles per period and about 141 cycles per phase.

---

## 2. Hand-drawn solution: prediction, calculations and Step 4

![Prediction](images/page2_prediction.jpeg)

*Figure 2. Hand-drawn prediction and calculations: cycles per period and per phase, cycles per loop pass, and the chosen loop count N, followed by the correction box with the measured results.*

![Step 4](images/page3_step4.jpeg)

*Figure 3. Hand-written answers to Step 4: effect of branches on cycles per loop, what limits accuracy, and how to reach exactly 100 kHz by changing REF.*

### How many cycles per loop pass (and why)

One pass of the delay loop is `addi rX, rX, -1` followed by `bne rX, r0, loop`. In a 3-stage pipeline the core has already fetched the next two instructions when a `bne` is taken, and those two are squashed. So a taken pass costs 1 (`addi`) + 1 (`bne`) + 2 (squashed) = **4 cycles**; the last pass, where `bne` is not taken, costs only 2.

**Verified in GTKWave** (`screenshots/06_verify_4_cycles.png`): the fetch-stage program counter `CPU_pc_a1` repeats `08, 0C, 10, 14` (the `addi`, the `bne`, and the two instructions after it), and `CPU_valid_taken_br_a3` pulses once every 4 clock cycles. Measured time per pass from the output waveform: 141.5 ns = 4.0 cycles at 35.42 ns.

### Phase lengths

- High phase = 4N cycles (the setup `addi` and the shorter last pass cancel out).
- Low phase = 4N + 3 cycles (the closing `BEQ` jump back to the start adds 3).
- Period = 8N + 3 cycles.

### Predictions vs measurements (steady-state values)

Steady-state means the repeating cycles after the 25 ns startup period. The run averages printed by `measure.py` (for example 49.97% duty for the balanced run) are slightly different because they include the shorter first period.

| Run | Program | Predicted high / low (cycles) | Predicted f (with the correct 35.42 ns clock) | Measured steady high / low (ns) | Measured f | Duty (steady) |
|---|---|---|---|---|---|---|
| 1 | N = 49 | 196 / 199 | 71.48 kHz | 6941.5 / 7047.8 | 71.48 kHz | 49.6% |
| 2 | N = 35 | 140 / 143 | 99.77 kHz | 4958.2 / 5064.5 | 99.77 kHz | 49.5% |
| 3 | N = 34, +5 NOPs high, +2 NOPs low | 141 / 141 | 100.13 kHz | 4993.7 / 4993.7 | 100.13 kHz | 50.0% |

(Run 1 was **originally predicted** on paper as 100.5 kHz using the 25 ns startup reading. The 71.48 kHz in the table is the prediction **recomputed after finding the correct 35.42 ns clock**, so it is not a before-simulation prediction. Runs 2 and 3 were predicted before they were simulated.)

The three runs together confirm the model: phase cycles = 4N (+3 for the low phase) times 35.42 ns.

---

## 3. Code

Final program (`code/rvmyth_N34_balanced.tlv`). Immediates in `m4_asm` are binary; branch offsets are in bytes.

```
m4_asm(ADDI, r17, r0, 1111111111)         // OUT = 0x3FF
m4_asm(ADDI, r0, r0, 0)                   // 5 NOPs balance the high phase
m4_asm(ADDI, r0, r0, 0)
m4_asm(ADDI, r0, r0, 0)
m4_asm(ADDI, r0, r0, 0)
m4_asm(ADDI, r0, r0, 0)
m4_asm(ADDI, r11, r0, 000000100010)       // N = 34
m4_asm(ADDI, r11, r11, 111111111111)      // N = N - 1
m4_asm(BNE,  r11, r0, 1111111111100)      // loop back (-4)
m4_asm(ADDI, r17, r0, 0)                  // OUT = 0x000
m4_asm(ADDI, r0, r0, 0)                   // 2 NOPs balance the low phase
m4_asm(ADDI, r0, r0, 0)
m4_asm(ADDI, r12, r0, 000000100010)       // N = 34
m4_asm(ADDI, r12, r12, 111111111111)      // N = N - 1
m4_asm(BNE,  r12, r0, 1111111111100)      // loop back (-4)
m4_asm(BEQ,  r0, r0, 1111111000100)       // restart program (-60)
```

Earlier versions (`code/rvmyth_N49.tlv`, `code/rvmyth_N35.tlv`) use the same structure without NOPs, 9 instructions in total:

```
m4_asm(ADDI, r17, r0, 1111111111)         // OUT = 0x3FF
m4_asm(ADDI, r11, r0, <N>)                // N = 49 (110001) or 35 (000000100011)
m4_asm(ADDI, r11, r11, 111111111111)      // N = N - 1
m4_asm(BNE,  r11, r0, 1111111111100)      // loop back (-4)
m4_asm(ADDI, r17, r0, 0)                  // OUT = 0x000
m4_asm(ADDI, r12, r0, <N>)
m4_asm(ADDI, r12, r12, 111111111111)
m4_asm(BNE,  r12, r0, 1111111111100)
m4_asm(BEQ,  r0, r0, 1111111100000)       // restart program (-32)
```

Why the NOPs: without them the low phase is 3 cycles longer than the high phase (the closing `BEQ` jump), giving 49.5% duty. Reducing N from 35 to 34 removes 4 cycles from each phase, and the NOPs then add 5 cycles to the high phase and 2 to the low phase, so both phases are exactly 141 cycles.

Files:
- `code/rvmyth_N49.tlv`, `code/rvmyth_N35.tlv`, `code/rvmyth_N34_balanced.tlv`: firmware for each run
- `code/rvmyth.v`: Verilog generated by SandPiper
- `code/testbench.v`: testbench used for simulation
- `scripts/measure.py`: parses the VCD and reports period, high/low time, frequency and duty cycle
- `scripts/clkperiod.py`: measures the CLK period from the VCD

---

## 4. Simulation snapshots

### Inputs (commands)

```bash
# build and run the pre-synthesis simulation (SandPiper -> iverilog -> vvp)
rm -rf output/pre_synth_sim          # the Makefile skips the sim if the VCD already exists
make pre_synth_sim

# view waveforms
gtkwave output/pre_synth_sim/pre_synth_sim.vcd

# measure from the VCD
python3 scripts/measure.py | tee sim/measure_N34_balanced.txt
python3 scripts/clkperiod.py
```

Stimulus is the stock VSDBabySoC testbench (`code/testbench.v`): it drives `REF` and `reset`, and the PLL model generates `CLK` for the core.

### Outputs

**Baseline (original program), Step 1**

![Baseline](screenshots/01_baseline.png)

*Figure 4. Step 1 baseline: pre-synthesis simulation of the original program in GTKWave, showing REF, CLK, reset, RV_TO_DAC[9:0] and OUT.*

![Baseline zoom fit](screenshots/02_baseline_zoom_fit.png)

*Figure 5. Same baseline run in the zoom-fit view, showing the whole simulation window.*

**N = 49 run**

![N49 fit](screenshots/04_N49_fit.png)

*Figure 6. N = 49 run, full view: RV_TO_DAC now alternates between 0x000 and 0x3FF, so OUT is a square wave, but slower than 100 kHz.*

![N49 period](screenshots/05_N49_period.png)

*Figure 7. N = 49 run, cursor measurement of one output period (about 14 µs, i.e. about 71.5 kHz).*

**N = 35 run**

![N35 fit](screenshots/03_N35_fit.png)

*Figure 8. N = 35 run, full view: the square wave between 0x000 and 0x3FF, now close to 100 kHz (steady-state 99.77 kHz).*

**N = 34 balanced run (final)**

![N34 fit](screenshots/07_N34_balanced_fit.png)

*Figure 9. Balanced N = 34 run (with NOPs), full view: RV_TO_DAC and OUT alternate between 0x000 and 0x3FF with equal high and low times.*

![N34 period](screenshots/08_N34_balanced_period.png)

*Figure 10. Balanced N = 34 run, zoomed in on the steady-state square wave.*

![N34 terminal](screenshots/09_N34_terminal.png)

*Figure 11. Terminal: `make pre_synth_sim` and `python3 scripts/measure.py` output for the balanced run. The printed 49.97% duty is the average over the run; in steady state high = low = 4993.66 ns, i.e. 50.0%.*

**Pipeline check: 4 cycles per loop pass**

![Verify 4 cycles](screenshots/06_verify_4_cycles.png)

*Figure 12. Pipeline check: the fetch-stage program counter repeats 08, 0C, 10, 14 and the taken-branch flag pulses once every 4 clock cycles, i.e. each loop pass costs 4 cycles (the two instructions after a taken `bne` are squashed).*

### Measurement logs

N = 34 balanced (`sim/measure_N34_balanced.txt`):

```
Rising edges found: 9, falling edges found: 9
Period: avg 9980.80 ns over 8 samples (min 9935.23, max 9987.31)
High: avg 4987.15 ns over 8 samples (min 4941.58, max 4993.66)
Low: avg 4993.66 ns over 8 samples (min 4993.66, max 4993.66)
Frequency: 100.192 kHz (average over the run)
Duty cycle: 49.97 % (average over the run)
```

The averages include the first period, which is shorter (see Step 4 below). The steady-state values are the maximums: period 9987.31 ns = 100.13 kHz, high = low = 4993.66 ns (141 cycles each), so duty 50.0%.

The same pattern appears in the other logs (`sim/measure_N49.txt`: 71.527 kHz average, steady 71.48 kHz; `sim/measure_N35.txt`: 99.838 kHz average, steady 99.77 kHz). The "cycles" figures printed by `measure.py` in the logs were computed with 25 ns; real cycles are the time in ns divided by 35.42.

---

## 5. Step 4: answers

**How do branches and the pipeline affect cycles per loop?** A taken `bne` squashes the two instructions already fetched behind it, so each pass costs 4 cycles instead of 2 (verified with the program counter and `valid_taken_br`). The final pass, where the branch is not taken, costs 2.

**What limits accuracy?**
- The loop count is an integer, and one pass is 4 cycles, so the period moves in steps of 4 cycles per phase; with the NOPs it can be tuned to a single cycle. One cycle is 35.42 ns, i.e. 0.35% of the 10 µs period, so the best software-only result with this clock is a period of 282 cycles (100.13 kHz) or 283 cycles (99.77 kHz). It cannot land exactly on 100 kHz.
- Fixed overhead per phase (the DAC write, the setup `addi`) and the `BEQ` restart, which adds 3 cycles to the low phase only (hence the NOP balancing).
- The first period after startup is shorter. The spread between minimum and maximum period is the same in every run (52.08 ns for N = 49, N = 35 and N = 34). This equals 5 startup cycles x (35.42 - 25) ns = 52.1 ns, so the spread comes from the PLL model's 25 ns startup cycles. The behavioural PLL has no jitter.

**How to hit exactly 100 kHz by changing REF?** CLK period = REF period / 8 (`avsdpll.v`), and the period is 282 cycles, so REF period = 8 x 10 µs / 282 = 283.69 ns, versus 283.33 ns now (about 0.13% longer). In the testbench REF toggles once per loop pass of `#100` + `#(83.33/2)`, so changing `#100` to about `#100.18` gives that REF period. This was calculated, not simulated.

---

## 6. Conclusion

The first prediction (N = 49 giving 100.5 kHz) was wrong because I read the clock as 25 ns from the PLL model's startup cycles; the real steady-state clock is 35.42 ns (REF period 283.33 ns divided by 8). With the correct clock and a loop cost of 4 cycles per pass (verified in GTKWave: two instructions squashed after every taken `bne`), the phase lengths are 4N for the high phase and 4N + 3 for the low phase, and all three runs matched these predictions to within one clock sample. N = 35 gave 99.77 kHz at 49.5% duty; the duty error comes from the `BEQ` restart jump, which I removed by using N = 34 and balancing with NOPs, reaching 100.13 kHz at 50.0%. The remaining 0.13% error is one-cycle granularity of the 35.42 ns clock, and exact 100 kHz would need a slightly longer REF period (about 283.69 ns).

---

## Notes

- A global `sed` replacement during the first retune accidentally changed the branch opcodes (`1100011` became `1000111`) in the decoder, which broke BEQ/BNE. A `diff` against the saved N = 49 file caught it, and it was restored before the final runs.
- The Makefile only runs the simulation if the VCD does not exist, so `output/pre_synth_sim` must be deleted before each re-run.

**Walkthrough video:** <https://drive.google.com/file/d/12SjJvYPpN_AYvWpLsYb8iPvakIm0y6vZ/view?usp=drive_link> | **Slides:** [slides/Task02_Square_Wave.pptx](slides/Task02_Square_Wave.pptx)
