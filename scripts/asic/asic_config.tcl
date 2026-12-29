# User config

# The top module of the chip, from the lab's own asic_top.sv if it has one,
# otherwise from the default asic_top.sv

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

# The library: the files of labs/common and peripherals that
# 07_synthesize_for_asic.bash copies into src and lists in
# library_files.txt, except those the lab replaces with its own

set library {}
set filename $::env(DESIGN_DIR)/library_files.txt

if { [file exists $filename] == 1} {
  set fp [open $filename r]

  foreach line [split [read $fp] "\n"] {
    if { [regexp {\.s?v$} $line] } {
      lappend library $::env(DESIGN_DIR)/src/$line
    }
  }

  close $fp
}

# The text of a file without its comments

proc text_without_comments { f } {
  set fp [open $f r]
  set text [read $fp]
  close $fp

  regsub -all {/\*.*?\*/} $text " " text
  regsub -all {//[^\n]*}  $text " " text
  return $text
}

# The files of the library that the lab uses: those that define a module
# the lab instantiates, or a package it names, directly or through other
# files of the library. The lint then does not warn about the others.

set used ""

foreach f [glob $::env(DESIGN_DIR)/src/*.{v,vh,sv,svh}] {
  if { [lsearch -exact $library $f] < 0} {
    append used [text_without_comments $f]
  }
}

set needed {}
set found  1

while { $found } {
  set found 0

  foreach f $library {
    if { [lsearch -exact $needed $f] >= 0} {
      continue
    }

    set text [text_without_comments $f]

    foreach {- name} [regexp -all -inline \
        {\m(?:module|package)\s+(?:(?:automatic|static)\s+)?([A-Za-z_]\w*)} \
        $text] {

      # The name, then "::" or an instance: "#" of the parameters,
      # or the name of the instance and "(" of its ports

      set use [format {\m%s\M\s*(?:::|#|[A-Za-z_]\w*\s*(?:\[[^]]*\]\s*)*\()} \
          $name]

      if { [regexp $use $used] } {
        lappend needed $f
        append  used $text
        set found 1
        break
      }
    }
  }
}

foreach f [lsort [glob $::env(DESIGN_DIR)/src/*.{v,sv}]] {
  if {    [lsearch -exact $files  $f] < 0
       && (   [lsearch -exact $library $f] < 0
           || [lsearch -exact $needed  $f] >= 0) } {
    lappend files $f
  }
}

set ::env(VERILOG_FILES) $files

# The include files: first in src, then, as in the simulation
# (iverilog -I .. -I ../cpu) and in Quartus (SEARCH_PATH ../cpu), in the
# lab's directory and in its cpu subdirectory, so that an include with the
# name of a subdirectory, such as `include "cpu/yrv_mcu.vh" of 5_4_yrv,
# works although src is flat. src goes first because Verilator searches
# these directories before the one of the including file, and an include
# file of the lab can include one of labs/common, which only src has.
# 07_synthesize_for_asic.bash writes the lab's directory to lab_dir.txt.
# The list is set at once: LibreLane does not see lappend to ::env.

set filename $::env(DESIGN_DIR)/lab_dir.txt

if { [file exists $filename] == 1} {
  set fp [open $filename r]
  set lab_dir [string trim [read $fp]]
  close $fp

  set include_dirs [list $::env(DESIGN_DIR)/src $lab_dir]

  if { [file isdirectory $lab_dir/cpu] } {
    lappend include_dirs $lab_dir/cpu
  }

  set ::env(VERILOG_INCLUDE_DIRS) $include_dirs
}

# The clocks: clk, and slow_clk too if asic_top has this input, so that
# the flip-flops of lab_top on slow_clk get a clock tree and timing checks.
# asic_top.sdc, which 07_synthesize_for_asic.bash copies next to this file,
# gives each of them the clock period below, see its comments. The default
# constraints of LibreLane, base.sdc, give a clock only to the first port.

set ::env(CLOCK_PORT) "clk"

if { [regexp {\minput\s+(?:(?:wire|logic)\s+)?slow_clk\M} \
        [text_without_comments $::env(DESIGN_DIR)/src/asic_top.sv]] } {
    set ::env(CLOCK_PORT) "clk slow_clk"
}

set ::env(PNR_SDC_FILE)     $::env(DESIGN_DIR)/asic_top.sdc
set ::env(SIGNOFF_SDC_FILE) $::env(DESIGN_DIR)/asic_top.sdc

# The clock period of the timing checks, in ns, from the clock frequency
# in MHz that the design assumes: the parameter clk_mhz of asic_top,
# which it passes to lab_top, or 50 if asic_top.sv does not set it

set clk_mhz 50

regexp {\mclk_mhz\s*=\s*([0-9]+(?:\.[0-9]+)?)} \
    [text_without_comments $::env(DESIGN_DIR)/src/asic_top.sv] -> clk_mhz

set ::env(CLOCK_PERIOD) [format %g [expr { 1000.0 / $clk_mhz }]]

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

# At most 6 loads for each driver, instead of the 10 of sky130, and a
# placement density of 45%, instead of the utilization of the core plus
# 10%, which is under 20% for the labs. Without these two settings, the
# labs had many more max slew violations after routing.

set ::env(MAX_FANOUT_CONSTRAINT) 6
set ::env(PL_TARGET_DENSITY_PCT) 45

set ::env(ERROR_ON_LINTER_WARNINGS) 0

# The lab's own settings, such as a smaller die, override the ones above,
# see "The die size" in docs/LibreLane.md. 07_synthesize_for_asic.bash
# copies the lab's asic_config_amendment.tcl next to this file.

set filename $::env(DESIGN_DIR)/asic_config_amendment.tcl

if { [file exists $filename] == 1} {
  source $filename
}
