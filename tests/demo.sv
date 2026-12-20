`timescale 1ns/1ps
// External synchronous host using only chip pins. Sample tx before clocking.
module demo;
    reg clk=0, reset=1, rx=0;
    wire tx;
    wire [2:0] phase;
    reed8 dut(clk,reset,rx,tx,phase);
    reg [11:0] rom [0:12];
    reg [7:0] ram [0:254];
    reg [7:0] addr, pc, data, port_in, port_out;
    integer bit_index=0, writes=0, clocks=0, value;
    reg [2:0] prev;
    initial begin
        $readmemh("build/sum.hex",rom);
        if (!$value$plusargs("input=%d",value)) value=5;
        if (value<0 || value>255) $fatal(1,"input must fit one byte");
        port_in=value;
        if ($test$plusargs("trace")) begin
            $dumpfile("build/demo.vcd");
            $dumpvars(0,demo);
        end
        #5 clk=1;
        #5 clk=0; reset=0;
        while (phase!==7 && clocks<70000) begin
            prev=phase;
            rx=0;
            case (phase)
                0: pc[bit_index]=tx;
                1: rx=rom[pc][8+bit_index];
                2: rx=rom[pc][bit_index];
                3: ;
                4: addr[bit_index]=tx;
                5: rx=addr==255 ? port_in[bit_index] : ram[addr][bit_index];
                6: data[bit_index]=tx;
                default: $fatal(1,"bad phase");
            endcase
            #5 clk=1;
            #5 clk=0;
            if (prev==6 && bit_index==7) begin
                if (addr==255) begin
                    writes=writes+1;
                    port_out=data;
                end else ram[addr]=data;
            end
            bit_index=prev==phase ? bit_index+1 : 0;
            clocks=clocks+1;
        end
        if (phase!==7 || writes!=1 || port_out!==((value*(value+1)/2)%256))
            $fatal(1,"demo failed");
        $display("PASS input=%0d sum mod 256=%0d clocks=%0d",value,port_out,clocks);
        $finish;
    end
endmodule
