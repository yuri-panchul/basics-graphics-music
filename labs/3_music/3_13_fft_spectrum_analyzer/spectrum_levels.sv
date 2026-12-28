`include "config.svh"

// Turns the FFT bins into bar heights in pixels.
//
// A five-stage pipeline processes one bin per clock cycle:
//
// Stage 0. The absolute values of the real and imaginary parts.
//
// Stage 1. The magnitude. Instead of sqrt (re ** 2 + im ** 2) we use
//          the "alpha max plus beta min" approximation:
//          max (|re|, |im|) + 3 / 8 * min (|re|, |im|), the error is below 7%.
//          This stage also finds the bin with the largest magnitude
//          and marks the bins where the frequency grid lines go.
//
// Stage 2. The logarithm. A spectrum analyzer usually shows decibels.
//          We take log2 of the magnitude: the integer part is the position
//          of the leading one, the fraction is the next three bits.
//          One unit of log2 is about 6 dB.
//
// Stage 3. The bar height: the logarithm scaled to the screen height.
//
// Stage 4. The falling bars. A bar goes up at once, but falls down slowly,
//          by "decay" pixels per frame. This makes the picture
//          less flickering. We keep the bar heights in a memory.

module spectrum_levels
# (
    parameter n_bins        = 128,
              w_bin         = $clog2 ( n_bins ),
              w_data        = 18,
              screen_height = 480,
              w_level       = $clog2 ( screen_height + 1 ),

              bin_hz_q8     = 50 * 256, // The bin width in Hz multiplied by 256
              grid_hz       = 1000,     // The step of the frequency grid lines

              floor_log2    = 1,  // Magnitudes below 2 ** floor_log2 are not shown
              top_log2      = 15, // Magnitude 2 ** top_log2 is the full height

              decay         = ( screen_height + 31 ) / 32,  // Pixels per frame

              w_mag         = w_data + 1
)
(
    input                               clk,
    input                               rst,

    // The FFT bins

    input                               bin_valid,
    input        [w_bin         - 1:0]  bin_index,
    input  signed [w_data       - 1:0]  bin_re,
    input  signed [w_data       - 1:0]  bin_im,
    input                               bin_last,

    // Bars to the display memory

    output logic                        wr_en,
    output logic [w_bin         - 1:0]  wr_bin,
    output logic [w_level       - 1:0]  wr_level,
    output logic                        wr_grid,

    // The bin with the largest magnitude, the DC bin 0 is skipped

    output logic                        peak_valid,
    output logic [w_bin         - 1:0]  peak_bin,
    output logic [w_mag         - 1:0]  peak_mag,
    output logic [               15:0]  peak_freq_hz
);

    //------------------------------------------------------------------------
    //
    //  Stage 0: absolute values
    //
    //  The bins come straight from the FFT memory output,
    //  so we register them before doing anything else.
    //
    //------------------------------------------------------------------------

    function [w_data - 1:0] abs_value (input signed [w_data - 1:0] v);
        abs_value = v < 0 ? - v : v;
    endfunction

    logic                  valid_0, last_0;
    logic [w_bin  - 1:0]   index_0;
    logic [w_data - 1:0]   abs_re, abs_im;

    always_ff @ (posedge clk or posedge rst)
        if (rst)
            valid_0 <= 1'b0;
        else
            valid_0 <= bin_valid;

    always_ff @ (posedge clk)
        if (bin_valid)
        begin
            index_0 <= bin_index;
            last_0  <= bin_last;
            abs_re  <= abs_value (bin_re);
            abs_im  <= abs_value (bin_im);
        end

    //------------------------------------------------------------------------
    //
    //  Stage 1: magnitude, peak and grid
    //
    //------------------------------------------------------------------------

    wire [w_data - 1:0] abs_max = abs_re > abs_im ? abs_re : abs_im;
    wire [w_data - 1:0] abs_min = abs_re > abs_im ? abs_im : abs_re;

    wire [w_mag  - 1:0] mag
        = w_mag' (abs_max) + (abs_min >> 2) + (abs_min >> 3);

    //------------------------------------------------------------------------

    // The grid line goes to the first bin with a frequency
    // at or above 1000 Hz, 2000 Hz and so on.

    localparam grid_q8 = grid_hz * 256;

    wire  [31:0] bin_freq_q8 = index_0 * bin_hz_q8;
    logic [31:0] next_grid_q8;

    //------------------------------------------------------------------------

    logic                 valid_1, last_1, grid_1;
    logic [w_bin - 1:0]   index_1;
    logic [w_mag - 1:0]   mag_1;

    always_ff @ (posedge clk or posedge rst)
        if (rst)
            valid_1 <= 1'b0;
        else
            valid_1 <= valid_0;

    always_ff @ (posedge clk)
        if (valid_0)
        begin
            index_1 <= index_0;
            last_1  <= last_0;
            mag_1   <= mag;

            if (index_0 == '0)
            begin
                grid_1       <= 1'b0;
                next_grid_q8 <= grid_q8;
            end
            else if (bin_freq_q8 >= next_grid_q8)
            begin
                grid_1       <= 1'b1;
                next_grid_q8 <= next_grid_q8 + grid_q8;
            end
            else
            begin
                grid_1       <= 1'b0;
            end
        end

    //------------------------------------------------------------------------

    logic [w_bin - 1:0] max_bin;
    logic [w_mag - 1:0] max_mag;

    wire new_max = mag_1 > max_mag;

    always_ff @ (posedge clk)
        if (valid_1)
        begin
            if (index_1 == '0)
            begin
                max_bin <= '0;
                max_mag <= '0;
            end
            else if (new_max)
            begin
                max_bin <= index_1;
                max_mag <= mag_1;
            end
        end

    always_ff @ (posedge clk or posedge rst)
        if (rst)
        begin
            peak_valid <= 1'b0;
            peak_bin   <= '0;
            peak_mag   <= '0;
        end
        else
        begin
            peak_valid <= valid_1 & last_1;

            if (valid_1 & last_1)
            begin
                peak_bin <= new_max ? index_1 : max_bin;
                peak_mag <= new_max ? mag_1   : max_mag;
            end
        end

    assign peak_freq_hz = 16' ((peak_bin * bin_hz_q8) >> 8);

    //------------------------------------------------------------------------
    //
    //  Stage 2: logarithm
    //
    //------------------------------------------------------------------------

    localparam w_msb = $clog2 (w_mag),
               w_log = w_msb + 3;  // log2 with three fraction bits

    function [w_log - 1:0] log2_approx (input [w_mag - 1:0] m);

        logic [w_msb - 1:0] msb;
        logic [w_mag - 1:0] normalized;

        // Find the leading one

        msb = '0;

        for (int i = 1; i < w_mag; i ++)
            if (m [i])
                msb = w_msb' (i);

        // Shift the leading one to the top bit,
        // the next three bits are the fraction

        normalized  = m << (w_mag - 1 - msb);
        log2_approx = { msb, normalized [w_mag - 2 -: 3] };

    endfunction

    logic                 valid_2, last_2, grid_2;
    logic [w_bin - 1:0]   index_2;
    logic [w_log - 1:0]   log_2;

    always_ff @ (posedge clk or posedge rst)
        if (rst)
            valid_2 <= 1'b0;
        else
            valid_2 <= valid_1;

    always_ff @ (posedge clk)
        if (valid_1)
        begin
            index_2 <= index_1;
            last_2  <= last_1;
            grid_2  <= grid_1;
            log_2   <= log2_approx (mag_1);
        end

    //------------------------------------------------------------------------
    //
    //  Stage 3: bar height
    //
    //------------------------------------------------------------------------

    // height = (log - floor) * screen_height / (top - floor).
    // We avoid the division: multiply by a constant and shift right.

    localparam floor_q = floor_log2 * 8,
               range_q = ( top_log2 - floor_log2 ) * 8,
               scale   = ( screen_height * 1024 + range_q / 2 ) / range_q;

    wire [w_log - 1:0] above_floor
        = log_2 > w_log' (floor_q) ? log_2 - w_log' (floor_q) : '0;

    wire [31:0] height_wide = ( above_floor * scale ) >> 10;

    wire [w_level - 1:0] height
        = height_wide > screen_height ? w_level' (screen_height)
                                      : w_level' (height_wide);

    logic                   valid_3, last_3, grid_3;
    logic [w_bin   - 1:0]   index_3;
    logic [w_level - 1:0]   height_3;

    always_ff @ (posedge clk or posedge rst)
        if (rst)
            valid_3 <= 1'b0;
        else
            valid_3 <= valid_2;

    always_ff @ (posedge clk)
        if (valid_2)
        begin
            index_3  <= index_2;
            last_3   <= last_2;
            grid_3   <= grid_2;
            height_3 <= height;
        end

    //------------------------------------------------------------------------
    //
    //  Stage 4: falling bars
    //
    //------------------------------------------------------------------------

    // The memory with the bar heights from the previous frame.
    // We read the bin in stage 2, so the old height comes in stage 3,
    // together with the new height. Each bin is visited once per frame,
    // so reading and writing never use the same address at the same time.

    logic [w_level - 1:0] level_mem [0:n_bins - 1];
    logic [w_level - 1:0] old_level;
    logic [w_level - 1:0] new_level;

    always_ff @ (posedge clk)
    begin
        if (valid_3)
            level_mem [index_3] <= new_level;

        old_level <= level_mem [index_2];
    end

    // The memory is not initialized, so we ignore it in the first frame

    logic have_history;

    always_ff @ (posedge clk or posedge rst)
        if (rst)
            have_history <= 1'b0;
        else if (valid_3 & last_3)
            have_history <= 1'b1;

    wire [w_level - 1:0] decayed
        = have_history & old_level > w_level' (decay)
              ? old_level - w_level' (decay) : '0;

    assign new_level = height_3 > decayed ? height_3 : decayed;

    //------------------------------------------------------------------------

    assign wr_en    = valid_3;
    assign wr_bin   = index_3;
    assign wr_level = new_level;
    assign wr_grid  = grid_3;

endmodule
