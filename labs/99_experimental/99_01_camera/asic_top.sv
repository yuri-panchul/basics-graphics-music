`include "config.svh"

// The top module of the chip for this lab. Its lab_top has the ports
// of a camera interface instead of the usual ones of lab_top, so the
// pins of the chip are these ports.

module asic_top
# (
    parameter clk_mhz = 50
)
(
    input         clk,
    input         rst,

    // The camera: its clock, I2C, synchronization and data

    input         cmos_clk,
    inout         cmos_scl,
    inout         cmos_sda,
    input         cmos_vsync,
    input         cmos_href,
    input         cmos_pclk,
    output        cmos_xclk,
    input  [ 7:0] cmos_db,
    output        cmos_rst_n,
    output        cmos_pwdn,

    // The pixels, 16 bits each

    output [15:0] pdata_o,
    output        hblank,
    output        de_o
);

    lab_top
    # (
        .clk_mhz    ( clk_mhz    )
    )
    i_lab_top
    (
        .clk        ( clk        ),
        .rst        ( rst        ),

        .cmos_clk   ( cmos_clk   ),
        .cmos_scl   ( cmos_scl   ),
        .cmos_sda   ( cmos_sda   ),
        .cmos_vsync ( cmos_vsync ),
        .cmos_href  ( cmos_href  ),
        .cmos_pclk  ( cmos_pclk  ),
        .cmos_xclk  ( cmos_xclk  ),
        .cmos_db    ( cmos_db    ),
        .cmos_rst_n ( cmos_rst_n ),
        .cmos_pwdn  ( cmos_pwdn  ),

        .pdata_o    ( pdata_o    ),
        .hblank     ( hblank     ),
        .de_o       ( de_o       )
    );

endmodule
