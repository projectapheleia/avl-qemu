# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU RISC-V example test

# Bare-metal 64-bit RISC-V ELF
TARGET  = --target=riscv64-unknown-elf
ARCH    = -march=rv64imac_zicsr -mabi=lp64 -mno-relax
CMODEL  = -mcmodel=medany
LDFLAGS = -m elf64lriscv -T linker.ld

include ../../common/c/common.mk
