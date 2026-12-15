#!/bin/bash
# usage: run_variant.sh <label> <directory containing rvmyth.v>
L=$1; D=$(readlink -f $2); W=/tmp/variant_$L; R=~/VSDBabySoC_orig
rm -rf $W; mkdir -p $W/pre $W/post
cd $R
iverilog -o $W/pre/sim.out -DPRE_SYNTH_SIM -DSP_PHYS -I src/include -I src/module -I $D src/module/testbench.v 2> $W/pre/compile.log || { cat $W/pre/compile.log; exit 1; }
(cd $W/pre && ./sim.out > /dev/null)
sed -e "s#\./output/compiled_tlv#@@D@@#g" -e "s#output/compiled_tlv#@@D@@#g" -e "s#@@D@@#$D#g" \
    -e "s#\./output/synth_stat.rpt#$W/synth_stat.rpt#" -e "s#\./output/vsdbabysoc.synth.v#$W/vsdbabysoc.synth.v#" \
    -e "s#^read_verilog #read_verilog -DSP_PHYS #" scripts/synth.ys > $W/synth.ys
yosys -s $W/synth.ys > $W/yosys.log 2>&1
iverilog -o $W/post/sim.out -DPOST_SYNTH_SIM -DFUNCTIONAL -DUNIT_DELAY=#0 -DSP_PHYS -I $W -I src/include -I src/module -I src/gls_model src/module/testbench.v 2> $W/post/compile.log || { cat $W/post/compile.log; exit 1; }
(cd $W/post && ./sim.out > /dev/null)
sed "s#\./output/vsdbabysoc.synth.v#$W/vsdbabysoc.synth.v#" sta/scripts/run_corner.tcl > $W/run_corner.tcl
CORNER=tt_025C_1v80 SDC=sta/sdc/ref_period10.sdc OUTDIR=$W sta -no_splash -exit $W/run_corner.tcl > $W/sta.log 2>&1
echo "===== $L ====="
grep -m1 "SandPiper" $D/rvmyth.v | cut -c1-80
python3 ~/VSDBabySoC/scripts/compare_vcd.py $W/pre/pre_synth_sim.vcd $W/post/post_synth_sim.vcd 14570
grep "Number of cells" $W/synth_stat.rpt
cat $W/tt_025C_1v80_worst_setup.txt $W/tt_025C_1v80_worst_hold.txt
grep "Startpoint\|Endpoint\|Path Type" $W/tt_025C_1v80_paths.txt
