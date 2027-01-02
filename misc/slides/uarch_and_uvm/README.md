# Slides about microarchitecture and UVM

Diagrams of labs for 16:9 presentation slides, as SVG and PNG:

* [4_2_9_a_plus_b_using_wrapped_fifos](4_2_9_a_plus_b_using_wrapped_fifos): the design,
  its current testbench and a UVM testbench for it
* [4_3_4_pow_5_pipelined_with_credit_counter](4_3_4_pow_5_pipelined_with_credit_counter):
  the design, three variants of it, its current testbench and a UVM testbench for it

Each directory has a `make_diagrams.py` that draws its diagrams with the shared code in
[slide_lib.py](slide_lib.py) and exports them to PNG with Inkscape.
