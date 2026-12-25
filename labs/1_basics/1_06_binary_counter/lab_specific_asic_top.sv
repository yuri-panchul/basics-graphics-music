`include "config.svh"

module lab_specific_asic_top
# (
    parameter clk_mhz = 50,
              w_key   = 1,
              w_led   = 8
)
(
    input                        clk,
    input                        rst,

    input        [w_key   - 1:0] key,
    output logic [w_led   - 1:0] led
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
        .clk_mhz   ( clk_mhz ),
        .w_key     ( w_key   ),
        .w_sw      ( w_key   ),
        .w_led     ( w_led   ),
        .w_digit   ( 1       ),
        .w_gpio    ( 1       )
    )
    i_lab_top
    (
        // verilator lint_off PINCONNECTEMPTY

        .clk       ( clk           ),
        .slow_clk  ( clk           ),
        .rst       ( rst           ),
        .key       ( debounced_key ),
        .sw        ( debounced_key ),
        .led       ( led           ),

        .abcdefgh  (               ),
        .digit     (               ),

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
