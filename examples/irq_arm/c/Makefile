# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU Arm interrupt example test
#
# The machine is that of the Arm example, so its boot code, platform and linker script are used

ARM     = ../../arm/c
# Only its sources: its objects must not be taken for those of this test
vpath %.c  $(ARM)
vpath %.s  $(ARM)
vpath %.ld $(ARM)
MAIN    = $(COMMON)/irq_main.c
EXTRA   = vectors.o irq.o

TARGET  = --target=aarch64-none-elf
ARCH    = -mcpu=cortex-a57 -mgeneral-regs-only
CMODEL  =
LDFLAGS = -m aarch64elf -T $(ARM)/linker.ld

include ../../common/c/common.mk
