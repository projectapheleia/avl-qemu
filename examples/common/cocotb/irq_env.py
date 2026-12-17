# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU interrupt example environment, common to every architecture
#
# The timer of the DUT interrupts the software of a CPU


import avl
import avl_qemu
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge

# Size of the range of the timer
TIMER_SIZE = 0x1000


class example_env(avl.Env):

    def __init__(self, name : str, parent : avl.Component | None, agent : type[avl_qemu.QemuAgent], base : int = 0x4000000, line : int = 0) -> None:
        """
        Initialize the example environment: a CPU whose loads and stores reach the registers of the timer, and which the timer interrupts.

        :param name: The name of the environment.
        :type name: str
        :param parent: The parent component in the AVL hierarchy.
        :type parent: avl.Component
        :param agent: The agent of the architecture of the software, such as avl_qemu.ArmAgent.
        :type agent: type[avl_qemu.QemuAgent]
        :param base: The address at which the CPU sees the timer, which must be unused by the machine. It matches avl_buffer in linker.ld.
        :type base: int
        :param line: The interrupt line of the agent which the timer drives. It matches TIMER_IRQ in irq.c.
        :type line: int
        :return: None
        """
        super().__init__(name, parent)

        self.hdl = cocotb.top
        self.base = base
        self.cpu = agent("cpu", self)

        # Registers change on their own, so the range is not speculative: the CPU waits for each load
        self.cpu.add_range("timer", base, TIMER_SIZE, self.read, self.write)

        # The line follows the interrupt of the timer
        self.cpu.add_irq("timer", line, signal=self.hdl.irq)

    async def reset(self) -> None:
        """
        Start the clock and reset the DUT.

        :return: None
        """
        self.hdl.wr_valid.value = 0
        self.hdl.wr_addr.value = 0
        self.hdl.wr_data.value = 0
        self.hdl.rd_addr.value = 0

        self.hdl.rst_n.value = 0
        cocotb.start_soon(Clock(self.hdl.clk, 10, unit="ns").start())
        for _ in range(2):
            await FallingEdge(self.hdl.clk)
        self.hdl.rst_n.value = 1

    async def write(self, addr : int, size : int, data : int) -> None:
        """
        Store of the CPU to a register of the timer. The registers are 32 bits and the software stores whole registers.

        :param addr: The address of the store.
        :type addr: int
        :param size: The size of the store in bytes.
        :type size: int
        :param data: The data of the store.
        :type data: int
        :return: None
        """
        await FallingEdge(self.hdl.clk)
        self.hdl.wr_valid.value = 1
        self.hdl.wr_addr.value = addr - self.base
        self.hdl.wr_data.value = data
        await FallingEdge(self.hdl.clk)
        self.hdl.wr_valid.value = 0

    async def read(self, addr : int, size : int) -> int:
        """
        Load of the CPU from a register of the timer.

        :param addr: The address of the load.
        :type addr: int
        :param size: The size of the load in bytes.
        :type size: int
        :return: The data of the load.
        :rtype: int
        """
        await FallingEdge(self.hdl.clk)
        self.hdl.rd_addr.value = addr - self.base
        await FallingEdge(self.hdl.clk)
        return int(self.hdl.rd_data.value)
