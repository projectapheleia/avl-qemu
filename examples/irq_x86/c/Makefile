# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU x86 interrupt example test
#
# The machine is that of the x86 example, so its boot code, platform and linker script are used

X86     = ../../x86/c
# Only its sources: its objects must not be taken for those of this test
vpath %.c  $(X86)
vpath %.s  $(X86)
vpath %.ld $(X86)
MAIN    = $(COMMON)/irq_main.c
EXTRA   = vectors.o irq.o

TARGET  = --target=i686-unknown-none-elf
# SSE is not enabled at boot, so its registers are not used
ARCH    = -mgeneral-regs-only
CMODEL  =
LDFLAGS = -m elf_i386 -T $(X86)/linker.ld

include ../../common/c/common.mk
