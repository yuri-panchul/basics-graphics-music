# gtkwave::loadFile "dump.vcd"

set all_signals [list]

lappend all_signals tb.clk
lappend all_signals tb.rst

lappend all_signals tb.cpu.pc
lappend all_signals tb.imData

lappend all_signals tb.ALUResult
lappend all_signals tb.cpu.TEST5
lappend all_signals tb.cpu.TEST6
lappend all_signals tb.cpu.TEST7
lappend all_signals tb.cpu.TEST10
lappend all_signals tb.cpu.TEST28
lappend all_signals tb.cpu.TEST29

set num_added [ gtkwave::addSignalsFromList $all_signals ]

gtkwave::/Time/Zoom/Zoom_Full
