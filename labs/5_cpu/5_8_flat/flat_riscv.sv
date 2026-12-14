/*
This is a draft of the RISC‑V pipeline core.
Four stages have been implemented:
    - fetch,
    - decode,
    - execute,
    - write_back.
The memory stage has not been implemented.



Это черновик конвейерного ядра RISK-V.
в текущей версии реализованы:
   - 4 стадии fetch, decode, run, back write.
   - частично команды регистр-регистр, регистр - константа, 1 команда перехода - beq.
   - простейший 1 битный предсказатель перехода
   - не реализованы команды работы с памятью, по этому нет стадии memory
   - не реализованы команды jal,jalr, auipc, ecall,ebreake
текущей реализации достаточно для выполнения тестовой программы по вычислению чисел Фибоначи
*/

`define OP_R   7'b0110011
`define OP_I1  7'b0010011
`define OP_I2  7'b0000011
`define OP_I3  7'b1110011
`define OP_S   7'b0100011
`define OP_B   7'b1100011
`define OP_J   7'b1101111
`define OP_U   7'b0110111
`define OP_U1  7'b0010111

`define F3_ADD 3'b000
`define F3_XOR 3'b100
`define F3_OR  3'b110
`define F3_AND 3'b111
`define F3_BEQ 3'b000
`define F3_BNE 3'b001


`define F7_ADD 7'b0000000
`define F7_SUB 7'b0000010
`define F7_XOR 7'b0000000
`define  F7_OR 7'b0000000
`define F7_AND 7'b0000000

// ------------ ALU code -----------------------------------
`define ALU_ADD  4'h0
`define ALU_SUB  4'h1
`define ALU_XOR  4'h2
`define ALU_OR   4'h3
`define ALU_AND  4'h4
`define ALU_SLL  4'h5
`define ALU_SRL  4'h6

`define ALU_BEQ  4'h7
`define ALU_BNE  4'h8
`define ALU_BLT  4'h9
`define ALU_BGE  4'hA
`define ALU_BLTU 4'hB
`define ALU_BGEU 4'hC

module flat_riscv
    (
        input  logic             clk,
        input  logic             reset,
        output logic [ 31 : 0 ]  PC,
        input  logic [ 31 : 0 ]  imData,
        output logic [ 31 : 0 ]  test
    );

//----------- decompose the imData -------------------------
    wire  [ 6 : 0 ] opcode_f = imData[  6 :  0 ];
    wire  [ 4 : 0 ] rs1_f    = imData[ 19 : 15 ];
    wire  [ 4 : 0 ] rs2_f    = imData[ 24 : 20 ];
    wire  [ 4 : 0 ] rd_f     = imData[ 11 :  7 ];
    wire  [ 2 : 0 ] fun3_f   = imData[ 14 : 12 ];
    wire  [ 6 : 0 ] fun7_f   = imData[ 31 : 25 ];
    wire  [ 31: 0 ] immI_f   = {{20{imData[31]}}, imData[ 31 : 20 ]};
    wire  [ 31: 0 ] immS_f   = {{20{imData[31]}}, imData[ 31 : 25 ], imData[ 11 : 7 ]};
    wire  [ 31: 0 ] immB_f   = {{19{imData[31]}}, imData[ 31 ], imData[ 7 ],  imData[ 30 : 25 ], imData[ 11 : 8 ], 1'b0};
    wire  [ 31: 0 ] immU_f   = {imData[ 31 : 12], 12'h0};
    wire  [ 31: 0 ] immJ_f   = {imData[20], imData[10:1],imData[11],imData[19:12]};

//------------------- PC -----------------------------------
    logic [ 31 : 0 ] PC_d, PC_e;
    logic [ 31 : 0 ] branchPC;
    logic            branch, branch_d, branch_e  ;
    wire  [ 31 : 0 ] new_PC = (branch | prediction_error) ? branchPC : PC + 32'h4;

    always_ff @( posedge clk )
        if ( reset ) PC <= '0;
        else  PC <= new_PC;

//------------ branch predictor -----------------------------
    logic            error, prediction_error;
    logic [ 31 : 0 ] transfer_addres;
    logic            transfer_probability;

    always_comb begin
        branchPC = PC;
        branch = 1'b0;
   // if found branch
        if (opcode_d == `OP_B) begin
            branchPC = PC_d + immB_d;
            if ( PC_d == transfer_addres ) branch = transfer_probability;   // если ранее были переходы то берем прошлый результат
            else branch = immB_d[31];  // если смещение отрицательное то считаем что переход будет. для теста можно поставить инвнрсию тогда предсказание будет не верным
        end
        // if was mistake prediction branch
        // calc new PC
            if ( prediction_error &  branch_e ) branchPC = PC_e + 32'h4;
            if ( prediction_error & ~branch_e ) branchPC = PC_e + immB_e;
    end
        // write data in branch prediction's  table
    always_ff @(posedge clk)
        if ( opcode_e == `OP_B ) begin
            transfer_addres <= PC_e;
            if ( prediction_error ) transfer_probability <= ~branch_e;
            else                    transfer_probability <=  branch_e;
        end

//---------- control pipeline ------------------------------
    logic stall_f, stall_d, stall_e, stall_wb, stall_PC;
    assign stall_f = branch | prediction_error;
    always_ff @(posedge clk)
        begin
            stall_d  <= stall_f & ~prediction_error ;
            stall_e  <= stall_d & ~prediction_error;
        end

//------------------- RF -----------------------------------
    logic  [  4 : 0 ] a1_rf, a2_rf, a3_rf; // a1_rf, a2_rf - addres fo read from regfile,  a3_rf for write
    logic  [ 31 : 0 ]  regfile [ 31 : 1 ];
    wire   [ 31 : 0 ] d1_rf = (|a1_rf) ? regfile[a1_rf] : '0;
    wire   [ 31 : 0 ] d2_rf = (|a2_rf) ? regfile[a2_rf] : '0;
    logic  [ 31 : 0 ] d3_rf;

    always_ff @(posedge clk)
        if ((|a3_rf) & we_rf)  regfile[a3_rf] <= d3_rf;

//-------- signal for testbench ------------
    assign test = regfile [5'hA];

//------ fetch ----------------------------------------
    logic [ 6 : 0 ] opcode_d, opcode_e;
    logic [ 4 : 0 ] rs1_d, rs2_d, rd_d, rd_e;  // address for operands
    logic [ 2 : 0 ] fun3_d;
    logic [ 6 : 0 ] fun7_d;
    logic [ 31: 0 ] immI_d, immS_d, immB_d, immU_d, immJ_d, immB_e;
    logic [ 03: 0 ] ALU_code, new_ALU_code;

    always_ff @(posedge clk)begin
        if(~reset ) begin
            opcode_d <= stall_f ? '1 : opcode_f;
            rs1_d    <= stall_f ? '0 : rs1_f;
            rs2_d    <= stall_f ? '0 : rs2_f;
            rd_d     <= stall_f ? '0 : rd_f;
            fun3_d   <= fun3_f;
            fun7_d   <= fun7_f;
            immI_d   <= immI_f;
            immS_d   <= immS_f;
            immB_d   <= immB_f;
            immU_d   <= immU_f;
            immJ_d   <= immJ_f;
            PC_d     <= PC;
        end
    end

//-------------- geting data from the registry file --------
    always_comb begin
        a1_rf = '0;
        a2_rf = '0;
        case (opcode_d)
            `OP_R, `OP_B  : begin  a1_rf = rs1_d; a2_rf = rs2_d;  end
            `OP_I1,`OP_I2 : begin  a1_rf = rs1_d;                 end
        endcase
    end

// ------ select the argumens ------------------------------
    logic [  4 : 0 ] rs1_e, rs2_e ;
    logic [ 31 : 0 ] data1, data2 ;

    always_ff @(posedge clk)begin
        case (opcode_d)
            `OP_R,
            `OP_B       : begin data1 <= (( rs1_d === a3_rf) & we_rf ) ? d3_rf : d1_rf;
                                data2 <= (( rs2_d === a3_rf) & we_rf ) ? d3_rf : d2_rf;  end  // bypass
            `OP_I1      : begin data1 <= d1_rf;  data2 <= immI_d; end
            `OP_U       : begin data1 <= immU_d; data2 <= '0;     end
            `OP_U1      : begin data1 <= immU_d; data2 <= PC_d;   end
        endcase
        rd_e <=  rd_d;
        rs1_e <= rs1_d;
        rs2_e <= rs2_d;
        branch_e <= branch;
        PC_e <= PC_d;
        immB_e <= immB_d;
        opcode_e <= opcode_d;
        ALU_code <= new_ALU_code;
    end

//----- choose the action ----------------------------------
    always_comb begin
        new_ALU_code = '1; //`ALU_ADD;
        if (( opcode_d == `OP_U ) | ( opcode_d == `OP_U1 )) new_ALU_code = `ALU_ADD;
        if (  opcode_d == `OP_R )
            case ({fun7_d,fun3_d})
                { `F7_ADD,`F3_ADD } : new_ALU_code = `ALU_ADD;
                { `F7_SUB,`F3_ADD } : new_ALU_code = `ALU_SUB;
                { `F7_XOR,`F3_XOR } : new_ALU_code = `ALU_XOR;
                { `F7_OR,`F3_OR   } : new_ALU_code = `ALU_OR;
                { `F7_AND,`F3_AND } : new_ALU_code = `ALU_AND;
            endcase
        if ( opcode_d == `OP_I1 )
            case (fun3_d)
                { `F3_ADD } : new_ALU_code = `ALU_ADD;
                { `F3_ADD } : new_ALU_code = `ALU_SUB;
                { `F3_XOR } : new_ALU_code = `ALU_XOR;
                { `F3_OR  } : new_ALU_code = `ALU_OR;
                { `F3_AND } : new_ALU_code = `ALU_AND;
            endcase
        if ( opcode_d == `OP_B )
            case (fun3_d)
                { `F3_BEQ } : new_ALU_code = `ALU_BEQ;
                { `F3_BNE } : new_ALU_code = `ALU_BNE;
            endcase
    end

//------------- Execute ----------------------------------------
    logic [ 31 : 0 ] ALU_Result_e, ALU_Result;
    logic [  4 : 0 ] a1_rf_e, a2_rf_e;
    logic            we_rf, we_rf_e;
//------------- Bypass -----------------------------------------
    wire switch1 = (rs1_e === a3_rf) ;
    wire switch2 = (rs2_e === a3_rf) ;
    wire  [ 31 : 0 ] ALU_A1 = ( switch1 ) ? ALU_Result : data1;
    wire  [ 31 : 0 ] ALU_A2 = ( switch2 ) ? ALU_Result : data2;

// ---- test signals -  delete after debug ? ---------------
    wire  [ 31: 0 ] TEST5  = regfile [5'h5];
    wire  [ 31: 0 ] TEST6  = regfile [5'h6];
    wire  [ 31: 0 ] TEST7  = regfile [5'h7];
    wire  [ 31: 0 ] TEST10 = regfile [5'hA];
    wire  [ 31: 0 ] TEST28 = regfile [5'h1C];
    wire  [ 31: 0 ] TEST29 = regfile [5'h1D];

    always_comb begin
       we_rf_e = 1'b0;
       ALU_Result_e = 'x;
       prediction_error = 1'b0;
        case (ALU_code)
            `ALU_ADD  : begin ALU_Result_e = ALU_A1 + ALU_A2; we_rf_e = 1'b1;  end
            `ALU_SUB  : begin ALU_Result_e = ALU_A2 - ALU_A2; we_rf_e = 1'b1;  end
            `ALU_XOR  : begin ALU_Result_e = ALU_A2 ^ ALU_A2; we_rf_e = 1'b1;  end
            `ALU_OR   : begin ALU_Result_e = ALU_A2| ALU_A2;  we_rf_e = 1'b1;  end
            `ALU_AND  : begin ALU_Result_e = ALU_A2 & ALU_A2; we_rf_e = 1'b1;  end
            `ALU_BEQ  : if ((( data1 != data2 ) & branch_e ) | (( data1 == data2 ) & ~branch_e )) prediction_error = 1'b1;
            `ALU_BNE  : if ((( data1 == data2 ) & branch_e ) | (( data1 != data2 ) & ~branch_e )) prediction_error = 1'b1;
        endcase
    end

//------------- Write back ---------------------
    always_ff @(posedge clk) begin
         we_rf <= we_rf_e;
        a3_rf <= rd_e;
        ALU_Result <= ALU_Result_e;
    end
    assign d3_rf = ALU_Result;

endmodule
