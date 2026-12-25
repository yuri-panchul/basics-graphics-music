# User config

# The top module of the chip: lab_specific_asic_top if the lab has its own
# lab_specific_asic_top.sv, otherwise asic_top from the default asic_top.sv

if { [file exists $::env(DESIGN_DIR)/src/lab_specific_asic_top.sv] } {
  set ::env(DESIGN_NAME) lab_specific_asic_top
} else {
  set ::env(DESIGN_NAME) asic_top
}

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
# of Yosys

set ::env(USE_SLANG) 1

# By default, slang puts all the modules into one, and it cannot do it
# with a connection of inout ports, such as gpio of lab_top in asic_top.sv,
# see yosys-slang issue #143. With this option, slang keeps the modules
# where it can, and Yosys puts them into one later in the synthesis,
# after the first checks, which see each module on its own.

set ::env(SLANG_ARGUMENTS) "--best-effort-hierarchy"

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
