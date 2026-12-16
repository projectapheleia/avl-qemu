# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU AMBA example
#
# The HDL is the AXI and APB interfaces of the avl-axi and avl-apb UVCs

VERILOG_SOURCES += $(shell avl-axi-get-verilog) $(shell avl-apb-get-verilog) $(CURDIR)/rtl/example_hdl.sv
