# Run in the LibreLane working directory. PDK_DIR points to ihp-sg13g2.
set libs "$::env(PDK_DIR)/libs.ref"
set corner $::env(CORNER)
read_liberty "$libs/sg13g2_stdcell/lib/sg13g2_stdcell_${corner}.lib"
read_liberty "$libs/sg13g2_io/lib/sg13g2_io_$::env(IO_CORNER).lib"
read_verilog [lindex [glob runs/die/*-openroad-fillinsertion/reed8_die.nl.v] 0]
link_design reed8_die
source die.sdc
read_spef [lindex [glob runs/die/*-openroad-rcx/nom/reed8_die.nom.spef] 0]
foreach cap {0.1 0.5 1 1.5 2 2.5 3 4 5 10 20} {
    puts "LOAD_PF $cap"
    set_load $cap [get_ports {tx phase[*] diag_out halted}]
    report_worst_slack -max -digits 5
    report_worst_slack -min -digits 5
    report_check_types -max_slew -max_capacitance -violators -digits 5
}
exit
