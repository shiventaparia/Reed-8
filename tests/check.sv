`timescale 1ns/1ps
module check;
    reg clk=0, reset, rx;
    wire tx;
    wire [2:0] phase;
    reed8 dut(clk,reset,rx,tx,phase);
    integer fd, n, cycles=0, expected;
    reg [2:0] p;
    reg t, retire, c, z;
    reg [7:0] a, pc;
    initial begin
        fd=$fopen("build/length.txt","r");
        if (!fd || $fscanf(fd,"%d",expected)!=1) $fatal(1,"missing length");
        $fclose(fd);
        fd=$fopen("build/pins.txt","r");
        if (!fd) $fatal(1,"no vectors");
        while (!$feof(fd)) begin
            n=$fscanf(fd,"%d %d %d %d %d %d %d %d %d\n",
                      reset,p,rx,t,retire,a,pc,c,z);
            if (n!=9) $fatal(1,"bad vector");
            #5;
            if (!reset && {phase,tx}!=={p,t})
                $fatal(1,"cycle %d phase/tx %b/%b expected %b/%b",cycles,phase,tx,p,t);
            clk=1;
            #5;
            if (retire && {dut.a,dut.pc,dut.c,dut.z}!=={a,pc,c,z})
                $fatal(1,"cycle %d A PC C Z = %h %h %b %b expected %h %h %b %b",
                       cycles,dut.a,dut.pc,dut.c,dut.z,a,pc,c,z);
            if (reset && phase!==0) $fatal(1,"reset phase");
            clk=0;
            cycles=cycles+1;
        end
        if (cycles<300000 || cycles!=expected) $fatal(1,"short test");
        $display("PASS %0d clock edges",cycles);
        $finish;
    end
endmodule
