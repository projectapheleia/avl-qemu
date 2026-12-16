# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU AMBA example test
#
# The machine is that of the Arm example, so its boot code, platform and linker script are used

ARM     = ../../arm/c
VPATH   = $(ARM)
MAIN    = main.c

TARGET  = --target=aarch64-none-elf
ARCH    = -mcpu=cortex-a57 -mgeneral-regs-only
CMODEL  =
LDFLAGS = -m aarch64elf -T $(ARM)/linker.ld

include ../../common/c/common.mk
