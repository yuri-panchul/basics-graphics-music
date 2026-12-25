# User config

set ::env(DESIGN_NAME) asic_top

# The sources: first the files of the lab's sv_file_list.f in its order, as the
# simulation reads them, so that packages come before their users. Then the
# other files in sorted order, as the simulation of a lab without the list
# reads them. 07_synthesize_for_asic.bash copies the files of the lab's
# subdirectories into src, so a line of the list names src/<its file name>.

set files {}
set filename $::env(DESIGN_DIR)/sv_file_list.f

if { [file exists $filename] == 1} {
  set fp [open $filename r]

  foreach line [split [read $fp] "\n"] {
    set f $::env(DESIGN_DIR)/src/[file tail [string trim $line]]

    if {    [regexp {\.s?vh?$} $f]
         && [file tail $f] ne "tb.sv"
         && [file exists $f]
         && [lsearch -exact $files $f] < 0} {
      lappend files $f
    }
  }

  close $fp
}

foreach f [lsort [glob $::env(DESIGN_DIR)/src/*.{v,sv}]] {
  if { [lsearch -exact $files $f] < 0} {
    lappend files $f
  }
}

set ::env(VERILOG_FILES) $files

set ::env(CLOCK_PORT) "clk"

# Slang reads the whole SystemVerilog language, unlike the built-in front end
# of Yosys, and the synthesis checks then see the design across the modules

set ::env(USE_SLANG) 1

set ::env(FP_SIZING) "absolute"
set ::env(DIE_AREA) {0 0 500 500}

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
