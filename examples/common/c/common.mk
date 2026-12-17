# Copyright 2025 Apheleia
#
# Description:
# Builds the example test for one architecture. Included by the Makefile of each architecture, which sets:
#
#   TARGET   - the clang target
#   ARCH     - the flags which select the architecture, for the compiler and the assembler
#   CMODEL   - the code model flags, for the compiler only
#   LDFLAGS  - the linker flags
#   MAIN     - the test, by default the one common to every example
#   EXTRA    - objects of the test other than its boot code, platform and main

# clang and lld build for any architecture on any host, so the flow is the same on Linux and macOS
CC      = clang
LD      = ld.lld
KERNEL  = kernel.elf
COMMON  = ../../common/c
MAIN   ?= $(COMMON)/main.c

# C Flags: freestanding, no standard libs
CFLAGS  = $(TARGET) $(ARCH) $(CMODEL) -ffreestanding -O2 -Wall -fno-stack-protector -I$(COMMON)
ASFLAGS = $(TARGET) $(ARCH)

OBJS    = boot.o platform.o main.o $(EXTRA)

all: $(KERNEL)

# Fail with the cause if the compiler found cannot build for the architecture
toolchain:
	@echo 'int x;' | $(CC) $(CFLAGS) -x c -c - -o /dev/null 2>/dev/null || { \
		echo "error: $$(command -v $(CC) || echo $(CC)) cannot build for $(TARGET)."; \
		echo "       Source avl-qemu.sh from the top of the repository in this terminal."; \
		echo "       See step 1 of the Quickstart Guide for the tools to install."; \
		exit 1; }

$(OBJS): | toolchain

$(KERNEL): $(OBJS) linker.ld
	$(LD) $(LDFLAGS) -o $(KERNEL) $(OBJS)

main.o: $(MAIN) $(COMMON)/platform.h
	$(CC) $(CFLAGS) -c $< -o $@

%.o: %.c $(COMMON)/platform.h
	$(CC) $(CFLAGS) -c $< -o $@

%.o: %.s
	$(CC) $(ASFLAGS) -c $< -o $@

clean:
	rm -f *.o $(KERNEL)

.PHONY: all clean toolchain
