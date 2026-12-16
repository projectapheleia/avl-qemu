# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU RISC-V Agent

from ._agent import QemuAgent


class RiscvAgent(QemuAgent):
    """
    Agent for software running on the 64-bit RISC-V virt machine, without firmware.

    The software is loaded at the start of RAM, 0x80000000, and exits QEMU through the test device at 0x100000.
    Writing 0x5555 passes. Writing 0x3333 | (code << 16) fails with the exit code.
    """

    QEMU_SYSTEM = "qemu-system-riscv64"

    # The software passes by writing 0x5555 to the test device
    PASS_EXIT_CODE = 0

    def _machine_args_(self) -> list[str]:
        """
        :return: The QEMU arguments of the RISC-V virt machine.
        :rtype: list[str]
        """
        return ["-machine", "virt", "-bios", "none"]

__all__ = ["RiscvAgent"]
