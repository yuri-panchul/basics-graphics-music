//
//  schoolRISCV - small RISC-V CPU
//
//  Originally based on Sarah L. Harris MIPS CPU
//  & schoolMIPS project.
//
//  Copyright (c) 2017-2020 Stanislav Zhelnio & Aleksandr Romanov.
//
//  Modified in 2024 by Yuri Panchul & Mike Kuskov
//  for systemverilog-homework project.
//

`include "prog_config.svh"

module tb;

    logic        clk;
    logic        rst;
    wire  [31:0] wRAMData;   // data for writing to RAM
    wire  [31:0] rRAMData;   // data read from  RAM
    wire  [31:0] RAMAddr;    // addres for RAM
    wire  [31:0] ALUResult;  //
    wire         we;         // enable write to data memory

    system cpu_multi_cycle
    (
        .clk        (clk),
        .reset      (rst),
        .RAMAddr    (RAMAddr),
        .rRAMData   (rRAMData),
        .wRAMData   (wRAMData),
        .we         (we)
    );

    //------------------------------------------------------------------------

    initial
    begin
        clk = 1'b0;

        forever
            # 5 clk = ~ clk;
    end

    //------------------------------------------------------------------------

    initial
    begin
        rst <= 1'bx;
        repeat (2) @ (posedge clk);
        rst <= 1'b1;
        repeat (2) @ (posedge clk);
        rst <= 1'b0;
    end

    //------------------------------------------------------------------------

    `ifdef MODEL_TECH
        `define STOP_OR_FINISH $stop
    `else
        `define STOP_OR_FINISH $finish
    `endif

    //------------------------------------------------------------------------

    initial
    begin
        `ifdef __ICARUS__
            // Uncomment the following `define
            // to generate a VCD file and analyze it using GTKwave

            $dumpvars;
        `endif

        @ (negedge rst);

        repeat (1000)
        begin
            @ (posedge clk);

            `ifdef USE_RISCVTEST_HEX

                if (we)
                begin
                    if(RAMAddr === 32'h64 &  wRAMData === 32'h19)
                    begin
                        @(posedge clk)
                        $display ("Simulation succeeded");
                        `STOP_OR_FINISH;
                    end
                    else if (RAMAddr !== 32'h60)
                    begin
                        $display ("Simulation failed");
                        `STOP_OR_FINISH;
                    end
                end

            `else

                if (  wRAMData == 32'h00213d05    // Fibonacci
                    | wRAMData == 32'h1c8cfc00 )  // Factorial
                begin
                    $display ("%s PASS", `__FILE__);
                    `STOP_OR_FINISH;
                end

            `endif // `ifdef USE_RISCVTEST_HEX

        end

        $display ("%s FAIL: none of expected register values occured",
            `__FILE__);

        `STOP_OR_FINISH;
    end

    //------------------------------------------------------------------------

    int unsigned cycle = 0;
    bit was_rst = 1'b0;

    logic [31:0] prev_RAMAddr;
    logic [31:0] prev_rRAMData;

    always @ (posedge clk)
    begin
        $write ("cycle %5d", cycle ++);

        if (rst)
        begin
            $write (" rst");
            was_rst <= 1'b1;
        end
        else
        begin
            $write ("    ");
        end

        if (RAMAddr !== prev_RAMAddr)
            $write (" %h", RAMAddr);
        else
            $write ("         ");

      /*  if (was_rst & ~ rst & ~ we & $isunknown (rRAMData))
        begin
            $display ("%s FAIL: fetched instruction at address %x contains Xs: %x",
                `__FILE__, RAMAddr, rRAMData);
             @(posedge clk);
            `STOP_OR_FINISH;
        end
*/
        if (rRAMData !== prev_rRAMData)
            $write (" %h", rRAMData);
        else
            $write ("         ");

        if (we)
        begin
            $write (" we %h", wRAMData);
        end
        else
        begin
            $write ("   ");
        end


        prev_RAMAddr  <= RAMAddr;
        prev_rRAMData <= rRAMData;

        $display;
    end

endmodule
