`timescale 1ns/1ps
`default_nettype none
// Single-clock chip top. Observation controls never feed the CPU.
module reed8_chip (
    input wire clk, reset, rx,
    input wire diag_capture, diag_shift, diag_in,
    output wire tx, output wire [2:0] phase,
    output wire diag_out, halted
);
    reed8 cpu (.clk(clk), .reset(reset), .rx(rx), .tx(tx), .phase(phase));

    // Capture the values present immediately before the rising edge.
    // Read bit 0 before shifting. Capture takes priority over shift.
    reg [4:0] snapshot;
    always @(posedge clk) begin
        if (reset) snapshot <= 5'b0;
        else if (diag_capture) snapshot <= {rx,tx,phase};
        else if (diag_shift) snapshot <= {diag_in,snapshot[4:1]};
    end
    assign diag_out = snapshot[0];
    assign halted = &phase;
endmodule
`default_nettype wire
