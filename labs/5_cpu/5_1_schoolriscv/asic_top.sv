`include "config.svh"

module asic_top
# (
    parameter clk_mhz = 80,
              w_key   = 4,
              w_led   = 8,
              w_digit = 8
)
(
    input                  clk,
    input                  slow_clk,
    input                  rst,

    input  [w_key   - 1:0] key,
    output [w_led   - 1:0] led,

    output [          7:0] abcdefgh,
    output [w_digit - 1:0] digit
);

    wire [w_key - 1:0] debounced_key;

      sync_and_debounce
    # (.w (w_key), .depth (8))
    i_sync_and_debounce
    (
        .clk    ( clk           ),
        .reset  ( rst           ),
        .sw_in  ( key           ),
        .sw_out ( debounced_key )
    );

    lab_top
    # (
        .clk_mhz ( clk_mhz ),
        .w_key   ( w_key   ),
        .w_led   ( w_led   ),
        .w_digit ( w_digit )
    )
    i_lab_top
    (
        // verilator lint_off PINCONNECTEMPTY

        .clk       ( clk           ),
        .slow_clk  ( slow_clk      ),
        .rst       ( rst           ),
        .key       ( debounced_key ),
        .sw        ( '0            ),
        .led       ( led           ),

        .abcdefgh  ( abcdefgh      ),
        .digit     ( digit         ),

        .x         ( '0            ),
        .y         ( '0            ),

        .red       (               ),
        .green     (               ),
        .blue      (               ),

        .uart_rx   ( '1            ),
        .uart_tx   (               ),

        .mic       ( '0            ),
        .sound     (               ),

        .gpio      (               )

        // verilator lint_on PINCONNECTEMPTY
    );

endmodule
