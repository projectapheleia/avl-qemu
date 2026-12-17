# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU RISC-V interrupt example test
#
# The machine is that of the RISC-V example, so its boot code, platform and linker script are used

RISCV   = ../../riscv/c
# Only its sources: its objects must not be taken for those of this test
vpath %.c  $(RISCV)
vpath %.s  $(RISCV)
vpath %.ld $(RISCV)
MAIN    = $(COMMON)/irq_main.c
EXTRA   = vectors.o irq.o

TARGET  = --target=riscv64-unknown-elf
ARCH    = -march=rv64imac_zicsr -mabi=lp64 -mno-relax
CMODEL  = -mcmodel=medany
LDFLAGS = -m elf64lriscv -T $(RISCV)/linker.ld

include ../../common/c/common.mk
