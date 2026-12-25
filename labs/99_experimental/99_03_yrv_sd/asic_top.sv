`include "config.svh"

// The top module of the chip for this lab: the default one from
// scripts/asic/asic_top.sv, but with 8 keys instead of 4, since lab_top
// uses key [7], and with the extra ports of lab_top: the synchronization
// of the graphics, the TMDS clock and the SD card.

module asic_top
# (
    parameter  clk_mhz       = 50,
               w_key         = 8,
               w_sw          = 8,
               w_led         = 8,
               w_digit       = 8,
               w_gpio        = 8,

               screen_width  = 640,
               screen_height = 480,

               w_red         = 4,
               w_green       = 4,
               w_blue        = 4,

               w_x           = $clog2 ( screen_width  ),
               w_y           = $clog2 ( screen_height )
)
(
    input                        clk,
    input                        slow_clk,
    input                        rst,

    // Keys, switches, LEDs

    input        [w_key   - 1:0] key,
    input        [w_sw    - 1:0] sw,
    output logic [w_led   - 1:0] led,

    // A dynamic seven-segment display

    output logic [          7:0] abcdefgh,
    output logic [w_digit - 1:0] digit,

    // Graphics

    input        [w_x     - 1:0] x,
    input        [w_y     - 1:0] y,
    input                        hsync,
    input                        vsync,
    input                        display_on,

    output logic [w_red   - 1:0] red,
    output logic [w_green - 1:0] green,
    output logic [w_blue  - 1:0] blue,

    // Microphone, sound output and UART

    input        [         23:0] mic,
    output       [         15:0] sound,

    input                        uart_rx,
    output                       uart_tx,
    input                        clk_TMDS,

    // General-purpose Input/Output

    inout        [w_gpio  - 1:0] gpio,

    // SD card

    output                       sd_cs,
    output                       sd_mosi,
    input                        sd_miso,
    output                       sd_sclk
);

    lab_top
    # (
        .clk_mhz       ( clk_mhz       ),
        .w_key         ( w_key         ),
        .w_sw          ( w_sw          ),
        .w_led         ( w_led         ),
        .w_digit       ( w_digit       ),
        .w_gpio        ( w_gpio        ),

        .screen_width  ( screen_width  ),
        .screen_height ( screen_height ),

        .w_red         ( w_red         ),
        .w_green       ( w_green       ),
        .w_blue        ( w_blue        )
    )
    i_lab_top
    (
        .clk           ( clk           ),
        .slow_clk      ( slow_clk      ),
        .rst           ( rst           ),

        .key           ( key           ),
        .sw            ( sw            ),

        .led           ( led           ),

        .abcdefgh      ( abcdefgh      ),
        .digit         ( digit         ),

        .x             ( x             ),
        .y             ( y             ),
        .hsync         ( hsync         ),
        .vsync         ( vsync         ),
        .display_on    ( display_on    ),

        .red           ( red           ),
        .green         ( green         ),
        .blue          ( blue          ),

        .mic           ( mic           ),
        .sound         ( sound         ),

        .uart_rx       ( uart_rx       ),
        .uart_tx       ( uart_tx       ),
        .clk_TMDS      ( clk_TMDS      ),

        .gpio          ( gpio          ),

        .sd_cs         ( sd_cs         ),
        .sd_mosi       ( sd_mosi       ),
        .sd_miso       ( sd_miso       ),
        .sd_sclk       ( sd_sclk       )
    );

endmodule
