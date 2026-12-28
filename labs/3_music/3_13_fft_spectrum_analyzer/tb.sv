`include "config.svh"

// The testbench has two parts.
//
// Part 1 checks fft_engine against a reference DFT computed
// with real numbers. It tests two engines, with and without the window.
//
// Part 2 checks the whole lab_top. It feeds sine waves of known
// frequencies to the microphone input, checks the frequency of the
// loudest bin, and writes the screen into run/spectrum.ppm.
// You can open this picture in an image viewer.

module tb;

    timeunit      1ns;
    timeprecision 1ps;

    //------------------------------------------------------------------------
    //
    //  Clock and reset
    //
    //------------------------------------------------------------------------

    // A slow clock makes the simulation faster.
    // The sample rate is the same for any clock.

    localparam clk_mhz    = 5;
    localparam clk_period = 1000ns / clk_mhz;

    logic clk;
    logic rst;

    initial
    begin
        clk = 1'b0;

        forever
            # (clk_period / 2) clk = ~ clk;
    end

    int errors = 0;

    //------------------------------------------------------------------------
    //
    //  Part 1: fft_engine
    //
    //------------------------------------------------------------------------

    localparam log2_n = 8,
               n      = 2 ** log2_n,
               n_bins = n / 2,
               w_data = 18,
               w_in   = w_data - 1;

    // The error bound in the least significant bits for the real
    // and imaginary parts. Each of the 8 stages adds a rounding error
    // of up to about one LSB, and the errors of the earlier stages
    // are halved by the later stages.

    localparam fft_tolerance = 4;

    logic                       fft_in_valid;
    logic signed [w_in   - 1:0] fft_in;

    wire                        rect_valid,  hann_valid;
    wire         [log2_n - 2:0] rect_index,  hann_index;
    wire  signed [w_data - 1:0] rect_re,     hann_re;
    wire  signed [w_data - 1:0] rect_im,     hann_im;
    wire                        rect_last,   hann_last;

    fft_engine # (.log2_n (log2_n), .w_data (w_data), .use_window (0))
    i_fft_rect
    (
        .clk       ( clk          ),
        .rst       ( rst          ),
        .in_valid  ( fft_in_valid ),
        .in_sample ( fft_in       ),
        .out_valid ( rect_valid   ),
        .out_index ( rect_index   ),
        .out_re    ( rect_re      ),
        .out_im    ( rect_im      ),
        .out_last  ( rect_last    )
    );

    fft_engine # (.log2_n (log2_n), .w_data (w_data), .use_window (1))
    i_fft_hann
    (
        .clk       ( clk          ),
        .rst       ( rst          ),
        .in_valid  ( fft_in_valid ),
        .in_sample ( fft_in       ),
        .out_valid ( hann_valid   ),
        .out_index ( hann_index   ),
        .out_re    ( hann_re      ),
        .out_im    ( hann_im      ),
        .out_last  ( hann_last    )
    );

    //------------------------------------------------------------------------

    int rect_got_re [n_bins], rect_got_im [n_bins];
    int hann_got_re [n_bins], hann_got_im [n_bins];
    int rect_done, hann_done;

    always @ (posedge clk)
    begin
        if (rect_valid)
        begin
            rect_got_re [rect_index] = rect_re;
            rect_got_im [rect_index] = rect_im;
            rect_done += rect_last;
        end

        if (hann_valid)
        begin
            hann_got_re [hann_index] = hann_re;
            hann_got_im [hann_index] = hann_im;
            hann_done += hann_last;
        end
    end

    //------------------------------------------------------------------------

    // The window model uses the same table as the hardware

    `include "fft_sine_table.svh"

    function automatic longint hann_coeff (int i);

        int quadrant, r, angle, s;

        quadrant = i / (n / 4);
        r        = i % (n / 4);
        angle    = quadrant % 2 == 1 ? r : n / 4 - r;
        s        = fft_quarter_sine (9' (angle << (10 - log2_n)));

        if (quadrant == 1 || quadrant == 2)
            return (131072 + s) / 2;
        else
            return (131072 - s) / 2;

    endfunction

    function automatic int apply_window (int x, int i);
        return int' ((longint' (x) * hann_coeff (i) + 65536) >>> 17);
    endfunction

    //------------------------------------------------------------------------

    localparam real pi = 3.14159265358979323846;

    int  test_in [n];
    real ref_re  [n_bins], ref_im [n_bins];
    real cos_table [n], sin_table [n];

    initial
        for (int i = 0; i < n; i ++)
        begin
            cos_table [i] = $cos (2.0 * pi * i / n);
            sin_table [i] = $sin (2.0 * pi * i / n);
        end

    // The reference: X (k) = 1 / n * sum (x (i) * exp (- j * 2 * pi * k * i / n))

    task automatic reference_dft (input bit windowed);

        real x [n];

        for (int i = 0; i < n; i ++)
            x [i] = windowed ? apply_window (test_in [i], i) : test_in [i];

        for (int k = 0; k < n_bins; k ++)
        begin
            real sum_re, sum_im;

            sum_re = 0.0;
            sum_im = 0.0;

            for (int i = 0; i < n; i ++)
            begin
                sum_re += x [i] * cos_table [k * i % n];
                sum_im -= x [i] * sin_table [k * i % n];
            end

            ref_re [k] = sum_re / n;
            ref_im [k] = sum_im / n;
        end

    endtask

    task automatic compare (input string name, input bit windowed);

        real max_err, err;
        int  bad;

        reference_dft (windowed);

        max_err = 0.0;
        bad     = 0;

        for (int k = 0; k < n_bins; k ++)
        begin
            int got_re, got_im;

            got_re = windowed ? hann_got_re [k] : rect_got_re [k];
            got_im = windowed ? hann_got_im [k] : rect_got_im [k];

            err = got_re - ref_re [k];
            if (err < 0) err = - err;
            if (err > max_err) max_err = err;

            if (err <= fft_tolerance)
            begin
                err = got_im - ref_im [k];
                if (err < 0) err = - err;
                if (err > max_err) max_err = err;
            end

            if (err > fft_tolerance)
            begin
                if (bad < 5)
                    $display ("    bin %0d: got (%0d, %0d), expected (%0.2f, %0.2f)",
                              k, got_re, got_im, ref_re [k], ref_im [k]);

                bad ++;
            end
        end

        if (bad == 0)
        begin
            $display ("PASS  FFT %-24s %s window, max error %0.2f LSB",
                      name, windowed ? "Hann" : "no  ", max_err);
        end
        else
        begin
            $display ("ERROR FFT %-24s %s window, %0d bins off by more than %0d LSB, max error %0.2f LSB",
                      name, windowed ? "Hann" : "no  ", bad, fft_tolerance, max_err);

            errors ++;
        end

    endtask

    //------------------------------------------------------------------------

    localparam int max_in = 2 ** (w_in - 1) - 1,
                   min_in = - (2 ** (w_in - 1));

    task automatic make_test (input int test);

        for (int i = 0; i < n; i ++)
        begin
            real v;

            case (test)
            0: v = i == 3 ? 30000 : 0;                          // Impulse
            1: v = int' ($urandom_range (max_in - min_in)) + min_in;  // Full-scale noise
            2: v = 20000 * $cos (2 * pi * 10   * i / n)         // Two tones
                 + 10000 * $sin (2 * pi * 37.5 * i / n);
            3: v = max_in;                                      // Full-scale DC
            4: v = i % 2 ? min_in : max_in;                     // Full-scale Nyquist
            5: v = i % 4 < 2 ? min_in : max_in;                 // Full-scale n / 4
            endcase

            test_in [i] = $rtoi (v);
        end

    endtask

    task automatic run_fft_test (input int test, input string name);

        make_test (test);

        rect_done = 0;
        hann_done = 0;

        // Send the samples with random gaps

        for (int i = 0; i < n; i ++)
        begin
            fft_in_valid <= 1'b0;

            repeat ($urandom_range (2))
                @ (posedge clk);

            fft_in_valid <= 1'b1;
            fft_in       <= w_in' (test_in [i]);
            @ (posedge clk);
        end

        fft_in_valid <= 1'b0;

        wait (rect_done == 1 && hann_done == 1);
        @ (posedge clk);

        compare (name, 0);
        compare (name, 1);

    endtask

    //------------------------------------------------------------------------
    //
    //  Part 2: lab_top
    //
    //------------------------------------------------------------------------

    localparam screen_width  = 640,
               screen_height = 480,
               w_x           = $clog2 ( screen_width  ),
               w_y           = $clog2 ( screen_height ),
               w_level       = $clog2 ( screen_height + 1 ),
               w_color       = 4,
               decay         = ( screen_height + 31 ) / 32;

    logic        [w_x     - 1:0] x;
    logic        [w_y     - 1:0] y;
    wire         [w_color - 1:0] red, green, blue;
    logic        [         23:0] mic;
    wire         [          7:0] led;
    wire         [          7:0] abcdefgh;
    wire         [          7:0] digit;

    lab_top
    # (
        .clk_mhz       ( clk_mhz       ),
        .w_key         ( 4             ),
        .w_sw          ( 8             ),
        .w_led         ( 8             ),
        .w_digit       ( 8             ),
        .w_gpio        ( 100           ),
        .screen_width  ( screen_width  ),
        .screen_height ( screen_height ),
        .w_red         ( w_color       ),
        .w_green       ( w_color       ),
        .w_blue        ( w_color       )
    )
    i_lab_top
    (
        .clk           ( clk           ),
        .slow_clk      ( clk           ),
        .rst           ( rst           ),
        .key           ( '0            ),
        .sw            ( '0            ),
        .led           ( led           ),
        .abcdefgh      ( abcdefgh      ),
        .digit         ( digit         ),
        .x             ( x             ),
        .y             ( y             ),
        .red           ( red           ),
        .green         ( green         ),
        .blue          ( blue          ),
        .mic           ( mic           ),
        .sound         (               ),
        .uart_rx       ( 1'b1          ),
        .uart_tx       (               ),
        .gpio          (               )
    );

    //------------------------------------------------------------------------

    // The microphone: up to two sine waves and some noise.
    // The real microphone receiver updates its output at about 48 KHz,
    // here we update it every 64 clock cycles, at 78 KHz.

    real tone_1_hz, tone_1_amp, tone_2_hz, tone_2_amp, noise_amp;

    always
    begin
        real t, v;

        repeat (64) @ (posedge clk);

        t = $realtime * 1.0e-9;

        v =   tone_1_amp * $sin (2.0 * pi * tone_1_hz * t)
            + tone_2_amp * $sin (2.0 * pi * tone_2_hz * t)
            + noise_amp  * ($itor ($urandom_range (2000)) / 1000.0 - 1.0);

        mic <= 24' ($rtoi (v));
    end

    //------------------------------------------------------------------------

    task automatic set_sound (real hz_1, real amp_1, real hz_2, real amp_2, real noise);

        tone_1_hz  = hz_1;
        tone_1_amp = amp_1;
        tone_2_hz  = hz_2;
        tone_2_amp = amp_2;
        noise_amp  = noise;

    endtask

    // Each tone test starts with a reset, so that the bars
    // from the previous tests do not affect it

    task automatic reset_design ();

        rst <= 1'b1;
        repeat (2) @ (posedge clk);
        rst <= 1'b0;

    endtask

    task automatic wait_frames (input int frames);

        repeat (frames)
        begin
            do
                @ (posedge clk);
            while (! i_lab_top.peak_valid);
        end

        @ (posedge clk);

    endtask

    //------------------------------------------------------------------------

    localparam bin_hz = 50;  // About, for 12800 Hz sample rate and 256 points

    task automatic check_peak (input string name, input int expected_hz);

        int got_hz, bcd_hz;
        logic [19:0] bcd;

        got_hz = i_lab_top.peak_freq_hz;
        bcd    = i_lab_top.freq_bcd;

        bcd_hz =   bcd [19:16] * 10000 + bcd [15:12] * 1000
                 + bcd [11: 8] * 100   + bcd [ 7: 4] * 10 + bcd [3:0];

        if (   got_hz >= expected_hz - bin_hz
            && got_hz <= expected_hz + bin_hz
            && bcd_hz == got_hz)
        begin
            $display ("PASS  lab_top %-20s peak %0d Hz, expected %0d Hz, 7-segment %05h",
                      name, got_hz, expected_hz, bcd);
        end
        else
        begin
            $display ("ERROR lab_top %-20s peak %0d Hz, expected %0d Hz, 7-segment %05h",
                      name, got_hz, expected_hz, bcd);

            errors ++;
        end

    endtask

    function automatic int bar_height (int bin);
        return i_lab_top.i_display.mem [bin] [w_level - 1:0];
    endfunction

    //------------------------------------------------------------------------

    // Write the screen as a PPM picture, a simple text image format

    task automatic write_picture (input string file_name);

        int fd;

        fd = $fopen (file_name, "w");

        $fwrite (fd, "P3\n%0d %0d\n255\n", screen_width, screen_height);

        for (int py = 0; py < screen_height; py ++)
        begin
            for (int px = 0; px < screen_width; px ++)
            begin
                x <= w_x' (px);
                y <= w_y' (py);

                // The color comes one cycle after the coordinates

                @ (posedge clk);
                # 1

                $fwrite (fd, "%0d %0d %0d\n",
                         red * 17, green * 17, blue * 17);
            end
        end

        $fclose (fd);

        x <= '0;
        y <= '0;

    endtask

    //------------------------------------------------------------------------
    //
    //  The test sequence
    //
    //------------------------------------------------------------------------

    initial
    begin
        `ifdef __ICARUS__
            // We dump only some modules and only the first part
            // of the simulation, otherwise the file is very large

            $dumpvars (1, tb);
            $dumpvars (1, tb.i_fft_hann);
            $dumpvars (1, tb.i_lab_top);
            $dumpvars (1, tb.i_lab_top.i_levels);
        `endif

        fft_in_valid <= 1'b0;
        fft_in       <= '0;
        x            <= '0;
        y            <= '0;
        mic          <= '0;

        set_sound (0, 0, 0, 0, 0);

        rst <= 1'bx;
        repeat (2) @ (posedge clk);
        rst <= 1'b1;
        repeat (2) @ (posedge clk);
        rst <= 1'b0;

        //--------------------------------------------------------------------

        $display ("\nPart 1: fft_engine against the reference DFT\n");

        run_fft_test (0, "impulse");
        run_fft_test (1, "full-scale noise");
        run_fft_test (2, "two tones");
        run_fft_test (3, "full-scale DC");
        run_fft_test (4, "full-scale Nyquist");
        run_fft_test (5, "full-scale n / 4");

        //--------------------------------------------------------------------

        $display ("\nPart 2: lab_top with sine waves at the microphone\n");

        set_sound (1000, 30000, 0, 0, 0);
        reset_design ();
        wait_frames (2);
        check_peak ("1000 Hz", 1000);

        `ifdef __ICARUS__
            $dumpoff;
        `endif

        set_sound (2500, 30000, 0, 0, 0);
        reset_design ();
        wait_frames (2);
        check_peak ("2500 Hz", 2500);

        set_sound (440, 30000, 4000, 3000, 0);
        reset_design ();
        wait_frames (2);
        check_peak ("440 Hz + 4000 Hz", 440);

        // The bar for 4000 Hz should be lower than for 440 Hz,
        // and the bar for 2000 Hz should be the lowest

        begin
            int h_440, h_4000, h_2000;

            h_440  = bar_height (440  / bin_hz);
            h_4000 = bar_height (4000 / bin_hz);
            h_2000 = bar_height (2000 / bin_hz);

            if (h_440 > h_4000 && h_4000 > h_2000 + screen_height / 4)
            begin
                $display ("PASS  lab_top %-20s bar heights: 440 Hz %0d, 4000 Hz %0d, 2000 Hz %0d",
                          "bar heights", h_440, h_4000, h_2000);
            end
            else
            begin
                $display ("ERROR lab_top %-20s bar heights: 440 Hz %0d, 4000 Hz %0d, 2000 Hz %0d",
                          "bar heights", h_440, h_4000, h_2000);

                errors ++;
            end
        end

        // In silence the bars fall down by "decay" pixels per frame
        // and the display shows 0. The first frame after the sound stops
        // can be partially silent, so we start checking after it.

        set_sound (0, 0, 0, 0, 0);
        wait_frames (1);

        begin
            int h_before, h_after;

            h_before = bar_height (440 / bin_hz);
            wait_frames (2);
            h_after  = bar_height (440 / bin_hz);

            if (   i_lab_top.freq_bcd == '0
                && h_before >= 2 * decay
                && h_after  == h_before - 2 * decay)
            begin
                $display ("PASS  lab_top %-20s the bar fell from %0d to %0d in 2 frames, 7-segment %05h",
                          "silence", h_before, h_after, i_lab_top.freq_bcd);
            end
            else
            begin
                $display ("ERROR lab_top %-20s the bar fell from %0d to %0d in 2 frames, expected %0d, 7-segment %05h",
                          "silence", h_before, h_after, h_before - 2 * decay, i_lab_top.freq_bcd);

                errors ++;
            end
        end

        // A picture of the screen. Without the reset the bars
        // from the previous tests would still be falling down,
        // and the picture would change while we draw it.

        set_sound (700, 20000, 3000, 2000, 100);
        reset_design ();
        wait_frames (2);

        write_picture ("spectrum.ppm");
        $display ("\nThe screen is written to run/spectrum.ppm");

        //--------------------------------------------------------------------

        if (errors == 0)
            $display ("\nAll tests passed\n");
        else
            $display ("\nERROR: %0d tests failed\n", errors);

        `ifdef MODEL_TECH  // Mentor ModelSim and Questa
            $stop;
        `else
            $finish;
        `endif
    end

endmodule
