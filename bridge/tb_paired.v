`timescale 1ns/1ps
`default_nettype none
module tb_paired;
  reg clk=0, req=0, rst_n=0, upper=0, readout=0, flip_phase=0, block_halt=0;
  reg [3:0] nibble=0;
  wire [7:0] data, drive, oe;
  wire [2:0] phase;
  wire tx, stopped, diagnostic;
  wire [7:0] sense={stopped & !block_halt,phase^{2'b0,flip_phase},tx,3'b0};
  wire cpu_clk=oe[0] && drive[0];
  wire cpu_reset=!oe[1] || drive[1];
  wire cpu_rx=oe[2] && drive[2];
  integer edges, resets, id, n, words, j, k, total=0;
  reg [23:0] word;
  reg [7:0] sample_byte;
  reg quick;
  always #5 clk=~clk;
  tt_um_edgeweave controller(.clk(clk),.ena(1'b1),.rst_n(rst_n),
    .ui_in({1'b0,readout,upper,req,nibble}),.uo_out(data),
    .uio_in(sense),.uio_out(drive),.uio_oe(oe));
  reed8_chip processor(.clk(cpu_clk),.reset(cpu_reset),.rx(cpu_rx),
    .tx(tx),.phase(phase),.halted(stopped),
    .diag_capture(1'b0),.diag_shift(1'b0),.diag_in(1'b0),.diag_out(diagnostic));
  always @(posedge cpu_clk)
    if(cpu_reset) resets=resets+1; else edges=edges+1;
  always @(negedge clk)
    if(rst_n && oe!==0 && oe!==7) $fatal(1,"unexpected pin direction");

  task send(input [3:0] x);
    integer timeout;
    begin
      @(negedge clk); nibble=x; #2; req=~req;
      timeout=0;
      while(data[5]!==req && timeout<20) begin @(negedge clk); timeout=timeout+1; end
      if(data[5]!==req || data[3:0]!==0) $fatal(1,"bad host acknowledgment");
    end
  endtask
  task run_image(input [7:0] expected,input integer inject);
    integer timeout,i;
    reg [7:0] actual;
    begin
      flip_phase=(inject==1); block_halt=(inject==2);
      edges=0; resets=0; send(3);
      if(data[4]!==1) $fatal(1,"missing busy");
      timeout=0;
      while(data[4]===1 && timeout<3000) begin @(negedge clk); timeout=timeout+1; end
      if(oe!==0 || data[4]!==0 || data[3:0] !== (inject==0 ? 4'h1 : 4'h8))
        $fatal(1,"end state input %d injection %d status %h",n,inject,data);
      if(resets!=1) $fatal(1,"expected one reset edge");
      if(inject==0) begin
        if(edges!=120 || stopped!==1) $fatal(1,"invalid CPU timing %d",edges);
        readout=1; upper=0; #1; sample_byte[3:0]=data[3:0];
        upper=1; #1; sample_byte[7:4]=data[3:0]; readout=0; upper=0;
        for(i=0;i<8;i=i+1) actual[i]=sample_byte[7-i];
        if(actual!==expected) $fatal(1,"got %h expected %h",actual,expected);
      end else if(edges!=(inject==1 ? 0 : 120)) $fatal(1,"wrong failure boundary");
    end
  endtask
  initial begin
    quick=$test$plusargs("quick");
    id=$fopen("stream.txt","r");
    repeat(6) @(negedge clk); rst_n=1;
    send(4); send(0); send(0);
    for(n=0;n<256;n=n+1) begin
      if($fscanf(id,"%d",words)!=1 || words>256) $fatal(1,"bad image");
      if(quick && !(n==0 || n==1 || n==5 || n==85 || n==170 || n==255)) begin
        for(j=0;j<words;j=j+1) if($fscanf(id,"%h",word)!=1) $fatal(1,"bad word");
      end else begin
        send(0);
        for(j=0;j<words;j=j+1) begin
          if($fscanf(id,"%h",word)!=1) $fatal(1,"bad word");
          send(1);
          for(k=5;k>=0;k=k-1) send(word[k*4+:4]);
        end
        send(2);
        run_image(n+1,0); total=total+1;
      end
    end
    run_image(0,1); run_image(0,2); run_image(0,0);
    $display("PASS EdgeWeave -> Reed-8 on 8 pins, %0d inputs, phase and HALT faults, clean retry",total);
    $finish;
  end
endmodule
`default_nettype wire
