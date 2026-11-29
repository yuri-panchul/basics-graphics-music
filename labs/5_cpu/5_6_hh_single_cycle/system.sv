`include "prog_config.svh"

module system
(
    input  logic        clk,
    input  logic        reset,
    output logic [31:0] imAddr,
    output logic [31:0] imData,
    output logic [31:0] ALUResult,
    output logic [31:0] wRAMData,
    output logic        we
);


   // wire [31:0] imAddr;     // instruction memory address
    //wire [31:0] imData;     // instruction memory data
    //wire [31:0] wRAMData;   // data for writing to RAM
    wire [31:0] rRAMData;   // data read from  RAM
    wire [31:0] dAddr;      // addres for RAM
    //wire [31:0] ALUResult;  //
    //wire        we;         // enable write to data memory
    wire [31:0] PC;         //


    riscvsingle cpu
    (
        .clk        ( clk       ),
        .reset      ( reset     ),
        .PC         ( PC        ),
        .Instr      ( imData    ) ,
        .MemWrite   ( we        ),
        .ALUResult  ( ALUResult ),
        .WriteData  ( wRAMData  ),
        .ReadData   ( rRAMData  )
    );

    //------------------------------------------------------------------------

    assign imAddr = PC >> 2;

    instruction_rom
    # (
        .SIZE (`INSTRUCTION_ROM_DEPTH),
        .NAME (`PROGRAM_FILE_NAME)
    )
    i_rom
    (
        .a  ( imAddr ),
        .rd ( imData )
    );

    //------------------------------------------------------------------------

    assign dAddr = ALUResult;

    dmem i_dmem
    (
        .clk ( clk      ),
        .we  ( we       ),
        .a   ( dAddr    ),
        .wd  ( wRAMData ),
        .rd  ( rRAMData )
    );

endmodule
