# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU AMBA example
#
# The loads and stores of an Arm CPU are driven onto an AXI and an APB bus by the avl-axi and avl-apb UVCs


import warnings
from collections.abc import Iterator

import avl
import avl_apb
import avl_axi
import avl_qemu
import cocotb
from cocotb.triggers import Event

# avl-apb passes tasks to cocotb's First, which cocotb 2 reports as deprecated on every transfer
warnings.filterwarnings("ignore", category=DeprecationWarning, module="avl_apb")

# Where the CPU sees the buses. Both are in memory unused by the virt machine, and match main.c
AXI_BASE = 0x0F000000
AXI_SIZE = 0x1000
APB_BASE = 0x0F100000
APB_SIZE = 0x1000


def transfers(addr : int, size : int, width : int) -> Iterator[tuple[int, int]]:
    """
    Split an access of the CPU into transfers a bus can carry: each aligned to its own size and no wider than the bus.

    :param addr: The address of the access.
    :type addr: int
    :param size: The size of the access in bytes.
    :type size: int
    :param width: The width of the data bus in bytes.
    :type width: int
    :return: The address and size in bytes of each transfer, lowest address first.
    :rtype: Iterator[tuple[int, int]]
    """
    while size:
        n = width
        while n > size or addr % n:
            n //= 2
        yield addr, n
        addr += n
        size -= n


class example_env(avl.Env):

    def __init__(self, name : str, parent : avl.Component | None) -> None:
        """
        Initialize the example environment: an Arm CPU, an AXI agent and an APB agent.

        Each UVC is both ends of its bus: the manager (requester) is driven by the CPU and the subordinate (completer) is a memory.

        :param name: The name of the environment.
        :type name: str
        :param parent: The parent component in the AVL hierarchy.
        :type parent: avl.Component
        :return: None
        """
        super().__init__(name, parent)

        self.hdl = cocotb.top
        avl.Factory.set_variable(f"{self.get_full_name()}.axi.hdl", self.hdl.axi_if)
        avl.Factory.set_variable(f"{self.get_full_name()}.apb.hdl", self.hdl.apb_if)

        self.axi = avl_axi.Agent("axi", self)
        self.apb = avl_apb.Agent("apb", self)
        self.cpu = avl_qemu.ArmAgent("cpu", self)

        # Width of each data bus in bytes, and the next AXI ID to use
        self.axi_bytes = self.axi.i_f.DATA_WIDTH // 8
        self.apb_bytes = self.apb.i_f.DATA_WIDTH // 8
        self.axi_ids = {"wr": 0, "rd": 0}

        # Set when the buses are out of reset
        self.ready = Event()

        # The memory can have many accesses outstanding, so the CPU does not wait for each one.
        # The registers are a blocking range: each access completes before the CPU continues.
        self.cpu.add_range("axi_memory", AXI_BASE, AXI_SIZE, self.axi_read, self.axi_write, speculative=True)
        self.cpu.add_range("apb_registers", APB_BASE, APB_SIZE, self.apb_read, self.apb_write)

    def _axi_id_(self, channel : str) -> int:
        """
        The ID of the next AXI transaction of a channel. The IDs rotate, so the subordinate is free to respond out of order.

        :param channel: "wr" or "rd".
        :type channel: str
        :return: The ID.
        :rtype: int
        """
        width = self.axi.i_f.ID_W_WIDTH if channel == "wr" else self.axi.i_f.ID_R_WIDTH
        self.axi_ids[channel] = (self.axi_ids[channel] + 1) % (1 << width)
        return self.axi_ids[channel]

    async def axi_write(self, addr : int, size : int, data : int) -> None:
        """
        Store of the CPU to the AXI memory.

        :param addr: The address of the store.
        :type addr: int
        :param size: The size of the store in bytes.
        :type size: int
        :param data: The data of the store.
        :type data: int
        :return: None
        """
        await self.ready.wait()
        for a, n in transfers(addr - AXI_BASE, size, self.axi_bytes):
            # The data and strobes are in the byte lanes of the address
            lane = a % self.axi_bytes
            await self.axi.mseq.write(
                awaddr=a,
                awid=self._axi_id_("wr"),
                awsize=n.bit_length() - 1,
                wdata=[(data & ((1 << (8 * n)) - 1)) << (8 * lane)],
                wstrb=[((1 << n) - 1) << lane],
            )
            data >>= 8 * n

    async def axi_read(self, addr : int, size : int) -> int:
        """
        Load of the CPU from the AXI memory.

        :param addr: The address of the load.
        :type addr: int
        :param size: The size of the load in bytes.
        :type size: int
        :return: The data of the load.
        :rtype: int
        """
        await self.ready.wait()
        data = 0
        shift = 0
        for a, n in transfers(addr - AXI_BASE, size, self.axi_bytes):
            lane = a % self.axi_bytes
            rsp = await self.axi.mseq.read(araddr=a, arid=self._axi_id_("rd"), arsize=n.bit_length() - 1)
            data |= ((int(rsp.get("rdata", idx=0)) >> (8 * lane)) & ((1 << (8 * n)) - 1)) << shift
            shift += 8 * n
        return data

    async def apb_write(self, addr : int, size : int, data : int) -> None:
        """
        Store of the CPU to the APB registers.

        :param addr: The address of the store.
        :type addr: int
        :param size: The size of the store in bytes.
        :type size: int
        :param data: The data of the store.
        :type data: int
        :return: None
        """
        await self.ready.wait()
        for a, n in transfers(addr - APB_BASE, size, self.apb_bytes):
            # APB transfers are of whole words: the strobes select the bytes of the store
            lane = a % self.apb_bytes
            await self.apb.rseq.write(
                psel=1,
                paddr=a - lane,
                pwdata=(data & ((1 << (8 * n)) - 1)) << (8 * lane),
                pstrb=((1 << n) - 1) << lane,
            )
            data >>= 8 * n

    async def apb_read(self, addr : int, size : int) -> int:
        """
        Load of the CPU from the APB registers.

        :param addr: The address of the load.
        :type addr: int
        :param size: The size of the load in bytes.
        :type size: int
        :return: The data of the load.
        :rtype: int
        """
        await self.ready.wait()
        data = 0
        shift = 0
        for a, n in transfers(addr - APB_BASE, size, self.apb_bytes):
            lane = a % self.apb_bytes
            cpl = await self.apb.rseq.read(psel=1, paddr=a - lane)
            data |= ((int(cpl.get("prdata")) >> (8 * lane)) & ((1 << (8 * n)) - 1)) << shift
            shift += 8 * n
        return data

    async def run_phase(self) -> None:
        """
        Run phase: start the clock and take the buses out of reset.

        :return: None
        """
        self.raise_objection()

        cocotb.start_soon(self.clock(self.hdl.clk, 100))
        await self.async_reset(self.hdl.rst_n, duration=100, units="ns", active_high=False)
        self.ready.set()

        self.drop_objection()


@cocotb.test
async def test(dut):
    # AXI: manager and subordinate, with the subordinate a memory
    avl.Factory.set_variable("*.axi.cfg.has_manager", True)
    avl.Factory.set_variable("*.axi.cfg.has_subordinate", True)
    avl.Factory.set_variable("*.axi.cfg.has_monitor", True)
    avl.Factory.set_variable("*.axi.cfg.has_trace", True)
    avl.Factory.set_variable("*.axi.cfg.subordinate_ranges", [(0, AXI_SIZE - 1)])
    avl.Factory.set_override_by_type(avl_axi.SubordinateWriteDriver, avl_axi.SubordinateWriteMemoryDriver)
    avl.Factory.set_override_by_type(avl_axi.SubordinateReadDriver, avl_axi.SubordinateReadMemoryDriver)

    # APB: requester and one completer, with the completer a memory
    avl.Factory.set_variable("*.apb.cfg.has_requester", True)
    avl.Factory.set_variable("*.apb.cfg.num_completer", 1)
    avl.Factory.set_variable("*.apb.cfg.has_monitor", True)
    avl.Factory.set_variable("*.apb.cfg.has_trace", True)
    avl.Factory.set_variable("*.apb.cdrv.ranges", [(0, APB_SIZE - 1)])
    avl.Factory.set_override_by_type(avl_apb.CplDriver, avl_apb.CplMemoryDriver)

    # The traffic is that of the CPU, so the sequences of the UVCs generate none of their own
    avl.Factory.set_variable("*.axi.msqr.mseq.n_items", 0)
    avl.Factory.set_variable("*.apb.rsqr.rseq.n_items", 0)

    e = example_env("env", None)
    await e.start()
