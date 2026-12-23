`timescale 1ns/1ps
`default_nettype none
module host_tb;
    reg sys = 0, rst = 1, we = 0, ram_we = 0;
    reg [7:0] index = 0, stimulus = 0;
    reg [11:0] word = 0, program_rom [0:12];
    wire [7:0] result;
    wire clk, reset, rx, tx, valid, stopped, halted, diag_out;
    wire [2:0] phase;
    integer count, cycles, n, k, timeout;
    always #50 sys = ~sys;
    reed8_host host(sys,rst,we,ram_we,index,word,stimulus,result,valid,stopped,
                     clk,reset,rx,tx,phase);
    reed8_chip dut(clk,reset,rx,1'b0,1'b0,1'b0,tx,phase,diag_out,halted);
    always @(posedge clk) if (!reset) cycles = cycles + 1;
    always @(negedge sys) if (!rst && valid) count = count + 1;

    task load(input [7:0] i, input [11:0] w);
        begin index=i; word=w; we=1; @(negedge sys); we=0; end
    endtask
    task start;
        begin
            cycles=0; count=0; rst=0; timeout=0;
        end
    endtask
    task finish_run(input [7:0] expected, input integer length);
        begin
            while (!stopped && timeout < 600000) begin
                @(negedge sys);
                timeout=timeout+1;
            end
            if (stopped!==1 || halted!==1 || count!=1 || result!==expected || cycles!=length)
                $fatal(1,"result=%d expected=%d writes=%d cycles=%d expected length=%d",
                       result,expected,count,cycles,length);
            rst=1;
            @(negedge sys);
        end
    endtask
    initial begin
        $readmemh("build/sum.hex",program_rom);
        @(negedge sys);
        for (k=0;k<13;k=k+1) load(k,program_rom[k]);
        for (n=0;n<256;n=n+1) begin
            stimulus=n;
            start;
            finish_run(n*(n+1)/2,220+228*n);
        end
        $display("PASS: external host and CPU, all 256 sum inputs and exact clock counts");
        // Original RAM survives reset. Abandon a write at the last bit
        // after the sample, before its commit edge.
        ram_we=1; index=42; word=8'h5a; @(negedge sys); ram_we=0;
        load(0,12'h0a5); load(1,12'h72a); load(2,12'hb00);
        start;
        repeat (64) @(posedge clk); // reset plus 63 non-reset edges
        repeat (4) @(negedge sys);
        if (phase!==6) $fatal(1,"expected a pending write");
        rst=1;
        @(negedge sys);
        load(0,12'h62a); load(1,12'h7ff);
        start;
        finish_run(8'h5a,92);
        $display("PASS: cancelled write and retained external memory");
        load(0,12'h6ff);
        stimulus=8'h69;
        start;
        repeat (30) @(posedge clk);
        @(negedge sys);
        stimulus=8'h96;
        finish_run(8'h69,92);
        $display("PASS: changing input is sampled once per byte");
        $finish;
    end
endmodule
`default_nettype wire
