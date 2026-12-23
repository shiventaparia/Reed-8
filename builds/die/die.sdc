# Nominal host budgets for the SG13G2 experiment. Model the external clock
# at the pad and use the same sample and drive windows as the chip test.
current_design reed8_die
create_clock -name clk -period 1000 -waveform {0 500} [get_ports clk]
set_clock_transition 0.5 [get_clocks clk]
set_clock_uncertainty 0.25 [get_clocks clk]
set ins [get_ports {reset rx diag_capture diag_shift diag_in}]
set outs [get_ports {tx phase[*] diag_out halted}]
set_input_delay -min 450 -clock clk $ins
set_input_delay -max 550 -clock clk $ins
set_input_transition 0.5 $ins
set_output_delay -min 650 -clock clk $outs
set_output_delay -max 750 -clock clk $outs
# Development target for a low-capacitance test fixture. A 5 pF stress
# case exceeds the SG13G2 slow-corner output limit (2.62768 pF).
set_load 2.0 $outs
if {[info exists ::env(OPENLANE_SDC_IDEAL_CLOCKS)] && $::env(OPENLANE_SDC_IDEAL_CLOCKS)} {
    unset_propagated_clock [all_clocks]
} else {
    set_propagated_clock [all_clocks]
}
