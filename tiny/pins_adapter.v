`timescale 1ns/1ps
`default_nettype none
module reed8_tile_adapter(
    input wire clk, reset, rx, diag_capture, diag_shift, diag_in,
    output wire tx, output wire [2:0] phase, output wire diag_out, halted
);
    wire [7:0] out, bio, oe;
    tt_um_reed8_2074172 dut(
        .ui_in({4'b1010, diag_in, diag_shift, diag_capture, rx}),
        .uo_out(out), .uio_in(8'ha5), .uio_out(bio), .uio_oe(oe),
        .ena(1'b1), .clk(clk), .rst_n(~reset)
    );
    assign {diag_out, halted, phase, tx} = out[5:0];
    always @(posedge clk)
        if ({out[7:6],bio,oe} !== 18'b0) $fatal(1, "Unused output driven");
endmodule
`default_nettype wire
