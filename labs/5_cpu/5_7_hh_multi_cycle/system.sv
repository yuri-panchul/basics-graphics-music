`include "prog_config.svh"

module system
(
    input  logic        clk,
    input  logic        reset,
    output logic [31:0] RAMAddr,
    output logic [31:0] rRAMData,
    output logic [31:0] wRAMData,
    output logic        we
);


   // wire [31:0] imAddr;     // instruction memory address
    //wire [31:0] imData;     // instruction memory data
    //wire [31:0] wRAMData;   // data for writing to RAM
  //  wire [31:0] rRAMData;   // data read from  RAM
 //   wire [31:0]  Addr;      // addres for RAM
    //wire [31:0] ALUResult;  //
    //wire        we;         // enable write to data memory
  //  wire [31:0] PC;         //
   // assign imData = rRAMData;


    riscvmulti cpu
    (
        .clk        ( clk       ),
        .reset      ( reset     ),
        .Adr        ( RAMAddr   ),
        .MemWrite   ( we        ),
        .WriteData  ( wRAMData  ),
        .ReadData   ( rRAMData  )
    );

    //------------------------------------------------------------------------


    mem
    ram
    (
        .clk ( clk      ),
        .we  ( we       ),
        .a   ( RAMAddr  ),
        .wd  ( wRAMData ),
        .rd  ( rRAMData )
    );

    //------------------------------------------------------------------------


endmodule
