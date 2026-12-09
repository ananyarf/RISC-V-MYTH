read_liberty ./sta/libs/sky130_fd_sc_hd__ff_100C_1v65.lib
read_liberty ./sta/libs/avsdpll.lib
read_liberty ./sta/libs/avsddac.lib
read_verilog ./output/vsdbabysoc.synth.v
link_design vsdbabysoc
read_sdc ./sta/sdc/my_period11p25.sdc
report_checks -path_delay max -fields {slew cap input_pins fanout} -digits 4 > ./sta/my_results/step5_ff_100C_1v65_setup.txt
report_checks -path_delay min -fields {slew cap input_pins fanout} -digits 4 > ./sta/my_results/step5_ff_100C_1v65_hold.txt
