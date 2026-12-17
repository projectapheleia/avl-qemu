# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU x86 interrupt example


import avl_qemu
import cocotb
from irq_env import example_env


@cocotb.test
async def test(dut):
    # The line is IRQ 5 of the PIC
    e = example_env("env", None, avl_qemu.X86Agent, line=5)
    await e.reset()
    await e.start()
