# gtkwave::loadFile "dump.vcd"

set all_signals [list]

lappend all_signals tb.clk
lappend all_signals tb.rst
lappend all_signals tb.fft_in_valid
lappend all_signals tb.fft_in
lappend all_signals tb.i_fft_hann.state
lappend all_signals tb.i_fft_hann.fft_stage
lappend all_signals tb.i_fft_hann.fft_bfly
lappend all_signals tb.i_fft_hann.addr_a
lappend all_signals tb.i_fft_hann.addr_b
lappend all_signals tb.i_fft_hann.tw_re
lappend all_signals tb.i_fft_hann.tw_im
lappend all_signals tb.hann_valid
lappend all_signals tb.hann_index
lappend all_signals tb.hann_re
lappend all_signals tb.hann_im
lappend all_signals tb.mic
lappend all_signals tb.i_lab_top.sample_valid
lappend all_signals tb.i_lab_top.fft_in
lappend all_signals tb.i_lab_top.bin_valid
lappend all_signals tb.i_lab_top.bin_index
lappend all_signals tb.i_lab_top.i_levels.mag_1
lappend all_signals tb.i_lab_top.wr_level
lappend all_signals tb.i_lab_top.peak_freq_hz
lappend all_signals tb.i_lab_top.freq_bcd

set num_added [ gtkwave::addSignalsFromList $all_signals ]

gtkwave::/Time/Zoom/Zoom_Full

gtkwave::highlightSignalsFromList "tb.fft_in\[16:0\]"
gtkwave::/Edit/Data_Format/Analog/Step
gtkwave::/Edit/Data_Format/Signed_Decimal
gtkwave::/Edit/Insert_Analog_Height_Extension

gtkwave::highlightSignalsFromList "tb.i_fft_hann.fft_stage\[2:0\]"
gtkwave::/Edit/Data_Format/Decimal

gtkwave::highlightSignalsFromList "tb.i_fft_hann.fft_bfly\[6:0\]"
gtkwave::/Edit/Data_Format/Decimal

gtkwave::highlightSignalsFromList "tb.i_fft_hann.addr_a\[7:0\]"
gtkwave::/Edit/Data_Format/Decimal

gtkwave::highlightSignalsFromList "tb.i_fft_hann.addr_b\[7:0\]"
gtkwave::/Edit/Data_Format/Decimal

gtkwave::highlightSignalsFromList "tb.i_fft_hann.tw_re\[17:0\]"
gtkwave::/Edit/Data_Format/Analog/Step
gtkwave::/Edit/Data_Format/Signed_Decimal
gtkwave::/Edit/Insert_Analog_Height_Extension

gtkwave::highlightSignalsFromList "tb.i_fft_hann.tw_im\[17:0\]"
gtkwave::/Edit/Data_Format/Analog/Step
gtkwave::/Edit/Data_Format/Signed_Decimal
gtkwave::/Edit/Insert_Analog_Height_Extension

gtkwave::highlightSignalsFromList "tb.hann_index\[6:0\]"
gtkwave::/Edit/Data_Format/Decimal

gtkwave::highlightSignalsFromList "tb.hann_re\[17:0\]"
gtkwave::/Edit/Data_Format/Analog/Step
gtkwave::/Edit/Data_Format/Signed_Decimal
gtkwave::/Edit/Insert_Analog_Height_Extension

gtkwave::highlightSignalsFromList "tb.hann_im\[17:0\]"
gtkwave::/Edit/Data_Format/Analog/Step
gtkwave::/Edit/Data_Format/Signed_Decimal
gtkwave::/Edit/Insert_Analog_Height_Extension

gtkwave::highlightSignalsFromList "tb.mic\[23:0\]"
gtkwave::/Edit/Data_Format/Analog/Step
gtkwave::/Edit/Data_Format/Signed_Decimal
gtkwave::/Edit/Insert_Analog_Height_Extension

gtkwave::highlightSignalsFromList "tb.i_lab_top.fft_in\[16:0\]"
gtkwave::/Edit/Data_Format/Analog/Step
gtkwave::/Edit/Data_Format/Signed_Decimal
gtkwave::/Edit/Insert_Analog_Height_Extension

gtkwave::highlightSignalsFromList "tb.i_lab_top.bin_index\[6:0\]"
gtkwave::/Edit/Data_Format/Decimal

gtkwave::highlightSignalsFromList "tb.i_lab_top.i_levels.mag_1\[18:0\]"
gtkwave::/Edit/Data_Format/Analog/Step
gtkwave::/Edit/Data_Format/Decimal
gtkwave::/Edit/Insert_Analog_Height_Extension

gtkwave::highlightSignalsFromList "tb.i_lab_top.wr_level\[8:0\]"
gtkwave::/Edit/Data_Format/Analog/Step
gtkwave::/Edit/Data_Format/Decimal
gtkwave::/Edit/Insert_Analog_Height_Extension

gtkwave::highlightSignalsFromList "tb.i_lab_top.peak_freq_hz\[15:0\]"
gtkwave::/Edit/Data_Format/Decimal
