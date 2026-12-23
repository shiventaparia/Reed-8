###############################################################################
# Created by write_sdc
###############################################################################
current_design reed8_chip
###############################################################################
# Timing Constraints
###############################################################################
create_clock -name clk -period 1000.0000 [get_ports {clk}]
set_clock_transition 0.1500 [get_clocks {clk}]
set_clock_uncertainty 0.2500 clk
set_propagated_clock [get_clocks {clk}]
set_input_delay 450.0000 -clock [get_clocks {clk}] -min -add_delay [get_ports {diag_capture}]
set_input_delay 550.0000 -clock [get_clocks {clk}] -max -add_delay [get_ports {diag_capture}]
set_input_delay 450.0000 -clock [get_clocks {clk}] -min -add_delay [get_ports {diag_in}]
set_input_delay 550.0000 -clock [get_clocks {clk}] -max -add_delay [get_ports {diag_in}]
set_input_delay 450.0000 -clock [get_clocks {clk}] -min -add_delay [get_ports {diag_shift}]
set_input_delay 550.0000 -clock [get_clocks {clk}] -max -add_delay [get_ports {diag_shift}]
set_input_delay 450.0000 -clock [get_clocks {clk}] -min -add_delay [get_ports {reset}]
set_input_delay 550.0000 -clock [get_clocks {clk}] -max -add_delay [get_ports {reset}]
set_input_delay 450.0000 -clock [get_clocks {clk}] -min -add_delay [get_ports {rx}]
set_input_delay 550.0000 -clock [get_clocks {clk}] -max -add_delay [get_ports {rx}]
set_output_delay 650.0000 -clock [get_clocks {clk}] -min -add_delay [get_ports {diag_out}]
set_output_delay 750.0000 -clock [get_clocks {clk}] -max -add_delay [get_ports {diag_out}]
set_output_delay 650.0000 -clock [get_clocks {clk}] -min -add_delay [get_ports {halted}]
set_output_delay 750.0000 -clock [get_clocks {clk}] -max -add_delay [get_ports {halted}]
set_output_delay 650.0000 -clock [get_clocks {clk}] -min -add_delay [get_ports {phase[0]}]
set_output_delay 750.0000 -clock [get_clocks {clk}] -max -add_delay [get_ports {phase[0]}]
set_output_delay 650.0000 -clock [get_clocks {clk}] -min -add_delay [get_ports {phase[1]}]
set_output_delay 750.0000 -clock [get_clocks {clk}] -max -add_delay [get_ports {phase[1]}]
set_output_delay 650.0000 -clock [get_clocks {clk}] -min -add_delay [get_ports {phase[2]}]
set_output_delay 750.0000 -clock [get_clocks {clk}] -max -add_delay [get_ports {phase[2]}]
set_output_delay 650.0000 -clock [get_clocks {clk}] -min -add_delay [get_ports {tx}]
set_output_delay 750.0000 -clock [get_clocks {clk}] -max -add_delay [get_ports {tx}]
###############################################################################
# Environment
###############################################################################
set_load -pin_load 0.0200 [get_ports {diag_out}]
set_load -pin_load 0.0200 [get_ports {halted}]
set_load -pin_load 0.0200 [get_ports {tx}]
set_load -pin_load 0.0200 [get_ports {phase[2]}]
set_load -pin_load 0.0200 [get_ports {phase[1]}]
set_load -pin_load 0.0200 [get_ports {phase[0]}]
set_input_transition 0.2000 [get_ports {diag_capture}]
set_input_transition 0.2000 [get_ports {diag_in}]
set_input_transition 0.2000 [get_ports {diag_shift}]
set_input_transition 0.2000 [get_ports {reset}]
set_input_transition 0.2000 [get_ports {rx}]
###############################################################################
# Design Rules
###############################################################################
