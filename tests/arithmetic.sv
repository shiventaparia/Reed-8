`timescale 1ns/1ps
// Isolate the eight execution clocks. Deposit state between trials only.
// Whole-machine tests exercise the fetch and decode paths separately.
module arithmetic;
    reg clk=0;
    wire tx;
    wire [2:0] phase;
    reed8 dut(clk,1'b0,1'b0,tx,phase);
    integer i,j,k,b,value;
    reg carry;
    initial begin
        for(k=0;k<4;k=k+1)
        for(i=0;i<256;i=i+1)
        for(j=0;j<256;j=j+1) begin
            dut.phase=3;
            dut.bitno=0;
            dut.op=k==0 ? 1 : k==3 ? 3 : 2;
            dut.a=i;
            dut.arg=j;
            dut.c=k==2 || k==0;
            dut.ripple=1'bx;
            dut.z=1'bx;
            value=k==3 ? i-j : i+j+(k==2);
            carry=k==3 ? i>=j : value>255;
            for(b=0;b<8;b=b+1) begin
                #1 clk=1;
                #1 clk=0;
                if (b<7 && phase!==3) $fatal(1,"early completion");
            end
            if (phase!==0 || dut.a!==value[7:0] || dut.c!==carry ||
                dut.z!==(value[7:0]==0))
                $fatal(1,"case=%d x=%d y=%d",k,i,j);
        end
        $display("PASS 262144 ADD, ADC0, ADC1, SUB executions");
        $finish;
    end
endmodule
