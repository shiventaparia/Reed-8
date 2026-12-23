# Same cells, SPEF, clock and I/O budgets. Directions follow each pad's logic.
set libs "$::env(PDK_DIR)/libs.ref"
read_liberty "$libs/sg13g2_stdcell/lib/sg13g2_stdcell_$::env(CORNER).lib"
read_liberty "$libs/sg13g2_io/lib/sg13g2_io_$::env(IO_CORNER).lib"
read_verilog io-audit/directional.v
link_design reed8_die
source die.sdc
read_spef [lindex [glob runs/die/*-openroad-rcx/nom/reed8_die.nom.spef] 0]
check_setup -verbose -unconstrained_endpoints -multiple_clock -no_clock -no_input_delay -loops -generated_clocks
report_clock_properties
report_worst_slack -max -digits 6
report_worst_slack -min -digits 6
report_check_types -max_slew -max_capacitance -max_fanout -violators
report_parasitic_annotation -report_unannotated
foreach port {reset rx diag_in diag_shift diag_capture} {
    report_checks -from [get_ports $port] -path_delay min_max -digits 4
}
foreach port {tx halted diag_out phase[0] phase[1] phase[2]} {
    report_checks -to [get_ports $port] -path_delay min_max -digits 4
}
exit
