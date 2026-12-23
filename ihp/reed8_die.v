`timescale 1ns/1ps
`default_nettype none
// IHP SG13G2 only. Four independent supply nets with two pads each.
module reed8_die(
`ifdef USE_POWER_PINS
    inout wire VDD, VSS, IOVDD, IOVSS,
`endif
    inout wire clk, reset, rx, diag_capture, diag_shift, diag_in,
    inout wire tx, diag_out, halted,
    inout wire [2:0] phase
);
`ifdef USE_POWER_PINS
`define R8_POWER .vdd(VDD), .vss(VSS), .iovdd(IOVDD), .iovss(IOVSS)
`define R8_IO `R8_POWER,
`else
`define R8_POWER
`define R8_IO
`endif
    (* keep *) sg13g2_IOPadVdd south_vdd (`R8_POWER);
    (* keep *) sg13g2_IOPadVss south_vss (`R8_POWER);
    (* keep *) sg13g2_IOPadVdd north_vdd (`R8_POWER);
    (* keep *) sg13g2_IOPadVss north_vss (`R8_POWER);
    (* keep *) sg13g2_IOPadIOVdd west_iovdd (`R8_POWER);
    (* keep *) sg13g2_IOPadIOVss west_iovss (`R8_POWER);
    (* keep *) sg13g2_IOPadIOVdd east_iovdd (`R8_POWER);
    (* keep *) sg13g2_IOPadIOVss east_iovss (`R8_POWER);

    wire c_clk, c_reset, c_rx, c_capture, c_shift, c_in, c_tx, c_out, c_halted;
    wire [2:0] c_phase;
    sg13g2_IOPadIn clk_pad     (`R8_IO .pad(clk), .p2c(c_clk));
    sg13g2_IOPadIn reset_pad   (`R8_IO .pad(reset), .p2c(c_reset));
    sg13g2_IOPadIn rx_pad      (`R8_IO .pad(rx), .p2c(c_rx));
    sg13g2_IOPadIn capture_pad (`R8_IO .pad(diag_capture), .p2c(c_capture));
    sg13g2_IOPadIn shift_pad   (`R8_IO .pad(diag_shift), .p2c(c_shift));
    sg13g2_IOPadIn in_pad      (`R8_IO .pad(diag_in), .p2c(c_in));
    sg13g2_IOPadOut16mA tx_pad    (`R8_IO .pad(tx), .c2p(c_tx));
    sg13g2_IOPadOut16mA p0_pad    (`R8_IO .pad(phase[0]), .c2p(c_phase[0]));
    sg13g2_IOPadOut16mA p1_pad    (`R8_IO .pad(phase[1]), .c2p(c_phase[1]));
    sg13g2_IOPadOut16mA p2_pad    (`R8_IO .pad(phase[2]), .c2p(c_phase[2]));
    sg13g2_IOPadOut16mA out_pad   (`R8_IO .pad(diag_out), .c2p(c_out));
    sg13g2_IOPadOut16mA halt_pad  (`R8_IO .pad(halted), .c2p(c_halted));

    reed8_chip logic_top (
        .clk(c_clk), .reset(c_reset), .rx(c_rx), .tx(c_tx), .phase(c_phase),
        .diag_capture(c_capture), .diag_shift(c_shift), .diag_in(c_in),
        .diag_out(c_out), .halted(c_halted)
    );
`undef R8_POWER
`undef R8_IO
endmodule
`default_nettype wire
