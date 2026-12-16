# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU RISC-V example


import avl_qemu
import cocotb
from example_env import example_env


@cocotb.test
async def test(dut):
    e = example_env("env", None)
    e.add_cpu("agent", avl_qemu.RiscvAgent)
    await e.reset()
    await e.start()
    await e.idle()
