# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU interrupt example
#
# The DUT is a timer with an interrupt

VERILOG_SOURCES += $(CURDIR)/../common/rtl/example_timer.sv
TOPLEVEL        := example_timer
