# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU Arm interrupt example


import avl_qemu
import cocotb
from irq_env import example_env


@cocotb.test
async def test(dut):
    # The virt machine has flash at 64MB, so the timer is at 240MB. Line 0 is the interrupt ID 144 of the GIC
    e = example_env("env", None, avl_qemu.ArmAgent, base=0x0F000000, line=0)
    await e.reset()
    await e.start()
