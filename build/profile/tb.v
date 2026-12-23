`timescale 1ns/1ps
`default_nettype none
// Black-box tester for RTL, post-route and SDF. All data LSB first.
// Observe the pins 300 ns after rising. Drive the response at falling.
module pins_tb;
    reg clk = 0, reset = 1, rx = 0;
    wire tx;
    wire [2:0] phase;
    integer edges = 0;
    reg capture = 0, shift = 0, serial = 0;
    reg [2:0] controls = 0;
    reg [4:0] expected;
    wire diag_out, halted;
    reed8_pad_test dut (.clk(clk), .reset(reset), .rx(rx), .tx(tx), .phase(phase),
        .diag_capture(capture), .diag_shift(shift), .diag_in(serial),
        .diag_out(diag_out), .halted(halted));

    // Start and finish each call 300 ns after a rising edge.
    task tick(input rst, input bit_in);
        begin
            #200 clk = 0;
            reset = rst;
            rx = bit_in;
            {capture,shift,serial} = controls;
            if (rst) expected = 0;
            else if (capture) expected = {bit_in,tx,phase};
            else if (shift) expected = {serial,expected[4:1]};
            #500 clk = 1;
            #300 edges = edges + 1;
            if (diag_out !== expected[0] || halted !== (phase == 7))
                $fatal(1, "diagnostic mismatch at edge %0d", edges);
        end
    endtask

    task field(input [2:0] p, input integer width, input [7:0] incoming, input [7:0] outgoing);
        integer i;
        begin
            for (i = 0; i < width; i = i+1) begin
                if ({phase,tx} !== {p,outgoing[i]})
                    $fatal(1, "edge %0d bit %0d saw phase/tx %b/%b expected %b/%b",
                           edges,i,phase,tx,p,outgoing[i]);
                tick(0, incoming[i]);
            end
        end
    endtask

    // Check the address on every fetch, even after a taken branch.
    task instruction(input [7:0] addr, input [11:0] word, input [7:0] data);
        begin
            field(0,8,0,addr);
            field(1,4,{4'b0,word[11:8]},0);
            field(2,8,word[7:0],0);
            case (word[11:8])
                4'h6, 4'hc: begin field(4,8,0,word[7:0]); field(5,8,data,0); end
                4'h7: begin field(4,8,0,word[7:0]); field(6,8,0,data); end
                4'hb: repeat (2) field(7,8,0,0);
                default: field(3,8,0,0);
            endcase
        end
    endtask

    initial begin
        tick(1,0);
        tick(1,1);
        instruction(0,12'h902,0);       // reset Z=1
        instruction(2,12'ha77,0);       // reset C=0
        instruction(3,12'h7ff,0);
        $display("PASS: reset, flags and initial store");

        instruction(4,12'h0ff,0);
        instruction(5,12'h101,0);
        instruction(6,12'ha10,0);       // carry, jump to 16
        instruction(16,12'h27e,0);      // 00+7e+1
        instruction(17,12'h77f,8'h7f);
        instruction(18,12'h380,0);      // borrow
        instruction(19,12'haaa,0);
        instruction(20,12'h7ff,8'hff);
        $display("PASS: carry, ADC and borrow");

        instruction(21,12'h4a5,0);
        instruction(22,12'h55a,0);
        instruction(23,12'h430,0);
        instruction(24,12'hd03,0);
        instruction(25,12'he20,0);
        instruction(32,12'hf00,0);
        instruction(33,12'h755,8'h33);
        $display("PASS: logic, JNZ and NOP");

        instruction(34,12'h655,8'h33);
        instruction(35,12'hcff,8'hcd);
        instruction(36,12'h92a,0);
        instruction(42,12'h201,0);
        instruction(43,12'h7ff,8'h02);
        $display("PASS: external read, ADDM and store");

        instruction(44,12'h8ff,0);
        instruction(255,12'hf00,0);
        instruction(0,12'hb00,0);
        $display("PASS: PC wrap and stable HALT");

        tick(1,0);
        instruction(0,12'h0a5,0);
        field(0,8,0,1);
        field(1,4,7,0);
        field(2,8,255,0);
        field(4,8,0,255);
        field(6,5,0,8'ha5);           // discard partial write
        tick(1,1);
        instruction(0,12'h7ff,0);
        instruction(1,12'hb00,0);
        $display("PASS: abort and restart");
        controls = 3'b110;             // capture wins, STOP with rx=1
        tick(0,1);
        controls = 3'b000;
        tick(0,0);
        controls = 3'b011;
        repeat (3) tick(0,0);
        controls = 3'b010;
        repeat (7) tick(0,1);
        controls = 3'b111;
        tick(1,1);                     // reset wins
        controls = 3'b100;
        tick(0,1);                     // sample first fetch
        controls = 3'b010;
        field(0,7,0,0);                // shifting never stalls fetch
        controls = 0;
        field(1,4,11,0);
        field(2,8,0,0);
        field(7,8,0,0);
        $display("PASS: observation register, priorities and halt flag");
        $finish;
    end
endmodule
`default_nettype wire
