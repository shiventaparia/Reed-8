`timescale 1ns/1ps
`default_nettype none
// Shared tile only. The shuttle supplies the mux, clock and pads.
module tt_um_reed8_2074172 (
    input  wire [7:0] ui_in,
    output wire [7:0] uo_out,
    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,
    input  wire ena, clk, rst_n
);
    wire [2:0] phase;
    wire tx, halted, diag_out;
    reed8_chip chip(
        .clk(clk), .reset(~rst_n), .rx(ui_in[0]),
        .diag_capture(ui_in[1]), .diag_shift(ui_in[2]), .diag_in(ui_in[3]),
        .tx(tx), .phase(phase), .halted(halted), .diag_out(diag_out)
    );
    assign uo_out = {2'b00, diag_out, halted, phase, tx};
    assign uio_oe = 8'b0;
    assign uio_out = 8'b0;
    wire _unused = &{ena, ui_in[7:4], uio_in, 1'b0};
endmodule
`default_nettype wire
