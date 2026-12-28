`include "config.svh"

// Draws the spectrum as vertical bars, one bar per FFT bin.
//
// The bar heights are stored in a memory. spectrum_levels writes
// into it once per frame, and the display logic reads it
// for every pixel, using the x coordinate to choose the bin.
//
// The bar width is screen_width / n_bins pixels, rounded down.
// For example, 128 bins on a 640-pixel screen are 5 pixels wide:
// 4 pixels for the bar and 1 pixel for the gap between the bars.
// If the screen is narrower than n_bins, we show only the lower bins.
//
// The colors: green at the bottom, yellow in the middle, red at the top.
// A thin blue line marks every 1000 Hz.

module spectrum_display
# (
    parameter screen_width  = 640,
              screen_height = 480,
              w_red         = 4,
              w_green       = 4,
              w_blue        = 4,
              w_x           = $clog2 ( screen_width  ),
              w_y           = $clog2 ( screen_height ),

              n_bins        = 128,
              w_bin         = $clog2 ( n_bins ),
              w_level       = $clog2 ( screen_height + 1 )
)
(
    input                        clk,
    input                        rst,

    // Write port from spectrum_levels

    input                        wr_en,
    input        [w_bin   - 1:0] wr_bin,
    input        [w_level - 1:0] wr_level,
    input                        wr_grid,

    // Graphics

    input        [w_x     - 1:0] x,
    input        [w_y     - 1:0] y,

    output logic [w_red   - 1:0] red,
    output logic [w_green - 1:0] green,
    output logic [w_blue  - 1:0] blue
);

    //------------------------------------------------------------------------
    //
    //  Geometry
    //
    //------------------------------------------------------------------------

    localparam bar_px_raw  = screen_width / n_bins,
               bar_px      = bar_px_raw == 0 ? 1 : bar_px_raw,
               n_shown_raw = screen_width / bar_px,
               n_shown     = n_shown_raw < n_bins ? n_shown_raw : n_bins,
               x_start     = ( screen_width - n_shown * bar_px ) / 2,
               x_end       = x_start + n_shown * bar_px,

               // To divide by bar_px we multiply by 2 ** 16 / bar_px,
               // rounded up, and shift right by 16 bits.
               // This is exact for x below 2 ** 16 / bar_px.

               reciprocal  = ( 2 ** 16 + bar_px - 1 ) / bar_px;

    wire                in_area = x >= x_start && x < x_end;
    wire  [w_x   - 1:0] x_rel   = x - w_x' (x_start);

    wire  [31:0]        bin_wide = ( x_rel * reciprocal ) >> 16;
    wire  [w_bin - 1:0] bin      = w_bin' (bin_wide);

    // The position of the pixel inside the bar

    wire  [31:0]        pos      = x_rel - bin_wide * bar_px;

    wire                gap      = bar_px >= 3 && pos == bar_px - 1;
    wire                first_px = pos == 0;

    //------------------------------------------------------------------------
    //
    //  Memory: { grid, level } for each bin
    //
    //------------------------------------------------------------------------

    logic [w_level:0] mem [0:n_bins - 1];
    logic [w_level:0] rd_data;

    always_ff @ (posedge clk)
    begin
        if (wr_en)
            mem [wr_bin] <= { wr_grid, wr_level };

        rd_data <= mem [bin];
    end

    //------------------------------------------------------------------------
    //
    //  The memory output comes one clock cycle later,
    //  so we delay the other signals by one cycle too.
    //
    //------------------------------------------------------------------------

    logic             in_area_d, gap_d, first_px_d;
    logic [w_y - 1:0] y_d;

    always_ff @ (posedge clk or posedge rst)
        if (rst)
        begin
            in_area_d  <= 1'b0;
            gap_d      <= 1'b0;
            first_px_d <= 1'b0;
            y_d        <= '0;
        end
        else
        begin
            in_area_d  <= in_area;
            gap_d      <= gap;
            first_px_d <= first_px;
            y_d        <= y;
        end

    wire [w_level - 1:0] level = rd_data [w_level - 1:0];
    wire                 grid  = rd_data [w_level];

    //------------------------------------------------------------------------
    //
    //  Colors
    //
    //------------------------------------------------------------------------

    localparam w_sum = ( w_y > w_level ? w_y : w_level ) + 1;

    // The bar takes the rows from screen_height - level to screen_height - 1

    wire [w_sum - 1:0] y_plus_level = w_sum' (y_d) + w_sum' (level);

    wire in_screen = in_area_d && y_d < screen_height;

    wire bar_pixel
        = in_screen && ! gap_d && y_plus_level >= w_sum' (screen_height);

    wire grid_pixel  = in_screen && grid && first_px_d;

    wire red_zone    = y_d < screen_height / 4;
    wire yellow_zone = y_d < screen_height / 2;

    localparam [w_blue - 1:0] dim_blue = 1 << (w_blue - 1);

    always_comb
    begin
        red   = '0;
        green = '0;
        blue  = '0;

        if (bar_pixel)
        begin
            if (red_zone)
            begin
                red   = '1;
            end
            else if (yellow_zone)
            begin
                red   = '1;
                green = '1;
            end
            else
            begin
                green = '1;
            end
        end
        else if (grid_pixel)
        begin
            blue = dim_blue;
        end
    end

endmodule
