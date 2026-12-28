`include "config.svh"

// FFT spectrum analyzer.
//
// Microphone -> mic_decimator -> fft_engine -> spectrum_levels
//            -> spectrum_display -> screen
//
// The screen shows the spectrum from 0 to 6400 Hz: 128 bars,
// 50 Hz each, with a blue line every 1000 Hz. The bar height
// is logarithmic, the full screen height is about 84 dB.
//
// The seven-segment display shows the frequency in Hz
// of the loudest bin. Whistle and watch the number.
//
// LED 0 lights up when the microphone signal is too loud
// and gets clipped.

module lab_top
# (
    parameter  clk_mhz       = 50,
               w_key         = 4,
               w_sw          = 8,
               w_led         = 8,
               w_digit       = 8,
               w_gpio        = 100,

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

    output logic [w_red   - 1:0] red,
    output logic [w_green - 1:0] green,
    output logic [w_blue  - 1:0] blue,

    // Microphone, sound output and UART

    input        [         23:0] mic,
    output       [         15:0] sound,

    input                        uart_rx,
    output                       uart_tx,

    // General-purpose Input/Output

    inout        [w_gpio  - 1:0] gpio
);

    //------------------------------------------------------------------------

    assign sound      = '0;
    assign uart_tx    = '1;

    //------------------------------------------------------------------------
    //
    //  Settings
    //
    //------------------------------------------------------------------------

    localparam fft_log2_n     = 8,       // 256-point FFT, 128 bins
               sample_rate_hz = 12_800,  // 128 bins * 50 Hz * 2
               w_fft_data     = 18,      // Fits 18x18 FPGA multipliers
               mic_shift      = 1;       // Microphone gain: smaller is louder

    localparam fft_n          = 2 ** fft_log2_n,
               n_bins         = fft_n / 2,
               w_bin          = fft_log2_n - 1,
               w_fft_in       = w_fft_data - 1,
               w_level        = $clog2 ( screen_height + 1 );

    // The sample rate is derived from the clock, so it is not exact.
    // We calculate the real bin width for the frequency labels.

    localparam sample_period  = clk_mhz * 1_000_000 / sample_rate_hz,
               real_rate_hz   = clk_mhz * 1_000_000 / sample_period,
               bin_hz_q8      = real_rate_hz * 256 / fft_n;

    //------------------------------------------------------------------------
    //
    //  Microphone samples
    //
    //------------------------------------------------------------------------

    wire               sample_valid;
    wire signed [23:0] sample;

    mic_decimator
    # (
        .period       ( sample_period )
    )
    i_decimator
    (
        .clk          ( clk           ),
        .rst          ( rst           ),
        .mic          ( mic           ),
        .sample_valid ( sample_valid  ),
        .sample       ( sample        )
    );

    // Scale the sample and clip it to the FFT input width

    localparam signed [23:0] fft_in_max =   2 ** (w_fft_in - 1) - 1,
                             fft_in_min = - (2 ** (w_fft_in - 1));

    wire signed [23:0] scaled = sample >>> mic_shift;

    wire clip_high = scaled > fft_in_max;
    wire clip_low  = scaled < fft_in_min;

    logic                         fft_in_valid;
    logic signed [w_fft_in - 1:0] fft_in;
    logic                         clipped;

    always_ff @ (posedge clk or posedge rst)
        if (rst)
        begin
            fft_in_valid <= 1'b0;
            fft_in       <= '0;
            clipped      <= 1'b0;
        end
        else
        begin
            fft_in_valid <= sample_valid;

            if (sample_valid)
            begin
                clipped <= clip_high | clip_low;

                if (clip_high)
                    fft_in <= w_fft_in' (fft_in_max);
                else if (clip_low)
                    fft_in <= w_fft_in' (fft_in_min);
                else
                    fft_in <= w_fft_in' (scaled);
            end
        end

    //------------------------------------------------------------------------
    //
    //  FFT
    //
    //------------------------------------------------------------------------

    wire                            bin_valid;
    wire        [w_bin      - 1:0]  bin_index;
    wire signed [w_fft_data - 1:0]  bin_re;
    wire signed [w_fft_data - 1:0]  bin_im;
    wire                            bin_last;

    fft_engine
    # (
        .log2_n     ( fft_log2_n   ),
        .w_data     ( w_fft_data   ),
        .use_window ( 1            )
    )
    i_fft
    (
        .clk        ( clk          ),
        .rst        ( rst          ),
        .in_valid   ( fft_in_valid ),
        .in_sample  ( fft_in       ),
        .out_valid  ( bin_valid    ),
        .out_index  ( bin_index    ),
        .out_re     ( bin_re       ),
        .out_im     ( bin_im       ),
        .out_last   ( bin_last     )
    );

    //------------------------------------------------------------------------
    //
    //  Bar heights
    //
    //------------------------------------------------------------------------

    localparam w_mag = w_fft_data + 1;

    wire                   wr_en;
    wire [w_bin   - 1:0]   wr_bin;
    wire [w_level - 1:0]   wr_level;
    wire                   wr_grid;

    wire                   peak_valid;
    wire [w_bin   - 1:0]   peak_bin;
    wire [w_mag   - 1:0]   peak_mag;
    wire [         15:0]   peak_freq_hz;

    spectrum_levels
    # (
        .n_bins        ( n_bins        ),
        .w_data        ( w_fft_data    ),
        .screen_height ( screen_height ),
        .bin_hz_q8     ( bin_hz_q8     )
    )
    i_levels
    (
        .clk           ( clk           ),
        .rst           ( rst           ),

        .bin_valid     ( bin_valid     ),
        .bin_index     ( bin_index     ),
        .bin_re        ( bin_re        ),
        .bin_im        ( bin_im        ),
        .bin_last      ( bin_last      ),

        .wr_en         ( wr_en         ),
        .wr_bin        ( wr_bin        ),
        .wr_level      ( wr_level      ),
        .wr_grid       ( wr_grid       ),

        .peak_valid    ( peak_valid    ),
        .peak_bin      ( peak_bin      ),
        .peak_mag      ( peak_mag      ),
        .peak_freq_hz  ( peak_freq_hz  )
    );

    //------------------------------------------------------------------------
    //
    //  Graphics
    //
    //------------------------------------------------------------------------

    spectrum_display
    # (
        .screen_width  ( screen_width  ),
        .screen_height ( screen_height ),
        .w_red         ( w_red         ),
        .w_green       ( w_green       ),
        .w_blue        ( w_blue        ),
        .n_bins        ( n_bins        )
    )
    i_display
    (
        .clk           ( clk           ),
        .rst           ( rst           ),

        .wr_en         ( wr_en         ),
        .wr_bin        ( wr_bin        ),
        .wr_level      ( wr_level      ),
        .wr_grid       ( wr_grid       ),

        .x             ( x             ),
        .y             ( y             ),
        .red           ( red           ),
        .green         ( green         ),
        .blue          ( blue          )
    );

    //------------------------------------------------------------------------
    //
    //  The frequency of the loudest bin on the seven-segment display
    //
    //------------------------------------------------------------------------

    // Show the frequency only when the peak is well above the noise

    localparam peak_threshold = 64;

    // Binary to decimal conversion using the "double dabble" algorithm:
    // shift the bits in one by one; before each shift
    // add 3 to every decimal digit that is 5 or more.

    function [19:0] bin_to_bcd (input [15:0] value);

        logic [35:0] s;

        s = { 20'b0, value };

        for (int i = 0; i < 16; i ++)
        begin
            for (int d = 0; d < 5; d ++)
                if (s [16 + d * 4 +: 4] >= 4'd5)
                    s [16 + d * 4 +: 4] = s [16 + d * 4 +: 4] + 4'd3;

            s = s << 1;
        end

        bin_to_bcd = s [35:16];

    endfunction

    logic [19:0] freq_bcd;

    always_ff @ (posedge clk or posedge rst)
        if (rst)
            freq_bcd <= '0;
        else if (peak_valid)
            freq_bcd <= peak_mag >= peak_threshold ?
                            bin_to_bcd (peak_freq_hz) : '0;

    localparam w_number = w_digit * 4;

    seven_segment_display
    # (
        .w_digit  ( w_digit             ),
        .clk_mhz  ( clk_mhz             )
    )
    i_7segment
    (
        .clk      ( clk                 ),
        .rst      ( rst                 ),
        .number   ( w_number' (freq_bcd) ),
        .dots     ( '0                  ),
        .abcdefgh ( abcdefgh            ),
        .digit    ( digit               )
    );

    //------------------------------------------------------------------------
    //
    //  LED 0: the microphone signal is clipped.
    //  It stays on for about 0.1 second to be visible.
    //
    //------------------------------------------------------------------------

    localparam clip_hold = sample_rate_hz / 10,
               w_hold    = $clog2 ( clip_hold + 1 );

    logic [w_hold - 1:0] clip_cnt;

    always_ff @ (posedge clk or posedge rst)
        if (rst)
            clip_cnt <= '0;
        else if (fft_in_valid)
        begin
            if (clipped)
                clip_cnt <= w_hold' (clip_hold);
            else if (clip_cnt != '0)
                clip_cnt <= clip_cnt - 1'd1;
        end

    always_comb
    begin
        led     = '0;
        led [0] = clip_cnt != '0;
    end

endmodule
