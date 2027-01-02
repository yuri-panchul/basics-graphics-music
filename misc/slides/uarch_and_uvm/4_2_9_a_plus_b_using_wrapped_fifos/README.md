# Slides for the lab 4_2_9_a_plus_b_using_wrapped_fifos

Diagrams of the lab
[labs/4_microarchitecture/4_2_fifo/4_2_9_a_plus_b_using_wrapped_fifos](../../../../labs/4_microarchitecture/4_2_fifo/4_2_9_a_plus_b_using_wrapped_fifos)
for presentation slides about microarchitecture and UVM.

| Diagram | Files | What it shows |
|---|---|---|
| Microarchitecture | [microarchitecture.svg](microarchitecture.svg), [microarchitecture.png](microarchitecture.png) | The design: FIFO a and FIFO b, the combinational join with the adder, and the sum FIFO, each FIFO wrapped in valid/ready |
| Current testbench | [current_testbench.svg](current_testbench.svg), [current_testbench.png](current_testbench.png) | The lab's `tb.sv`: the directed and random stimulus on a, b and sum, the two model queues and the checks, the clock, the log, the waveform and the performance counters, all in one module |
| UVM testbench | [uvm_testbench.svg](uvm_testbench.svg), [uvm_testbench.png](uvm_testbench.png) | A UVM testbench that could verify the design: the agents for a, b and sum, the scoreboard with the a + b model, the coverage, the interfaces and the DUT |

The rate and latency on the microarchitecture slide are from an Icarus simulation with
`a_valid`, `b_valid` and `sum_ready` always 1: one sum per cycle, two cycles from a and b
to the sum. The lab's `tb.sv` found no errors.

The SVG files are 1920 x 1080 and the PNG files 3840 x 2160, for 16:9 slides.
`make_diagrams.py` draws the SVG files and exports the PNG files with Inkscape, with the
drawing code shared with the other labs in [../slide_lib.py](../slide_lib.py):

```bash
python3 make_diagrams.py
```

## Prompt

1 January 2027

```
also create slides for /home/verilog/claude/basics-graphics-music/labs/4_microarchitecture/4_2_fifo/4_2_9_a_plus_b_using_wrapped_fifos : dut, the current testbench and uvm testbench
```
