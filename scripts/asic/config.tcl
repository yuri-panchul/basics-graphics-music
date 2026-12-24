# User config

set ::env(DESIGN_NAME) asic_top
set ::env(VERILOG_FILES) [glob $::env(DESIGN_DIR)/src/*.{v,sv}]

set ::env(CLOCK_PORT) "clk"

set ::env(FP_SIZING) "absolute"
set ::env(DIE_AREA) {0 0 1000 1000}

set filename $::env(DESIGN_DIR)/$::env(PDK)_$::env(STD_CELL_LIBRARY)_config.tcl

set ::env(ERROR_ON_LINTER_WARNINGS) 0

if { [file exists $filename] == 1} {
  source $filename
}

# The lab's own settings, such as a smaller die, override the ones above,
# see "The die size" in docs/LibreLane.md

set filename $::env(DESIGN_DIR)/asic_config.tcl

if { [file exists $filename] == 1} {
  source $filename
}
