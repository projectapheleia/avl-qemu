# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU multiple CPU example


import avl_qemu
import cocotb
from example_env import example_env


@cocotb.test
async def test(dut):
    e = example_env("env", None)

    # Three CPUs of different architectures, each running the example test in its own QEMU.
    # They share the memory of the DUT, with a 4KB section each.
    e.add_cpu("x86", avl_qemu.X86Agent, section=0, kernel="../x86/c/kernel.elf")
    e.add_cpu("riscv", avl_qemu.RiscvAgent, section=1, kernel="../riscv/c/kernel.elf")
    e.add_cpu("arm", avl_qemu.ArmAgent, base=0x0F000000, section=2, kernel="../arm/c/kernel.elf")

    await e.reset()
    await e.start()
    await e.idle()
