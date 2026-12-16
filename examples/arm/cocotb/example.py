# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU Arm example


import avl_qemu
import cocotb
from example_env import example_env


@cocotb.test
async def test(dut):
    e = example_env("env", None)
    # The virt machine has flash at 64MB, so the hooked memory is at 240MB
    e.add_cpu("agent", avl_qemu.ArmAgent, base=0x0F000000)
    await e.reset()
    await e.start()
    await e.idle()
