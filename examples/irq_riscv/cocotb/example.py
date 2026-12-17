# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU RISC-V interrupt example


import avl_qemu
import cocotb
from irq_env import example_env


@cocotb.test
async def test(dut):
    # Line 0 is the source 64 of the PLIC
    e = example_env("env", None, avl_qemu.RiscvAgent, line=0)
    await e.reset()
    await e.start()
