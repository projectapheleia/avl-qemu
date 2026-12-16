# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU x86 Agent

from ._agent import QemuAgent


class X86Agent(QemuAgent):
    """
    Agent for software running on an x86 PC machine.

    The software exits QEMU through the isa-debug-exit device at I/O port 0x501.
    A value v written to the port exits QEMU with the code (v << 1) | 1.
    """

    QEMU_SYSTEM = "qemu-system-x86_64"

    # The software passes by writing 0x10 to the isa-debug-exit device
    PASS_EXIT_CODE = 33

    def _machine_args_(self) -> list[str]:
        """
        :return: The QEMU arguments of the x86 PC machine.
        :rtype: list[str]
        """
        return ["-device", "isa-debug-exit,iobase=0x501,iosize=0x04"]

__all__ = ["X86Agent"]
