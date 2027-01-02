# Slides for the lab 4_3_4_pow_5_pipelined_with_credit_counter

Diagrams of the lab
[labs/4_microarchitecture/4_3_pipelines_2/4_3_4_pow_5_pipelined_with_credit_counter](../../../../labs/4_microarchitecture/4_3_pipelines_2/4_3_4_pow_5_pipelined_with_credit_counter)
for presentation slides about microarchitecture and UVM.

| Diagram | Files | What it shows |
|---|---|---|
| UVM testbench | [uvm_testbench.svg](uvm_testbench.svg), [uvm_testbench.png](uvm_testbench.png) | A UVM testbench that could verify the design: the test and the environment with the upstream and downstream agents, the scoreboard with the x⁵ model, the coverage, the interfaces and the DUT |
| Microarchitecture | [microarchitecture.svg](microarchitecture.svg), [microarchitecture.png](microarchitecture.png) | The design: the 5-stage pipeline of multipliers without flow control, the 5-entry output FIFO and the credit counter that keeps the FIFO from overflowing |
| Variant 1 | [microarchitecture_variant_1_fifo_6.svg](microarchitecture_variant_1_fifo_6.svg), [microarchitecture_variant_1_fifo_6.png](microarchitecture_variant_1_fifo_6.png) | The design with 6 FIFO entries and 6 credits |
| Variant 2 | [microarchitecture_variant_2_no_r4.svg](microarchitecture_variant_2_no_r4.svg), [microarchitecture_variant_2_no_r4.png](microarchitecture_variant_2_no_r4.png) | The design without the last pipeline register r4: the last multiplier writes x⁵ into the 5-entry FIFO |
| Variant 3 | [microarchitecture_variant_3_squaring.svg](microarchitecture_variant_3_squaring.svg), [microarchitecture_variant_3_squaring.png](microarchitecture_variant_3_squaring.png) | x² = x · x, x⁴ = x² · x², x⁵ = x⁴ · x in 3 stages, the last multiplier writes into a 4-entry FIFO |
| Current testbench | [current_testbench.svg](current_testbench.svg), [current_testbench.png](current_testbench.png) | The lab's `tb.sv`: the directed and random stimulus, the queue model and the checks, the clock, the log, the waveform and the performance counters, all in one module |

The variant slides show what differs from the lab's design in rose. Back-to-back, a credit comes back
one cycle after its data reaches the FIFO, so the design needs as many credits, and FIFO
entries, as there are pipeline registers plus one to accept a transfer every cycle. The
numbers on the slides are from Icarus simulations of the four designs: the lab's `tb.sv`
found no errors in any of them, and a back-to-back test with `up_vld` and `down_rdy`
always 1 measured:

| Design | Pipeline registers | Credits and FIFO entries | Back-to-back | Latency |
|---|---|---|---|---|
| The lab's | 5 | 5 | 5 transfers per 6 cycles | 6 cycles |
| Variant 1 | 5 | 6 | 1 transfer per cycle | 6 cycles |
| Variant 2 | 4 | 5 | 1 transfer per cycle | 5 cycles |
| Variant 3 | 3 | 4 | 1 transfer per cycle | 4 cycles |

With one credit and FIFO entry fewer, variant 2 makes 4 transfers per 5 cycles and
variant 3 makes 3 per 4.

The SVG files are 1920 x 1080 and the PNG files 3840 x 2160, for 16:9 slides.
`make_diagrams.py` draws the SVG files and exports the PNG files with Inkscape, with the
drawing code shared with the other labs in [../slide_lib.py](../slide_lib.py):

```bash
python3 make_diagrams.py
```

## Prompts

1 January 2027

```
start a new branch from main called uarch_and_uvm_slides_claude. create a diagram of a UVM testbench suitable to verify a design in /home/verilog/claude/basics-graphics-music/labs/4_microarchitecture/4_3_pipelines_2/4_3_4_pow_5_pipelined_with_credit_counter . This diagram should be for a presentation slide, so no small details. High level, bold and abstract. Then create a microarchitectural diagram of the design itself. Both should be in SVG and PNG formats. Then create a diagram of the current testbench used with this example. Add information with small font that this image is created by Claude Opus 5.6 xHigh from the prompt and code created by Yuri Panchul
```

```
commit and push now create another variant of dut microarchitecture slide where you
```

```
git push
```

```
create three other slides with four variants of dut microarchitecture: 1) a design with FIFO depth 6; 2) a design with FIFO depth 5 and last tipeline stage having no register, goes to fifo directly; 3) a design with shorter pipeline that computes instead of (((a*a)*a)*a)*a does a2=a*a, then a4=a2*a2, then a5=a4*a 2) and last pipe stage goes into fifo; adjust fifo size as necessary for back-to-back performance
```
