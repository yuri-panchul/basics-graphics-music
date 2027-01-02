# Slides for the lab 4_3_4_pow_5_pipelined_with_credit_counter

Diagrams of the lab
[labs/4_microarchitecture/4_3_pipelines_2/4_3_4_pow_5_pipelined_with_credit_counter](../../../../labs/4_microarchitecture/4_3_pipelines_2/4_3_4_pow_5_pipelined_with_credit_counter)
for presentation slides about microarchitecture and UVM.

| Diagram | Files | What it shows |
|---|---|---|
| UVM testbench | [uvm_testbench.svg](uvm_testbench.svg), [uvm_testbench.png](uvm_testbench.png) | A UVM testbench that could verify the design: the test and the environment with the upstream and downstream agents, the scoreboard with the x⁵ model, the coverage, the interfaces and the DUT |
| Microarchitecture | [microarchitecture.svg](microarchitecture.svg), [microarchitecture.png](microarchitecture.png) | The design: the 5-stage pipeline of multipliers without flow control, the 5-entry output FIFO and the credit counter that keeps the FIFO from overflowing |
| Current testbench | [current_testbench.svg](current_testbench.svg), [current_testbench.png](current_testbench.png) | The lab's `tb.sv`: the directed and random stimulus, the queue model and the checks, the clock, the log, the waveform and the performance counters, all in one module |

The SVG files are 1920 x 1080 and the PNG files 3840 x 2160, for 16:9 slides.
`make_diagrams.py` draws the SVG files and exports the PNG files with Inkscape:

```bash
python3 make_diagrams.py
```

## Prompt

1 January 2027

```
start a new branch from main called uarch_and_uvm_slides_claude. create a diagram of a UVM testbench suitable to verify a design in /home/verilog/claude/basics-graphics-music/labs/4_microarchitecture/4_3_pipelines_2/4_3_4_pow_5_pipelined_with_credit_counter . This diagram should be for a presentation slide, so no small details. High level, bold and abstract. Then create a microarchitectural diagram of the design itself. Both should be in SVG and PNG formats. Then create a diagram of the current testbench used with this example. Add information with small font that this image is created by Claude Opus 5.6 xHigh from the prompt and code created by Yuri Panchul
```
