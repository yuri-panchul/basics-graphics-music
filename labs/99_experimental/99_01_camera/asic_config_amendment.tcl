# The lab's own LibreLane settings, see "The die size" in docs/LibreLane.md.
# scripts/asic/asic_config.tcl sources this file at its end.

# The I2C master from OpenCores, i2c_master_bit_ctrl.v and
# i2c_master_byte_ctrl.v, has #1 delays in its nonblocking assignments,
# for the waveforms of a simulation. The slang front end stops on them
# as unsynthesizable without --ignore-timing, which makes it ignore the
# delays, as the FPGA synthesis tools do. The files stay as downloaded.

set ::env(SLANG_ARGUMENTS) "$::env(SLANG_ARGUMENTS) --ignore-timing"
