`include "config.svh"

// Radix-2 decimation-in-time Fast Fourier Transform (FFT).
//
// The engine works in a loop with three phases:
//
// 1. Capture. Collect n = 2 ** log2_n real samples. Each sample is
//    multiplied by the Hann window and written into the memory
//    at the bit-reversed address. The real part is the sample,
//    the imaginary part is zero.
//
// 2. FFT. Run log2_n stages of n / 2 butterflies each. The FFT is computed
//    in place: a butterfly reads two values from the memory and writes
//    two results back to the same addresses. There is one butterfly unit,
//    and it handles one butterfly in six clock cycles:
//
//        READ_A    read A from the memory
//        READ_B    read B from the memory
//        MULTIPLY  compute the products for B * W, W is the twiddle factor
//        ADD       compute (A + B * W) / 2 and (A - B * W) / 2
//        WRITE_A   write (A + B * W) / 2
//        WRITE_B   write (A - B * W) / 2
//
//    Each step is short, so the design works with a fast clock.
//
//    Dividing by 2 at each stage prevents overflows. The result is the
//    spectrum divided by n. Because the input is stored in bit-reversed
//    order, the output appears in the natural order.
//
// 3. Output. Read the bins 0 .. n / 2 - 1 and send them out,
//    one bin per clock cycle. For a real input the upper half
//    of the spectrum is a mirror image of the lower half, so we skip it.
//
// Samples that come during the FFT and output phases are dropped.
//
// For the 256-point FFT, the FFT phase takes 8 * 128 * 6 = 6144 cycles,
// about 0.12 ms with a 50 MHz clock.
//
// The data inside has w_data bits for the real and imaginary parts,
// and the input has one bit less. The magnitude of (A + B * W) / 2
// is not larger than the largest magnitude of A and B, so the values
// never grow beyond the input range, except for small rounding errors.
// The extra guard bit leaves room for these errors, so there are
// no overflows.
//
// The twiddle factors and the window coefficients come from
// a quarter-wave sine table, see gen_sine_table.py.

module fft_engine
# (
    parameter log2_n     = 8,   // The FFT size n = 2 ** log2_n, from 16 to 1024
              w_data     = 18,  // The width of real and imaginary parts
              use_window = 1    // 1 - Hann window, 0 - no window
)
(
    input                               clk,
    input                               rst,

    // The input sample has w_data - 1 bits, see the guard bit above

    input                               in_valid,
    input        signed [w_data  - 2:0] in_sample,

    // The output spectrum, bins 0 .. n / 2 - 1

    output logic                        out_valid,
    output logic        [log2_n  - 2:0] out_index,
    output logic signed [w_data  - 1:0] out_re,
    output logic signed [w_data  - 1:0] out_im,
    output logic                        out_last
);

    //------------------------------------------------------------------------
    //
    //  Constants and states
    //
    //------------------------------------------------------------------------

    localparam n       = 2 ** log2_n,
               n_bins  = n / 2,
               quarter = n / 4,
               w_bin   = log2_n - 1,
               w_stage = $clog2 (log2_n),
               w_coeff = 18,            // Twiddle factor and window width
               w_prod  = w_data + w_coeff,
               w_sum   = w_data + 19;   // Enough for A * 2 ** 17 + B * W

    localparam [2:0] S_CAPTURE  = 3'd0,
                     S_READ_A   = 3'd1,
                     S_READ_B   = 3'd2,
                     S_MULTIPLY = 3'd3,
                     S_ADD      = 3'd4,
                     S_WRITE_A  = 3'd5,
                     S_WRITE_B  = 3'd6,
                     S_OUTPUT   = 3'd7;

    logic [2:0] state;

    //------------------------------------------------------------------------
    //
    //  Sine table
    //
    //------------------------------------------------------------------------

    // fft_quarter_sine (i) returns sin (pi / 2 * i / 256) * (2 ** 17 - 1)
    // for i = 0 .. 256

    `include "fft_sine_table.svh"

    // An angle index a means the angle 2 * pi * a / n.
    // The function returns the sine of the angle index r = 0 .. n / 4.
    // The table has 256 steps per quarter, for an FFT of up to 1024 points.

    function [16:0] sine (input [log2_n - 2:0] r);
        sine = fft_quarter_sine (9' (r) << (10 - log2_n));
    endfunction

    //------------------------------------------------------------------------

    function [log2_n - 1:0] bit_reverse (input [log2_n - 1:0] a);

        logic [log2_n - 1:0] r;

        for (int i = 0; i < log2_n; i ++)
            r [i] = a [log2_n - 1 - i];

        bit_reverse = r;

    endfunction

    //------------------------------------------------------------------------
    //
    //  Memory: one write port, one read port with registered output
    //
    //------------------------------------------------------------------------

    logic [2 * w_data - 1:0] mem [0:n - 1];

    logic                    wr_en;
    logic [log2_n     - 1:0] wr_addr;
    logic [2 * w_data - 1:0] wr_data;

    logic [log2_n     - 1:0] rd_addr;
    logic [2 * w_data - 1:0] rd_data;

    always_ff @ (posedge clk)
    begin
        if (wr_en)
            mem [wr_addr] <= wr_data;

        rd_data <= mem [rd_addr];
    end

    wire signed [w_data - 1:0] rd_re = rd_data [2 * w_data - 1:w_data];
    wire signed [w_data - 1:0] rd_im = rd_data [    w_data - 1:0     ];

    //------------------------------------------------------------------------
    //
    //  Capture: a three-stage pipeline
    //
    //  Stage 1: register the sample and look up the window cosine
    //  Stage 2: multiply the sample by the window coefficient
    //  Stage 3: round the product and write it into the memory
    //
    //------------------------------------------------------------------------

    logic [log2_n:0] cap_cnt;  // One extra bit, it is set when the frame is full

    wire cap_accept = state == S_CAPTURE & in_valid & ~ cap_cnt [log2_n];

    always_ff @ (posedge clk or posedge rst)
        if (rst)
            cap_cnt <= '0;
        else if (state == S_OUTPUT)
            cap_cnt <= '0;
        else if (cap_accept)
            cap_cnt <= cap_cnt + 1'd1;

    //------------------------------------------------------------------------

    // Hann window: w (i) = 0.5 - 0.5 * cos (2 * pi * i / n).
    // We get the cosine from the sine table using the quadrant of the angle:
    //
    // quadrant 0: cos =   sine (n / 4 - r)
    // quadrant 1: cos = - sine (r)
    // quadrant 2: cos = - sine (n / 4 - r)
    // quadrant 3: cos =   sine (r)

    wire [1:0]          win_quadrant = cap_cnt [log2_n - 1 -: 2];
    wire [log2_n - 3:0] win_r        = cap_cnt [log2_n - 3:0];

    wire [log2_n - 2:0] win_angle
        = win_quadrant [0] ? w_bin' (win_r) : w_bin' (quarter) - win_r;

    logic                       cap_valid_1;
    logic [log2_n - 1:0]        cap_index_1;
    logic signed [w_data - 2:0] cap_sample_1;
    logic [16:0]                win_sine_1;
    logic                       win_negative_1;

    always_ff @ (posedge clk or posedge rst)
        if (rst)
            cap_valid_1 <= 1'b0;
        else
            cap_valid_1 <= cap_accept;

    always_ff @ (posedge clk)
        if (cap_accept)
        begin
            cap_index_1    <= cap_cnt [log2_n - 1:0];
            cap_sample_1   <= in_sample;
            win_sine_1     <= sine (win_angle);
            win_negative_1 <= ^ win_quadrant;
        end

    // The window coefficient is (1 - cos) / 2, from 0 to 2 ** 17 - 1

    wire [17:0] win_coeff_x2
        = win_negative_1 ? 18'h20000 + win_sine_1 : 18'h20000 - win_sine_1;

    wire signed [w_coeff - 1:0] win_coeff = w_coeff' (win_coeff_x2 >> 1);

    //------------------------------------------------------------------------

    logic                       cap_valid_2;
    logic [log2_n - 1:0]        cap_index_2;
    logic signed [w_prod - 1:0] cap_product_2;

    always_ff @ (posedge clk or posedge rst)
        if (rst)
            cap_valid_2 <= 1'b0;
        else
            cap_valid_2 <= cap_valid_1;

    always_ff @ (posedge clk)
    begin
        cap_index_2   <= cap_index_1;

        // Without the window we multiply by 1.0, which is 2 ** 17

        if (use_window)
            cap_product_2 <= cap_sample_1 * win_coeff;
        else
            cap_product_2 <= w_prod' (cap_sample_1) <<< 17;
    end

    // Rounding: add a half and shift right by 17 bits

    wire signed [w_prod - 1:0] cap_rounded
        = (cap_product_2 + w_prod' (2 ** 16)) >>> 17;

    wire signed [w_data - 1:0] cap_value = w_data' (cap_rounded);

    wire cap_last = cap_valid_2 & cap_index_2 == log2_n' (n - 1);

    //------------------------------------------------------------------------
    //
    //  FFT: addresses and twiddle factors
    //
    //------------------------------------------------------------------------

    logic [w_stage - 1:0] fft_stage;  // 0 .. log2_n - 1
    logic [w_bin   - 1:0] fft_bfly;   // Butterfly in a stage, 0 .. n / 2 - 1

    // At stage s the butterflies combine pairs of values 2 ** s apart.
    // To get the address of A we insert a zero bit at position s
    // into the butterfly number. The address of B has one at this position.

    wire [log2_n - 1:0] low_mask  = (log2_n' (1) << fft_stage) - 1'd1;
    wire [log2_n - 1:0] bfly_wide = log2_n' (fft_bfly);

    wire [log2_n - 1:0] addr_a
        = ((bfly_wide & ~ low_mask) << 1) | (bfly_wide & low_mask);

    wire [log2_n - 1:0] addr_b = addr_a | (log2_n' (1) << fft_stage);

    // The twiddle factor is W = exp (- j * 2 * pi * k / n),
    // where k = (bfly mod 2 ** s) * 2 ** (log2_n - 1 - s), from 0 to n / 2 - 1.

    wire [w_bin - 1:0] tw_k
        = w_bin' ((bfly_wide & low_mask) << (log2_n - 1 - fft_stage));

    // k is less than n / 2, so the angle is in the quadrant 0 or 1:
    //
    // quadrant 0: cos =   sine (n / 4 - r),  sin = sine (r)
    // quadrant 1: cos = - sine (r),          sin = sine (n / 4 - r)

    wire                tw_quadrant = tw_k [w_bin - 1];
    wire [log2_n - 3:0] tw_r        = tw_k [log2_n - 3:0];

    logic [16:0] tw_sine_r;
    logic [16:0] tw_sine_q;
    logic        tw_quadrant_r;

    // The table outputs are registered. The butterfly number
    // changes at the end of WRITE_B, and we look up the table
    // in READ_A, so the twiddle factor is ready before MULTIPLY.

    always_ff @ (posedge clk)
        if (state == S_READ_A)
        begin
            tw_sine_r     <= sine (w_bin' (tw_r));
            tw_sine_q     <= sine (w_bin' (quarter) - tw_r);
            tw_quadrant_r <= tw_quadrant;
        end

    wire signed [w_coeff - 1:0] sine_r = w_coeff' (tw_sine_r);
    wire signed [w_coeff - 1:0] sine_q = w_coeff' (tw_sine_q);

    // W = cos - j * sin

    wire signed [w_coeff - 1:0] tw_re = tw_quadrant_r ? - sine_r :   sine_q;
    wire signed [w_coeff - 1:0] tw_im = tw_quadrant_r ? - sine_q : - sine_r;

    //------------------------------------------------------------------------
    //
    //  FFT: the butterfly
    //
    //------------------------------------------------------------------------

    logic signed [w_data - 1:0] a_re, a_im;
    logic signed [w_prod - 1:0] p_rr, p_ii, p_ri, p_ir;

    always_ff @ (posedge clk)
    begin
        // In READ_B the read data is A, the result of reading in READ_A

        if (state == S_READ_B)
        begin
            a_re <= rd_re;
            a_im <= rd_im;
        end

        // In MULTIPLY the read data is B

        if (state == S_MULTIPLY)
        begin
            p_rr <= rd_re * tw_re;
            p_ii <= rd_im * tw_im;
            p_ri <= rd_re * tw_im;
            p_ir <= rd_im * tw_re;
        end
    end

    // B * W = (B_re * W_re - B_im * W_im) + j * (B_re * W_im + B_im * W_re),
    // multiplied by 2 ** 17 because 1.0 in W is 2 ** 17.

    wire signed [w_sum - 1:0] bw_re = w_sum' (p_rr) - w_sum' (p_ii);
    wire signed [w_sum - 1:0] bw_im = w_sum' (p_ri) + w_sum' (p_ir);

    wire signed [w_sum - 1:0] a_re_scaled = w_sum' (a_re) <<< 17;
    wire signed [w_sum - 1:0] a_im_scaled = w_sum' (a_im) <<< 17;

    // (A + B * W) / 2 and (A - B * W) / 2, rounded:
    // add a half and shift right by 17 + 1 bits

    localparam signed [w_sum - 1:0] half = 2 ** 17;

    wire signed [w_sum - 1:0] sum_re = (a_re_scaled + bw_re + half) >>> 18;
    wire signed [w_sum - 1:0] sum_im = (a_im_scaled + bw_im + half) >>> 18;
    wire signed [w_sum - 1:0] dif_re = (a_re_scaled - bw_re + half) >>> 18;
    wire signed [w_sum - 1:0] dif_im = (a_im_scaled - bw_im + half) >>> 18;

    logic [2 * w_data - 1:0] a_result, b_result;

    always_ff @ (posedge clk)
        if (state == S_ADD)
        begin
            a_result <= { w_data' (sum_re), w_data' (sum_im) };
            b_result <= { w_data' (dif_re), w_data' (dif_im) };
        end

    //------------------------------------------------------------------------
    //
    //  Output
    //
    //------------------------------------------------------------------------

    logic [w_bin - 1:0] out_cnt;

    always_ff @ (posedge clk or posedge rst)
        if (rst)
        begin
            out_valid <= 1'b0;
            out_index <= '0;
            out_last  <= 1'b0;
        end
        else
        begin
            out_valid <= state == S_OUTPUT;
            out_index <= out_cnt;
            out_last  <= state == S_OUTPUT & out_cnt == w_bin' (n_bins - 1);
        end

    // The memory read data arrives one cycle after the address

    assign out_re = rd_re;
    assign out_im = rd_im;

    //------------------------------------------------------------------------
    //
    //  Memory port multiplexing
    //
    //------------------------------------------------------------------------

    always_comb
    begin
        wr_en   = 1'b0;
        wr_addr = addr_a;
        wr_data = a_result;
        rd_addr = addr_a;

        case (state)

        S_CAPTURE:
        begin
            wr_en   = cap_valid_2;
            wr_addr = bit_reverse (cap_index_2);
            wr_data = { cap_value, w_data' (0) };
        end

        S_READ_B:
        begin
            rd_addr = addr_b;
        end

        S_WRITE_A:
        begin
            wr_en   = 1'b1;
        end

        S_WRITE_B:
        begin
            wr_en   = 1'b1;
            wr_addr = addr_b;
            wr_data = b_result;
        end

        S_OUTPUT:
        begin
            rd_addr = log2_n' (out_cnt);
        end

        endcase
    end

    //------------------------------------------------------------------------
    //
    //  The state machine
    //
    //------------------------------------------------------------------------

    always_ff @ (posedge clk or posedge rst)
        if (rst)
        begin
            state     <= S_CAPTURE;
            fft_stage <= '0;
            fft_bfly  <= '0;
            out_cnt   <= '0;
        end
        else
        begin
            case (state)

            S_CAPTURE  : if (cap_last) state <= S_READ_A;

            S_READ_A   : state <= S_READ_B;
            S_READ_B   : state <= S_MULTIPLY;
            S_MULTIPLY : state <= S_ADD;
            S_ADD      : state <= S_WRITE_A;
            S_WRITE_A  : state <= S_WRITE_B;

            S_WRITE_B:
            begin
                state <= S_READ_A;

                if (fft_bfly == w_bin' (n_bins - 1))
                begin
                    fft_bfly <= '0;

                    if (fft_stage == w_stage' (log2_n - 1))
                    begin
                        fft_stage <= '0;
                        state     <= S_OUTPUT;
                    end
                    else
                    begin
                        fft_stage <= fft_stage + 1'd1;
                    end
                end
                else
                begin
                    fft_bfly <= fft_bfly + 1'd1;
                end
            end

            S_OUTPUT:
            begin
                if (out_cnt == w_bin' (n_bins - 1))
                begin
                    out_cnt <= '0;
                    state   <= S_CAPTURE;
                end
                else
                begin
                    out_cnt <= out_cnt + 1'd1;
                end
            end

            default: state <= S_CAPTURE;

            endcase
        end

endmodule
