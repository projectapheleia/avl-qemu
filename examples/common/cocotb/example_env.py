# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU example environment, common to every architecture


import avl
import avl_qemu
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Event, FallingEdge


class example_env(avl.Env):

    # Number of request IDs on each channel of the DUT
    NUM_IDS = 32

    def __init__(self, name : str, parent : avl.Component | None, agent : type[avl_qemu.QemuAgent], base : int = 0x4000000) -> None:
        """
        Initialize the example environment with a QEMU agent whose loads and stores are driven onto the bus of the DUT.

        :param name: The name of the environment.
        :type name: str
        :param parent: The parent component in the AVL hierarchy.
        :type parent: avl.Component
        :param agent: The agent of the architecture of the software, such as avl_qemu.X86Agent.
        :type agent: type[avl_qemu.QemuAgent]
        :param base: The address of the 4KB of memory hooked by AVL, which must be unused by the machine. It matches avl_buffer in linker.ld.
        :type base: int
        :return: None
        """
        super().__init__(name, parent)

        self.hdl = cocotb.top

        # Requests waiting to be driven, free IDs and responses awaited, for the store (wr) and load (rd) channels
        self.queue = {"wr": [], "rd": []}
        self.ids = {"wr": list(range(self.NUM_IDS)), "rd": list(range(self.NUM_IDS))}
        self.pending = {"wr": {}, "rd": {}}

        # Data of each load response, by ID
        self.rdata = {}

        # Qemu agent configuration
        self.qemu = agent("agent", self)

        # Blocking range - QEMU waits for each read
        self.qemu.add_range("blocking_region", base, 0x800, self.read_cb, self.write_cb)

        # Speculative range - QEMU runs ahead on predicted data, giving multiple outstanding loads and stores
        self.qemu.add_range("speculative_region", base + 0x800, 0x800, self.read_cb, self.write_cb, speculative=True)

    async def reset(self) -> None:
        """
        Start the clock, reset the DUT and start driving and monitoring the bus.

        :return: None
        """
        for ch in ("wr", "rd"):
            getattr(self.hdl, f"{ch}_req_valid").value = 0
            getattr(self.hdl, f"{ch}_req_id").value = 0
            getattr(self.hdl, f"{ch}_req_addr").value = 0
        self.hdl.wr_req_data.value = 0
        self.hdl.wr_req_strb.value = 0

        self.hdl.rst_n.value = 0
        cocotb.start_soon(Clock(self.hdl.clk, 10, unit="ns").start())
        for _ in range(2):
            await FallingEdge(self.hdl.clk)
        self.hdl.rst_n.value = 1

        cocotb.start_soon(self._drive_())
        cocotb.start_soon(self._monitor_())

    async def idle(self) -> None:
        """
        Wait for every request to receive its response.

        :return: None
        """
        while self.queue["wr"] or self.queue["rd"] or self.pending["wr"] or self.pending["rd"]:
            await FallingEdge(self.hdl.clk)
        await FallingEdge(self.hdl.clk)

    async def _drive_(self) -> None:
        """
        Drive one queued request per cycle onto each channel. Requests are driven on the falling edge and sampled by the DUT on the rising edge.

        :return: None
        """
        while True:
            await FallingEdge(self.hdl.clk)
            for ch in ("wr", "rd"):
                valid = getattr(self.hdl, f"{ch}_req_valid")
                if not self.queue[ch]:
                    valid.value = 0
                    continue

                fields, accepted = self.queue[ch].pop(0)
                valid.value = 1
                for field, value in fields.items():
                    getattr(self.hdl, f"{ch}_req_{field}").value = value
                accepted.set()

    async def _monitor_(self) -> None:
        """
        Collect the responses of both channels and wake the request waiting on each.

        :return: None
        """
        while True:
            await FallingEdge(self.hdl.clk)
            for ch in ("wr", "rd"):
                if getattr(self.hdl, f"{ch}_rsp_valid").value != 1:
                    continue

                id_ = int(getattr(self.hdl, f"{ch}_rsp_id").value)
                if ch == "rd":
                    self.rdata[id_] = int(self.hdl.rd_rsp_data.value)
                self.ids[ch].append(id_)
                self.pending[ch].pop(id_).set()

    def _request_(self, ch : str, **fields : int) -> tuple[int, Event, Event]:
        """
        Queue a request on a channel.

        :param ch: The channel, "wr" or "rd".
        :type ch: str
        :param fields: The request fields, other than the ID.
        :type fields: int
        :return: The ID of the request, and Events set when it is driven and when its response arrives.
        :rtype: tuple[int, Event, Event]
        """
        id_ = self.ids[ch].pop(0)
        accepted, done = Event(), Event()
        self.pending[ch][id_] = done
        self.queue[ch].append(({"id": id_, **fields}, accepted))
        return id_, accepted, done

    async def read_cb(self, addr : int, size: int) -> int:
        """
        Callback function for read operations from QEMU. Loads the data from the DUT and returns when the response arrives.

        :param addr: The address being read.
        :type addr: int
        :param size: The size of the read operation in bytes.
        :type size: int
        :return: The data read from the DUT.
        :rtype: int
        """
        offset = addr & 0x3
        assert offset + size <= 4, f"Read of {size} bytes at 0x{addr:x} crosses a word of the bus"

        id_, _accepted, done = self._request_("rd", addr=addr & ~0x3)
        await done.wait()
        return (self.rdata.pop(id_) >> (8 * offset)) & ((1 << (8 * size)) - 1)

    async def write_cb(self, addr : int, size: int, data: int) -> None:
        """
        Callback function for write operations from QEMU. Stores the data to the DUT and returns when the response arrives.

        :param addr: The address being written to.
        :type addr: int
        :param size: The size of the write operation in bytes.
        :type size: int
        :param data: The data being written.
        :type data: int
        :return: None
        """
        offset = addr & 0x3
        assert offset + size <= 4, f"Write of {size} bytes at 0x{addr:x} crosses a word of the bus"

        strb = ((1 << size) - 1) << offset
        wdata = (data << (8 * offset)) & 0xFFFFFFFF
        _id, _accepted, done = self._request_("wr", addr=addr & ~0x3, data=wdata, strb=strb)
        await done.wait()
