# The timing constraints of the chip, for the placement, the clock tree,
# the routing and the signoff timing checks. They are those of the default
# constraints file of LibreLane 3.0.17, librelane/scripts/base.sdc, with
# one change: every port in CLOCK_PORT gets a clock, not only the first.
# asic_config.tcl puts slow_clk there too if asic_top has this input, so that
# the flip-flops of lab_top on slow_clk get a clock tree and timing checks.

# Each clock has the period CLOCK_PERIOD. On the FPGA boards, slow_clk
# comes from clk through a divider, but on the chip it is a pin of its own,
# and its edges have no known relation to those of clk. So the clocks are
# asynchronous: the checks time the paths inside each clock, not the paths
# from one clock to another. The inputs and the outputs are timed against
# the first clock, clk, as in base.sdc, so the paths from the inputs to
# the flip-flops on slow_clk and from them to the outputs are not timed.

set clock_inputs {}

foreach port $::env(CLOCK_PORT) {
    create_clock [get_ports $port] -name $port -period $::env(CLOCK_PERIOD)
    lappend clock_inputs [get_ports $port]
}

set clocks [all_clocks]
set io_clock [get_clocks [lindex $::env(CLOCK_PORT) 0]]

if { [llength $::env(CLOCK_PORT)] > 1 } {
    set groups {}

    foreach port $::env(CLOCK_PORT) {
        lappend groups -group [get_clocks $port]
    }

    set_clock_groups -name asynchronous_clocks -asynchronous {*}$groups
}

# The inputs other than the clocks

set data_inputs {}

foreach input [all_inputs] {
    if { [lsearch -exact $clock_inputs $input] < 0 } {
        lappend data_inputs $input
    }
}

set input_delay_value  [expr $::env(CLOCK_PERIOD) * $::env(IO_DELAY_CONSTRAINT) / 100]
set output_delay_value [expr $::env(CLOCK_PERIOD) * $::env(IO_DELAY_CONSTRAINT) / 100]
puts "\[INFO] Setting output delay to: $output_delay_value"
puts "\[INFO] Setting input delay to: $input_delay_value"

set_input_delay  $input_delay_value  -clock $io_clock $data_inputs
set_output_delay $output_delay_value -clock $io_clock [all_outputs]

set_max_fanout $::env(MAX_FANOUT_CONSTRAINT) [current_design]

if { [info exists ::env(MAX_TRANSITION_CONSTRAINT)] } {
    set_max_transition $::env(MAX_TRANSITION_CONSTRAINT) [current_design]
}

if { [info exists ::env(MAX_CAPACITANCE_CONSTRAINT)] } {
    set_max_capacitance $::env(MAX_CAPACITANCE_CONSTRAINT) [current_design]
}

if { ![info exists ::env(SYNTH_CLK_DRIVING_CELL)] } {
    set ::env(SYNTH_CLK_DRIVING_CELL) $::env(SYNTH_DRIVING_CELL)
}

set_driving_cell \
    -lib_cell [lindex [split $::env(SYNTH_DRIVING_CELL) "/"] 0] \
    -pin [lindex [split $::env(SYNTH_DRIVING_CELL) "/"] 1] \
    $data_inputs

set_driving_cell \
    -lib_cell [lindex [split $::env(SYNTH_CLK_DRIVING_CELL) "/"] 0] \
    -pin [lindex [split $::env(SYNTH_CLK_DRIVING_CELL) "/"] 1] \
    $clock_inputs

set cap_load [expr $::env(OUTPUT_CAP_LOAD) / 1000.0]
puts "\[INFO] Setting load to: $cap_load"
set_load $cap_load [all_outputs]

puts "\[INFO] Setting clock uncertainty to: $::env(CLOCK_UNCERTAINTY_CONSTRAINT)"
set_clock_uncertainty $::env(CLOCK_UNCERTAINTY_CONSTRAINT) $clocks

puts "\[INFO] Setting clock transition to: $::env(CLOCK_TRANSITION_CONSTRAINT)"
set_clock_transition $::env(CLOCK_TRANSITION_CONSTRAINT) $clocks

puts "\[INFO] Setting timing derate to: $::env(TIME_DERATING_CONSTRAINT)%"
set_timing_derate -early [expr 1-[expr $::env(TIME_DERATING_CONSTRAINT) / 100.0]]
set_timing_derate -late [expr 1+[expr $::env(TIME_DERATING_CONSTRAINT) / 100.0]]

# Ideal clocks before the clock tree, propagated after it, as LibreLane
# sets OPENLANE_SDC_IDEAL_CLOCKS

if { [info exists ::env(OPENLANE_SDC_IDEAL_CLOCKS)] && $::env(OPENLANE_SDC_IDEAL_CLOCKS) } {
    unset_propagated_clock [all_clocks]
} else {
    set_propagated_clock [all_clocks]
}
