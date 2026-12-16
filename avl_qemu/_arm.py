# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU Arm Agent

from ._agent import QemuAgent


class ArmAgent(QemuAgent):
    """
    Agent for software running on the 64-bit Arm (AArch64) virt machine, without firmware.

    The software is loaded into RAM, which starts at 0x40000000, and exits QEMU with the semihosting call SYS_EXIT.
    The exit code of QEMU is the code given to the call, so the software passes by exiting with 0.
    """

    QEMU_SYSTEM = "qemu-system-aarch64"

    # The software passes by exiting with the code 0
    PASS_EXIT_CODE = 0

    def _machine_args_(self) -> list[str]:
        """
        :return: The QEMU arguments of the Arm virt machine.
        :rtype: list[str]
        """
        return ["-machine", "virt", "-cpu", "cortex-a57", "-semihosting-config", "enable=on,target=native"]

__all__ = ["ArmAgent"]
