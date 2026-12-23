`timescale 1ns/1ps
`default_nettype none
// External synchronous FPGA companion. This module is never part of the die.
// sys_clk = 10 MHz. All host inputs are synchronous to sys_clk. Hold host_reset
// while loading ROM and optional RAM. Memory persists across warm resets.
module reed8_host(
    input wire sys_clk, host_reset,
    input wire load_rom, load_ram,
    input wire [7:0] load_addr,
    input wire [11:0] load_data,
    input wire [7:0] port_in,
    output reg [7:0] port_out,
    output reg port_valid, stopped,
    output reg chip_clk, chip_reset, rx,
    input wire tx,
    input wire [2:0] phase
);
    reg [11:0] rom [0:255];
    reg [7:0] ram [0:254];
    reg [3:0] tick;
    reg [2:0] last_phase, next_bit;
    reg [7:0] pc, addr, data, sample;
    reg response, commit;

    wire [2:0] pos = phase == last_phase ? next_bit : 3'd0;
    wire [11:0] word = rom[pc];
    wire [7:0] read_value = addr == 255 ? port_in : ram[addr];

    always @(posedge sys_clk) begin
        port_valid <= 0;
        if (host_reset) begin
            if (load_rom) rom[load_addr] <= load_data;
            if (load_ram && load_addr != 255) ram[load_addr] <= load_data[7:0];
            tick <= 0;
            chip_clk <= 0;
            chip_reset <= 1;
            response <= 0;
            rx <= 0;
            next_bit <= 0;
            last_phase <= 7;
            pc <= 0;
            addr <= 0;
            data <= 0;
            sample <= 0;
            commit <= 0;
            port_out <= 0;
            stopped <= 0;
        end else begin
            tick <= tick == 9 ? 0 : tick + 1'b1;
            case (tick)
                0: begin
                    chip_clk <= 1;
                    // Only commit after all eight bits and the transfer edge.
                    if (commit) begin
                        if (addr == 255) begin
                            port_out <= data;
                            port_valid <= 1;
                        end else ram[addr] <= data;
                    end
                    commit <= 0;
                end
                3: begin
                    // 300 ns after the rise, capture the next CPU transfer.
                    last_phase <= phase;
                    next_bit <= pos + 1'b1;
                    response <= 0;
                    case (phase)
                        0: pc[pos] <= tx;
                        1: response <= word[8+pos];
                        2: response <= word[pos];
                        4: addr[pos] <= tx;
                        5: begin
                            if (pos == 0) sample <= read_value;
                            response <= pos == 0 ? read_value[0] : sample[pos];
                        end
                        6: begin
                            data[pos] <= tx;
                            commit <= pos == 7;
                        end
                        7: stopped <= 1;
                        default: ;
                    endcase
                end
                5: begin
                    chip_clk <= 0;
                    chip_reset <= 0;
                    rx <= response;
                end
                default: ;
            endcase
        end
    end
endmodule
`default_nettype wire
