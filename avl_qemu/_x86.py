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

    Interrupts are those of the ISA bus, which reach the PIC and the I/O APIC. The line of add_irq() is the IRQ number.
    Only the IRQs in IRQ_LINES can be used: the others belong to devices of the machine.
    """

    QEMU_SYSTEM = "qemu-system-x86_64"

    # The software passes by writing 0x10 to the isa-debug-exit device
    PASS_EXIT_CODE = 33

    # The interrupts of the ISA bus. IRQ 5, 10 and 11 have no device of the machine which raises them.
    IRQ_CHIP = "ISA"
    IRQ_BASE = 0
    NUM_IRQS = 16
    IRQ_LINES = (5, 10, 11)

    def _machine_args_(self) -> list[str]:
        """
        :return: The QEMU arguments of the x86 PC machine.
        :rtype: list[str]
        """
        # Without -no-reboot a fault the software cannot handle restarts the machine, and the test never ends
        return ["-device", "isa-debug-exit,iobase=0x501,iosize=0x04", "-no-reboot"]

__all__ = ["X86Agent"]
