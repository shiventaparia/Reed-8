// Check the complete instruction from any FETCH boundary, including all
// externally visible phase lengths and LSB-first transfers. The architectural
// oracle uses byte operations independent of the serial implementation.
module instruction(input wire clk, input wire ignored_rx);
    (* anyconst *) reg [7:0] old_a, old_pc, operand, read_byte;
    (* anyconst *) reg [3:0] opcode;
    (* anyconst *) reg old_c, old_z;
    reg [5:0] cycle = 0;
    always @(posedge clk) cycle <= cycle + 1'b1;
    wire mem = opcode == 6 || opcode == 7 || opcode == 12;
    wire stop = opcode == 11;
    wire [5:0] finish = stop ? 20 : mem ? 36 : 28;
    wire [2:0] p = cycle < 8 ? 0 : cycle < 12 ? 1 : cycle < 20 ? 2 :
        stop ? 7 : !mem ? 3 : cycle < 28 ? 4 : opcode == 7 ? 6 : 5;
    wire [2:0] i = cycle[2:0] - 3'd4;
    wire rx = p == 1 ? opcode[cycle[1:0]] :
              p == 2 ? operand[i] : p == 5 ? read_byte[i] : ignored_rx;
    wire tx_ref = p == 0 ? old_pc[cycle[2:0]] :
                  p == 4 ? operand[i] : p == 6 ? old_a[i] : 0;
    wire tx, c, z;
    wire [2:0] phase, bitno;
    wire [7:0] a, pc;
    // Yosys expose adds observation ports only in the proof model.
    reed8 dut(.clk(clk), .reset(1'b0), .rx(rx), .tx(tx), .phase(phase),
              .a(a), .pc(pc), .c(c), .z(z), .bitno(bitno));

    reg [7:0] new_a, new_pc;
    reg new_c, new_z;
    always @* begin
        new_a = old_a;
        new_c = old_c;
        new_z = old_z;
        new_pc = old_pc + 8'd1;
        case (opcode)
            0: new_a = operand;
            1: {new_c,new_a} = {1'b0,old_a} + operand;
            2: {new_c,new_a} = {1'b0,old_a} + operand + old_c;
            3: begin new_a = old_a - operand; new_c = old_a >= operand; end
            4: new_a = old_a & operand;
            5: new_a = old_a ^ operand;
            6: new_a = read_byte;
            8: new_pc = operand;
            9: if (old_z) new_pc = operand;
            10: if (old_c) new_pc = operand;
            12: {new_c,new_a} = {1'b0,old_a} + read_byte;
            13: new_a = old_a | operand;
            14: if (!old_z) new_pc = operand;
            default: ;
        endcase
        if (opcode <= 6 || opcode == 12 || opcode == 13) new_z = new_a == 0;
    end

    always @* begin
        if (cycle == 0) begin
            assume (phase == 0 && bitno == 0);
            assume ({a,pc,c,z} == {old_a,old_pc,old_c,old_z});
        end
        if (cycle < finish) assert ({phase,tx} == {p,tx_ref});
        if (cycle == finish || (stop && cycle > finish)) begin
            assert (phase == (stop ? 7 : 0) && bitno == 0);
            assert ({a,pc,c,z} == {new_a,new_pc,new_c,new_z});
            if (stop) assert (tx == 0);
        end
    end
endmodule
