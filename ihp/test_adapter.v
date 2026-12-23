`timescale 1ns/1ps
`default_nettype none
// Simulation only. The IHP top declares pad terminals as inout. Drive the
// six input-only pads with nets so the same black-box tests can be reused.
module reed8_chip(input wire clk, reset, rx, diag_capture, diag_shift, diag_in,
                  output wire tx, output wire [2:0] phase, output wire diag_out, halted);
    wire cp = clk, rp = reset, xp = rx;
    wire capture = diag_capture, shift = diag_shift, serial = diag_in;
    reed8_die die (.clk(cp), .reset(rp), .rx(xp), .diag_capture(capture),
                   .diag_shift(shift), .diag_in(serial), .tx(tx), .phase(phase),
                   .diag_out(diag_out), .halted(halted));
endmodule
`default_nettype wire
