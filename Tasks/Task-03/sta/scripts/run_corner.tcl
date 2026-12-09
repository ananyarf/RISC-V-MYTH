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
