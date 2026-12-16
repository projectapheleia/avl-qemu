# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU Arm example test

# Bare-metal 64-bit Arm ELF. The floating point registers are not enabled at boot, so they are not used.
TARGET  = --target=aarch64-none-elf
ARCH    = -mcpu=cortex-a57 -mgeneral-regs-only
CMODEL  =
LDFLAGS = -m aarch64elf -T linker.ld

include ../../common/c/common.mk
