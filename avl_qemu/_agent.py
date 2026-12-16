# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU Agent

import os
import struct
import subprocess
import threading
from collections.abc import Awaitable, Callable

import avl
import cocotb
import cocotb.utils
from cocotb.triggers import Event, NextTimeStep, NullTrigger, Timer

from ._range import Range


class QemuAgent(avl.Agent):
    """
    Agent which runs software on QEMU and serves its accesses to the registered memory ranges.

    This class is common to every architecture. Use the agent of the architecture of the guest, such as
    X86Agent, RiscvAgent or ArmAgent, which supplies the QEMU emulator, its machine arguments and its passing exit code.
    """

    # Name of the QEMU system emulator, found in $QEMU_HOME/bin
    QEMU_SYSTEM = None

    # Exit code of QEMU when the software passes
    PASS_EXIT_CODE = 0

    # Memory of the machine
    MEMORY = "128M"

    # The pipes and the ranges file are named after the agent, so several agents can run in one simulation.
    # The full name of the agent is added to each of the names below.

    # Incoming request parameters
    REQUEST_PIPE = "./AVL_QEMU_IN"
    REQUEST_FMT = '<QIIQI'
    REQUEST_SIZE = struct.calcsize(REQUEST_FMT)
    REQUEST_TYPE = {1: 'Load', 2: 'Store', 3: 'Flush'}

    # Outgoing response parameters
    RESPONSE_PIPE = "./AVL_QEMU_OUT"
    RESPONSE_FMT = '<IQ'

    # Ranges File - defines memory regions
    RANGES_FILE = "./avl_map.txt"

    # Maximum number of memory ranges - must match MAX_REGIONS in the QEMU device (avl.c)
    MAX_RANGES = 16

    # Kernel - c test to be executed on QEMU side
    KERNEL = "./c/kernel.elf"

    # Polling period for checking QEMU process status in nanoseconds
    POLL_PERIOD_NS = 10

    # Maximum number of accesses outstanding at once on speculative ranges - further accesses wait for one to complete
    MAX_OUTSTANDING = 16

    def __init__(self, name: str, parent: avl.Component) -> None:
        """
        Initialize the agent, its communication pipes and the QEMU command.

        :param name: The name of the agent.
        :type name: str
        :param parent: The parent component in the AVL hierarchy.
        :type parent: avl.Component
        :return: None
        """
        super().__init__(name, parent)

        # Create pipe for communication. The default paths are unique to this agent.
        full_name = self.get_full_name()
        self.pipes = {"in":
                        {"path": avl.Factory.get_variable(f"{full_name}.request_pipe", f"{self.REQUEST_PIPE}.{full_name}"), "fd": None},
                      "out":
                        {"path": avl.Factory.get_variable(f"{full_name}.response_pipe", f"{self.RESPONSE_PIPE}.{full_name}"), "fd": None}
                      }

        # File which gives the pipes and the memory ranges to the QEMU device
        root, ext = os.path.splitext(self.RANGES_FILE)
        self.ranges_file = avl.Factory.get_variable(f"{full_name}.ranges_file", f"{root}.{full_name}{ext}")
        self._open_pipe_()

        # Handle to the QEMU process
        self.qemu_proc = None

        # First failure of the link to QEMU, reported by run_phase
        self.error_ = None

        # Supported ranges
        self.ranges = []

        # Accesses to speculative ranges which QEMU has not waited for: loads being checked and stores in progress
        self.max_outstanding = avl.Factory.get_variable(f"{self.get_full_name()}.max_outstanding", self.MAX_OUTSTANDING)
        self.outstanding_ = []
        self.completed_ = Event()
        self.speculative_loads = 0
        self.posted_stores = 0
        self.peak_outstanding = 0

        # Set once QEMU has been started - there are no requests to poll for before then
        self.started_ = Event()

        # Set once the request handler has served every request and stopped
        self.drained_ = Event()

        # The QEMU system emulator. This can be overridden by the user to specify a different build.
        qemu_bin = avl.Factory.get_variable(
            f"{self.get_full_name()}.qemu_bin",
            os.path.join(os.environ.get("QEMU_HOME", os.path.expanduser("~")), "bin", str(self.QEMU_SYSTEM)),
        )

        # The kernel binary to be loaded by QEMU. This can be overridden by the user to specify a different test program.
        qemu_kernel = avl.Factory.get_variable(f"{self.get_full_name()}.qemu_kernel_bin", self.KERNEL)

        self.qemu_cmd = [
                        qemu_bin,
                        *self._machine_args_(),
                        "-kernel", qemu_kernel,
                        "-m", self.MEMORY,
                        "-display", "none",
                        "-serial", "mon:stdio",
                        "-device", f"avl-hook,file={self.ranges_file}",
        ]

        # Monitor / Handle memory access from qemu in a separate thread
        cocotb.start_soon(self._handle_pipe_())

    def _machine_args_(self) -> list[str]:
        """
        The QEMU arguments which select and configure the machine of the architecture.

        :return: The arguments.
        :rtype: list[str]
        """
        return []

    def add_range(
        self,
        name: str,
        start: int,
        size: int,
        read_cb: Callable[[int, int], Awaitable[int]],
        write_cb: Callable[[int, int, int], Awaitable[None]],
        speculative: bool = False,
        predict_cb: Callable[[int, int], int | None] | None = None,
    ) -> None:
        """
        Add a memory range to the agent's configuration.

        By default a read blocks QEMU until read_cb returns, so only one read is ever outstanding.

        A speculative range lets QEMU run ahead. A read is answered at once with predicted data and read_cb
        is called in the background, so several reads can be outstanding. The test fails if the data returned
        by read_cb differs from the prediction. A store is posted: write_cb is also called in the background,
        so several stores can be outstanding. Accesses to the same addresses stay in order, and QEMU cannot
        exit until every outstanding access has completed. Only mark a range speculative if its contents are predictable:
        memory-like ranges are, registers which change on their own (status, counters, read-to-clear) are not.

        The prediction is the last data written to, or read from, each address. An address which has not been
        accessed yet cannot be predicted, and its first read blocks. Supply predict_cb to use your own model.

        :param name: The name of the memory range.
        :type name: str
        :param start: The starting address of the memory range.
        :type start: int
        :param size: The size of the region
        :type size: int
        :param read_cb: async callback (addr, size) returning the data read from this range.
        :type read_cb: Callable[[int, int], Awaitable[int]]
        :param write_cb: async callback (addr, size, data) for write operations on this range.
        :type write_cb: Callable[[int, int, int], Awaitable[None]]
        :param speculative: answer reads from a prediction and check them in the background.
        :type speculative: bool
        :param predict_cb: callback (addr, size) returning the predicted data, or None to block. Implies speculative. It must not consume time.
        :type predict_cb: Callable[[int, int], int | None] | None
        :return: None
        """

        self.ranges.append(Range(name, start, size, read_cb, write_cb, speculative or predict_cb is not None, predict_cb))

    def _open_pipe_(self) -> None:
        """
        Open a communication pipe for the agent.

        This method can be overridden to implement specific communication protocols or channels.

        By default new pipes are created at the specified paths and opened for non-blocking read/write operations.

        :return: None
        """
        for p,v in self.pipes.items():
            if os.path.exists(v["path"]):
                os.remove(v["path"])
            os.mkfifo(v["path"])
            self.pipes[p]["fd"] = os.open(v["path"], os.O_RDWR | os.O_NONBLOCK)

    def _close_pipe_(self) -> None:
        """
        Close the communication pipe for the agent.

        This method can be overridden to implement specific cleanup procedures for communication channels.

        By default, it closes any open file descriptors for the pipes and removes the pipe files from the filesystem.

        :return: None
        """

        for v in self.pipes.values():
            if v["fd"] is not None:
                os.close(v["fd"])
                v["fd"] = None
            if os.path.exists(v["path"]):
                os.remove(v["path"])

    async def _handle_pipe_(self) -> None:
        """
        Handle incoming requests from QEMU through the communication pipe.

        This method continuously reads from the input pipe, processes requests based on their type (fetch, load, store), and sends responses back through the output pipe.

        By default no time is consumed when there are no requests, allowing for efficient communication without unnecessary delays.

        Any failure while reading or serving a request kills QEMU and is reported by run_phase.
        """

        try:
            # Polling consumes no simulation time, so it must not start before QEMU can send a request
            await self.started_.wait()

            while True:
                # Pipes are closed once QEMU has exited
                if self.pipes["in"]["fd"] is None:
                    break

                # Only an empty pipe is expected here - any other error is a broken link
                try:
                    data = os.read(self.pipes["in"]["fd"], self.REQUEST_SIZE)
                except BlockingIOError:
                    if self.qemu_proc and self.qemu_proc.poll() is not None:
                        break
                    await NullTrigger()
                    continue
                except OSError as e:
                    self._abort_(e)
                    break

                if not data:
                    await NextTimeStep()
                    continue

                # A failed request cannot be recovered - QEMU may be blocked waiting on the response
                try:
                    await self._dispatch_(data)
                except Exception as e:
                    self._abort_(e)
                    break
        finally:
            self.drained_.set()

    async def _dispatch_(self, data: bytes) -> None:
        """
        Decode a single request from QEMU, call the callback of its memory range and, for a load, send the response.

        :param data: The raw request packet read from the pipe.
        :type data: bytes
        :raises ValueError: If the request is malformed or the callback returns data wider than the access.
        :return: None
        """
        # Requests are written atomically by QEMU, so a short read means the stream is corrupt
        if len(data) != self.REQUEST_SIZE:
            raise ValueError(f"Short request from QEMU: {len(data)} of {self.REQUEST_SIZE} bytes")

        # Unpack the packet
        addr, size, type_, data_, region_id = struct.unpack(self.REQUEST_FMT, data)

        if type_ == 3: # FLUSH
            # QEMU is about to exit - hold it until every outstanding access has completed
            await self._wait_idle_()
            self._respond_(0)
            return

        if region_id >= len(self.ranges):
            raise ValueError(f"Request from QEMU for unknown region {region_id} (addr=0x{addr:x})")

        r = self.ranges[region_id]

        if type_ == 2: # STORE
            # Accesses to the same data stay in order
            await self._wait_overlap_(addr, size)
            self._record_(r, addr, size, data_)

            if not r.speculative:
                # Blocking store - the next request is not served until the callback returns
                await r.write_cb(addr, size, data_)
                return

            # Posted store - the callback completes in the background
            self.posted_stores += 1
            await self._post_("store", addr, size, r.write_cb(addr, size, data_))
            return

        # LOAD
        predicted = self._predict_(r, addr, size) if r.speculative else None

        if predicted is None:
            # Blocking read - QEMU waits for the callback
            await self._wait_overlap_(addr, size)
            rdata = await r.read_cb(addr, size)
            self._check_data_(r, addr, size, rdata)
            self._record_(r, addr, size, rdata)
            self._respond_(rdata)
            return

        # Speculative read - QEMU continues on the prediction, the callback checks it in the background
        self._check_data_(r, addr, size, predicted)
        self.speculative_loads += 1
        await self._post_("load", addr, size, self._check_read_(r, addr, size, predicted), respond=predicted)

    async def _post_(self, kind: str, addr: int, size: int, access: Awaitable, respond: int | None = None) -> None:
        """
        Start an access in the background and track it until it completes.

        The access starts after the outstanding accesses which overlap it, so accesses to the same data stay in order.

        :param kind: "load" or "store".
        :type kind: str
        :param access: The awaitable which performs the access.
        :type access: Awaitable
        :param respond: Data to send to QEMU once the access is accepted, for a load.
        :type respond: int | None
        :return: None
        """
        while len(self.outstanding_) >= self.max_outstanding:
            self.completed_.clear()
            await self.completed_.wait()

        if respond is not None:
            self._respond_(respond)

        after = [e for e in self.outstanding_ if self._overlap_(e, addr, size)]
        entry = {"kind": kind, "addr": addr, "size": size, "done": Event()}
        self.outstanding_.append(entry)
        self.peak_outstanding = max(self.peak_outstanding, len(self.outstanding_))
        cocotb.start_soon(self._run_posted_(entry, after, access))

    async def _run_posted_(self, entry: dict, after: list[dict], access: Awaitable) -> None:
        """
        Run a posted access. A failure cannot be recovered, as QEMU has already continued, and fails the test.

        :return: None
        """
        try:
            for e in after:
                await e["done"].wait()
            await access
        except Exception as e:
            self._abort_(e)
        finally:
            self.outstanding_.remove(entry)
            entry["done"].set()
            self.completed_.set()

    @staticmethod
    def _overlap_(entry: dict, addr: int, size: int) -> bool:
        """
        :return: True if an outstanding access overlaps the given addresses.
        :rtype: bool
        """
        return addr < entry["addr"] + entry["size"] and entry["addr"] < addr + size

    async def _wait_overlap_(self, addr: int, size: int) -> None:
        """
        Wait for the outstanding accesses which overlap an access.

        :return: None
        """
        for entry in list(self.outstanding_):
            if self._overlap_(entry, addr, size):
                await entry["done"].wait()

    async def _wait_idle_(self) -> None:
        """
        Wait for every outstanding access to complete.

        :return: None
        """
        while self.outstanding_:
            await self.outstanding_[0]["done"].wait()

    async def _check_read_(self, r: Range, addr: int, size: int, predicted: int) -> None:
        """
        Perform the real read of a speculative read and check it against the prediction.

        :raises ValueError: If the data read differs from the prediction.
        :return: None
        """
        rdata = await r.read_cb(addr, size)
        if rdata != predicted:
            raise ValueError(f"Speculative read of range '{r.name}' at 0x{addr:x} ({size} bytes) predicted 0x{predicted:x} but read 0x{rdata:x}")

    def _respond_(self, rdata: int) -> None:
        """
        Send read data back to QEMU.

        :param rdata: The read data.
        :type rdata: int
        :return: None
        """
        os.write(self.pipes["out"]["fd"], struct.pack(self.RESPONSE_FMT, 1, rdata))

    def _check_data_(self, r: Range, addr: int, size: int, rdata: int) -> None:
        """
        Check read data is an unsigned integer which fits the access.

        :raises ValueError: If the data is not valid for the access.
        :return: None
        """
        if not isinstance(rdata, int) or rdata < 0 or rdata >> (8 * size):
            raise ValueError(f"Range '{r.name}' returned {rdata!r} for a {size} byte read at 0x{addr:x}")

    def _predict_(self, r: Range, addr: int, size: int) -> int | None:
        """
        Predict the data of a read of a speculative range.

        :return: The predicted data, or None if the read cannot be predicted and must block.
        :rtype: int | None
        """
        if r.predict_cb is not None:
            return r.predict_cb(addr, size)

        try:
            return int.from_bytes(bytes(r.shadow[addr + i] for i in range(size)), "little")
        except KeyError:
            return None

    def _record_(self, r: Range, addr: int, size: int, data: int) -> None:
        """
        Record the data of an access in the default model of a speculative range.

        :return: None
        """
        if r.speculative and r.predict_cb is None:
            for i, b in enumerate((data & ((1 << (8 * size)) - 1)).to_bytes(size, "little")):
                r.shadow[addr + i] = b

    def _abort_(self, error: Exception) -> None:
        """
        Record a failure of the link to QEMU and kill QEMU.

        Killing QEMU ends the wait in run_phase, which reports the recorded error.

        :param error: The exception which broke the link.
        :type error: Exception
        :return: None
        """
        if self.error_ is None:
            self.error_ = error
        if self.qemu_proc and self.qemu_proc.poll() is None:
            self.qemu_proc.kill()

    def _qemu_stdout_reader_(self, proc : subprocess.Popen) -> None:
        """
        Read the stdout of the QEMU process and log it.

        :param proc: The subprocess.Popen object representing the QEMU process.
        :type proc: subprocess.Popen
        :return: None
        """
        try:
            for line in proc.stdout:
                self.info(f"[QEMU] {line.rstrip()}")
        finally:
            proc.stdout.close()

    async def run_phase(self) -> None:
        """
        Run the main phase of the agent.

        Create the qemu instance and handle communication through the pipe.
        """

        self.raise_objection()

        # Create file with memory ranges for plugin
        assert len(self.ranges) > 0, "At least one memory range must be added to the agent configuration using add_range() before running the agent."
        assert len(self.ranges) <= self.MAX_RANGES, f"A maximum of {self.MAX_RANGES} memory ranges can be added to the agent configuration, as limited by the QEMU device."

        if os.path.exists(self.ranges_file):
            os.remove(self.ranges_file)

        with open(self.ranges_file, "w") as f:
            f.write(f"{self.pipes['in']['path']},{self.pipes['out']['path']}\n")
            for r in self.ranges:
                f.write(f"0x{r.start:x},0x{r.size:x}\n")

        # Start the qemu process and read its output
        self.qemu_proc = subprocess.Popen(
                                self.qemu_cmd,
                                stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT,
                                bufsize=1,
                                universal_newlines=True
                            )

        self.started_.set()

        threading.Thread(target=self._qemu_stdout_reader_, args=(self.qemu_proc,), daemon=True).start()

        # Wait for QEMU to exit
        while self.qemu_proc.poll() is None:
            await Timer(self.POLL_PERIOD_NS, unit="ns")

        # QEMU has exited - serve the stores it sent before exiting, then close and remove the pipes
        await self.drained_.wait()
        self._close_pipe_()

        # A failure on the AVL side killed QEMU - report the cause, not the exit code
        if self.error_ is not None:
            self.fatal(f"QEMU killed after request handling failed: {type(self.error_).__name__}: {self.error_}")

        # QEMU flushes before it exits, so nothing should be outstanding - wait in case it could not
        await self._wait_idle_()

        if self.error_ is not None:
            self.fatal(f"{type(self.error_).__name__}: {self.error_}")

        if self.speculative_loads or self.posted_stores:
            self.info(f"{self.speculative_loads} speculative loads checked, {self.posted_stores} stores posted, peak of {self.peak_outstanding} outstanding")

        # Check exit code
        if self.qemu_proc.returncode != self.PASS_EXIT_CODE:
            self.fatal(f"QEMU exited with code {self.qemu_proc.returncode}")

        self.drop_objection()

__all__ = ["QemuAgent"]
