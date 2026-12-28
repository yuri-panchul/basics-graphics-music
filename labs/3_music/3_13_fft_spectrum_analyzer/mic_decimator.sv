`include "config.svh"

// Turns the microphone value into a stream of samples
// with a lower sample rate, suitable for the FFT.
//
// The microphone receiver updates its output at about 48 KHz
// (the exact rate depends on the board clock). We need fewer samples:
// a lower sample rate gives a finer frequency resolution for the same
// FFT size. However we cannot just pick every N-th value: the sound
// above the half of the new sample rate would alias into the spectrum.
//
// So we use the simplest low-pass filter, a boxcar average:
// we add the microphone value on every clock cycle and output
// the sum once per sample period. The sum is divided by the power of two
// closest from above to the period, so the gain is between 0.5 and 1.

module mic_decimator
# (
    parameter period = 3906,  // In clock cycles, 50 MHz / 12800 Hz
              w_mic  = 24
)
(
    input                              clk,
    input                              rst,

    input        signed [w_mic - 1:0]  mic,

    output logic                       sample_valid,
    output logic signed [w_mic - 1:0]  sample
);

    localparam w_cnt = $clog2 (period),
               shift = $clog2 (period),
               w_acc = w_mic + shift;

    logic        [w_cnt - 1:0] cnt;
    logic signed [w_acc - 1:0] acc;

    wire  signed [w_acc - 1:0] acc_next = acc + w_acc' (mic);

    always_ff @ (posedge clk or posedge rst)
        if (rst)
        begin
            cnt          <= '0;
            acc          <= '0;
            sample_valid <= 1'b0;
            sample       <= '0;
        end
        else if (cnt == w_cnt' (period - 1))
        begin
            cnt          <= '0;
            acc          <= '0;
            sample_valid <= 1'b1;
            sample       <= w_mic' (acc_next >>> shift);
        end
        else
        begin
            cnt          <= cnt + 1'd1;
            acc          <= acc_next;
            sample_valid <= 1'b0;
        end

endmodule
