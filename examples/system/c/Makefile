# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU multiple CPU example
#
# The CPUs run the tests of the single CPU examples

TESTS = ../../x86/c ../../riscv/c ../../arm/c

all:
	@for t in $(TESTS); do $(MAKE) -C $$t || exit 1; done

clean:
	@for t in $(TESTS); do $(MAKE) -C $$t clean || exit 1; done

.PHONY: all clean
