#Copyright 2025 Apheleia
#
#Description:
# Apheleia Verification Library (AVL) Example

# Makefile

# HDL source files: those of config.mk, if the example has one, otherwise the common DUT
-include $(CURDIR)/config.mk
ifeq ($(VERILOG_SOURCES),)
VERILOG_SOURCES      += $(CURDIR)/../common/rtl/example_hdl.sv
endif
VERILOG_INCLUDE_DIRS +=
COMPILE_ARGS         +=

# TOPLEVEL is the name of the toplevel module in your Verilog or VHDL file
TOPLEVEL             ?= example_hdl
PYTHONPATH           := $(CURDIR)/cocotb:$(CURDIR)/../common/cocotb
export PYTHONPATH

# COCOTB_TEST_MODULES is the basename of the Python test file(s)
COCOTB_TEST_MODULES  ?= example

# Questa / ModelSim workaround
VSIM_ARGS            += -lib work

# Enable VCD trace from Verilator
ifeq ($(SIM), verilator)
EXTRA_ARGS           += --trace --trace-structs --timing
endif

# Default seed
COCOTB_RANDOM_SEED	   		 ?= 1
export COCOTB_RANDOM_SEED

# include cocotb's make rules to take care of the simulator setup
include $(shell cocotb-config --makefiles)/Makefile.sim

# compile c-test
.PHONY: pre_sim
pre_sim:
	$(MAKE) -C c

# The kernel must exist before the simulation starts QEMU
$(COCOTB_RESULTS_FILE): | pre_sim

clean::
	$(MAKE) -C c clean
	rm -rf cocotb/__pycache__/ ../common/cocotb/__pycache__/
	rm -rf *.txt *.xml *.json *.csv *.yaml *.vcd *.png sim.log html transcript modelsim.ini ucli.key
