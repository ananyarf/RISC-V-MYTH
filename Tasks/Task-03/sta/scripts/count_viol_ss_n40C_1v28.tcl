read_liberty ./sta/libs/sky130_fd_sc_hd__ss_n40C_1v28.lib
read_liberty ./sta/libs/avsdpll.lib
read_liberty ./sta/libs/avsddac.lib
read_verilog ./output/vsdbabysoc.synth.v
link_design vsdbabysoc
read_sdc ./sta/sdc/my_period11p25.sdc
report_checks -path_delay max -format end -group_path_count 100000 -slack_max 0 > /tmp/viol_my.txt
