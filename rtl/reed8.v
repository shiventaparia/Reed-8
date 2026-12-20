`timescale 1ns/1ps
`default_nettype none
module reed8(input wire clk, reset, rx, output wire tx,
             output reg [2:0] phase);
    localparam FETCH=0, OPCODE=1, ARG=2, EXEC=3,
               ADDR=4, READ=5, WRITE=6, STOP=7;
    localparam LDI=0, ADD=1, ADC=2, SUB=3, ANDI=4, XORI=5,
               LD=6, ST=7, JMP=8, JZ=9, JC=10, HALT=11,
               ADDM=12, ORI=13, JNZ=14, NOP=15;

    reg [7:0] a, pc, arg;
    reg [3:0] op;
    reg [2:0] bitno;
    reg c, z, ripple;
    wire last = &bitno;
    assign tx = phase==FETCH ? pc[0] : phase==ADDR ? arg[0] :
                phase==WRITE ? a[0] : 1'b0;

    // One full adder. During fetch, add a single 1 to PC.
    // For subtraction use A + ~operand + 1. C means no borrow.
    wire x = phase==FETCH ? pc[0] : a[0];
    wire operand = phase==READ ? rx : arg[0];
    wire y = phase==FETCH ? 1'b0 : operand ^ (op==SUB);
    wire cin = bitno!=0 ? ripple :
               (phase==FETCH || op==SUB || (op==ADC && c));
    wire sum = x ^ y ^ cin;
    wire cout = (x & y) | ((x ^ y) & cin);
    wire arithmetic = op==ADD || op==ADC || op==SUB || op==ADDM;
    wire result_bit = arithmetic ? sum :
                      op==ANDI ? x & operand :
                      op==XORI ? x ^ operand :
                      op==ORI  ? x | operand : operand;
    wire take = op==JMP || (op==JZ && z) || (op==JC && c) ||
                (op==JNZ && !z);

    always @(posedge clk) begin
        if (reset) begin
            phase <= FETCH;
            bitno <= 0;
            pc <= 0;
            a <= 0;
            c <= 0;
            z <= 1;
            ripple <= 0;
            op <= 0;
            arg <= 0;
        end else begin
            bitno <= bitno + 3'd1; // only parallel increment, control only
            case (phase)
                FETCH: begin
                    pc <= {sum,pc[7:1]};
                    ripple <= cout;
                    if (last) phase <= OPCODE;
                end
                OPCODE: begin
                    op <= {rx,op[3:1]};
                    if (bitno==3) begin
                        bitno <= 0;
                        phase <= ARG;
                    end
                end
                ARG: begin
                    arg <= {rx,arg[7:1]};
                    if (last) begin
                        if (op==HALT) phase <= STOP;
                        else if (op==LD || op==ST || op==ADDM) phase <= ADDR;
                        else phase <= EXEC;
                    end
                end
                ADDR: begin
                    arg <= {1'b0,arg[7:1]};
                    if (last) phase <= op==ST ? WRITE : READ;
                end
                WRITE: begin
                    a <= {a[0],a[7:1]};
                    if (last) phase <= FETCH;
                end
                EXEC, READ: begin
                    arg <= {1'b0,arg[7:1]};
                    if (take) pc <= {arg[0],pc[7:1]};
                    if (op<=XORI || op==LD || op==ADDM || op==ORI) begin
                        a <= {result_bit,a[7:1]};
                        z <= (bitno==0 || z) && !result_bit;
                        ripple <= cout;
                        if (last && arithmetic) c <= cout;
                    end
                    if (last) phase <= FETCH;
                end
                STOP: bitno <= 0;
            endcase
        end
    end
endmodule
`default_nettype wire
