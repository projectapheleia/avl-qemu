Integration
===========

.. image:: /images/QEMU_Hierarchy.png
   :align: center


Python Integration
------------------

AVL-QEMU is simple to integrate by:

- Instancing the Agent of the architecture of the guest

- Implementing async read and write callbacks

- Declaring active memory ranges associated with the callbacks


The agents are:

.. list-table::
    :header-rows: 1

    * - Agent
      - Guest
      - QEMU machine
      - How the software exits QEMU
    * - :doc:`X86Agent </modules/avl_qemu._x86>`
      - x86
      - PC
      - ``isa-debug-exit`` device at I/O port ``0x501``. Writing ``0x10`` passes.
    * - :doc:`RiscvAgent </modules/avl_qemu._riscv>`
      - RISC-V, 64-bit
      - ``virt``, without firmware
      - Test device at ``0x100000``. Writing ``0x5555`` passes.
    * - :doc:`ArmAgent </modules/avl_qemu._arm>`
      - Arm, 64-bit (AArch64)
      - ``virt``, with a Cortex-A57, without firmware
      - Semihosting call ``SYS_EXIT``. Exiting with the code ``0`` passes.

All agents share the behaviour of :doc:`QemuAgent </modules/avl_qemu._agent>`. The examples use one environment for every guest, and add the agent to it as a CPU:

.. literalinclude:: ../../../examples/riscv/cocotb/example.py
    :language: python

.. literalinclude:: ../../../examples/common/cocotb/example_env.py
    :language: python


Multiple CPUs
-------------

Several agents can run in one simulation, each with its own QEMU. The agents can be of different architectures. \
The pipes and the ranges file of an agent are named after it, so the agents do not need any configuration to keep them apart.

Each agent has its own software, set with the ``qemu_kernel_bin`` factory variable of the agent, and its own memory ranges. \
The callbacks decide what the ranges of each agent reach, so the agents can share one DUT.

The ``examples/system`` example has an x86, a RISC-V and an Arm CPU. Each runs the example test, and sees its own 4KB section \
of the memory of the DUT. The section a store or load belongs to can be seen in bits ``[13:12]`` of its address in the waveforms.

.. literalinclude:: ../../../examples/system/cocotb/example.py
    :language: python

.. note::

    The CPUs are not synchronised with each other, only with the simulation. Each QEMU runs at its own speed between \
    its accesses, so the order in which the accesses of different CPUs reach the DUT can change from run to run.

Bus UVCs
--------

The callbacks of a range are coroutines, so they can run the sequence of a bus UVC. The software then generates the traffic \
of the bus, in place of a sequence of random items.

The ``examples/amba`` example has an Arm CPU, an `avl-axi <https://github.com/projectapheleia/avl-axi>`_ agent and an \
`avl-apb <https://github.com/projectapheleia/avl-apb>`_ agent. The HDL is only the two interfaces. Each UVC is both ends of its bus: \
its manager (requester) is driven by the CPU, and its subordinate (completer) is a memory.

.. list-table::
    :header-rows: 1

    * - Range
      - Address
      - Bus
      - Kind
    * - ``axi_memory``
      - ``0x0F000000``
      - AXI, 64-bit data
      - Speculative: the transactions of a burst of loads or stores are outstanding together, each with its own ID
    * - ``apb_registers``
      - ``0x0F100000``
      - APB, 32-bit data
      - Blocking: the CPU waits for each transfer

A callback is given the address and the size in bytes of an access of the CPU. It converts them to what the bus carries:

- The address is made relative to the start of the range.
- An access wider than the bus, or not aligned to its size, is split into transfers the bus can carry.
- The data and the strobes are moved to the byte lanes of the address. An APB transfer is always of a whole word, \
  so its address is aligned and the strobes select the bytes.

The sequences of the UVCs are set to generate no items of their own (``n_items`` of 0). The callbacks wait for the reset of the buses \
to end, as QEMU starts with the simulation.

.. literalinclude:: ../../../examples/amba/cocotb/example.py
    :language: python
    :pyobject: example_env

The test configures the two UVCs:

.. literalinclude:: ../../../examples/amba/cocotb/example.py
    :language: python
    :pyobject: test

Each UVC writes a trace of its transactions (``env.axi.wtrace.csv``, ``env.axi.rtrace.csv`` and ``env.apb.trace.csv``), \
and the buses are in the VCD.

The HDL sources of an example are those of its ``config.mk``, when it has one. That of this example adds the interfaces of the UVCs:

.. literalinclude:: ../../../examples/amba/config.mk
    :language: make

Interrupts
----------

A signal of the HDL can interrupt the software: the CPU stops what it is doing, or wakes from sleep, and jumps to its \
interrupt handler. Interrupts are supported by every agent.

.. code-block:: python

    cpu = avl_qemu.ArmAgent("cpu", self)
    cpu.add_range("timer", 0x0F000000, 0x1000, self.read, self.write)

    # Line 0 follows the signal
    cpu.add_irq("timer", 0, signal=dut.irq)

``add_irq()`` adds an interrupt line. A line is level sensitive: the interrupt is requested for as long as the line is high. \
With a ``signal`` the line follows it. Without one, the testbench drives the line with ``set_irq(name, level)``.

The lines are inputs of the interrupt controller of the machine, so the software enables and acknowledges them as it would on hardware.

.. list-table::
    :header-rows: 1

    * - Agent
      - Interrupt controller
      - Lines
      - Interrupt seen by the software
    * - ``X86Agent``
      - Two 8259 PICs, at I/O ports ``0x20`` and ``0xA0``. The lines also reach the I/O APIC
      - 5, 10 and 11
      - The IRQ with the number of the line. The other IRQs belong to devices of the machine
    * - ``RiscvAgent``
      - PLIC at ``0x0C000000``
      - 0 to 31
      - Source ``RiscvAgent.IRQ_ID`` (64) + line
    * - ``ArmAgent``
      - GICv2: distributor at ``0x08000000``, CPU interface at ``0x08010000``
      - 0 to 63
      - Shared peripheral interrupt with ID ``ArmAgent.IRQ_ID`` (144) + line

The interrupt controllers do not treat a line which stays high in the same way. The GIC requests the interrupt again when the handler \
completes it. The PIC, as the machine sets it up, requests an interrupt on the rising edge of a line. The PLIC of QEMU also only \
requests one when a line rises.

How it works
~~~~~~~~~~~~

Loads and stores are requests of QEMU. An interrupt is not: it starts in the HDL. The agent therefore sends it on a pipe of \
its own, the event pipe, which QEMU watches while the software runs or sleeps.

Timing
~~~~~~

Without interrupts the software only waits for the simulation in its accesses, and takes no simulation time between them. \
Software which waits for an interrupt needs time to pass, so once an interrupt has been added the simulation advances \
whenever QEMU has no request.

.. warning::

    QEMU and the simulation each run at their own speed. The simulation time at which an access is made, and the instruction \
    at which an interrupt arrives, therefore change from run to run. Write the software as for real hardware, where an \
    interrupt can arrive at any instruction.

There is one fixed point. A change of a line made before the response of a blocking load is seen by the software before \
the instruction after the load. A store is not a fixed point, as QEMU does not wait for it.

This matters when a handler clears the source of its interrupt. If the handler returned straight after the store which \
clears it, QEMU could still have the line high, and on Arm the handler would be entered a second time. \
Reading a register of the device back after the store closes the gap:

.. literalinclude:: ../../../examples/common/c/irq_main.c
    :language: c
    :start-at: /* Called by vectors.s
    :end-before: /* Sleep until n interrupts

.. note::

    Registers which change on their own, such as the status of an interrupt, must not be in a speculative range.

Example
~~~~~~~

There is one interrupt example for each guest: ``examples/irq_x86``, ``examples/irq_riscv`` and ``examples/irq_arm``. \
They run the same C test against the same DUT, a timer. A store to its ``COUNT`` register starts it, and it raises ``irq`` when it \
has counted down. The software starts the timer and sleeps until its handler has run, three times, \
then starts it once more and is interrupted while busy in a loop.

The environment is common to the three examples:

.. literalinclude:: ../../../examples/common/cocotb/irq_env.py
    :language: python
    :pyobject: example_env

The test of each example gives it the agent, and the address and the line of the timer:

.. literalinclude:: ../../../examples/irq_arm/cocotb/example.py
    :language: python
    :pyobject: test

The C test is in ``examples/common/c``, and uses the boot code, linker script and platform of the example of its architecture:

- irq_main.c (the test and its interrupt handler)
- irq.h (the interrupt services the test needs from the machine)

Each interrupt example implements those services for its machine:

- vectors.s (the entry of the CPU to the handler)
- irq.c (the interrupt controller, and masking and sleeping of the CPU)

Speculative Ranges
------------------

By default an access blocks. QEMU waits for the read callback to return the data of a load, and the next access is not \
served until the write callback of a store has returned. A CPU cannot continue past a load without the data, \
so only one access is ever outstanding.

To stress a bus with multiple outstanding loads and stores, a range can be marked speculative:

.. code-block:: python

    self.qemu.add_range("ram", 0x4000800, 0x800, self.read_cb, self.write_cb, speculative=True)

A load from a speculative range is answered at once with predicted data, so QEMU runs ahead and issues further accesses. \
The read callback is called in the background and its data is checked against the prediction. \
A mismatch fails the test, because QEMU has already continued on the predicted data.

A store to a speculative range is posted. The write callback is called in the background, and QEMU continues without waiting for it.

The behaviour is:

- The prediction is the last data written to, or read from, each address.

- An address which has not been accessed yet cannot be predicted. Its first load blocks.

- Accesses to the same addresses stay in order. A load is not issued until an outstanding store to the same addresses \
  has completed, and a store waits in the same way for outstanding loads and stores.

- At most ``MAX_OUTSTANDING`` (16) accesses are outstanding. Further accesses wait for one to complete. \
  The limit can be changed with the ``max_outstanding`` factory variable of the agent.

- QEMU cannot exit until every outstanding access has completed. The device asks the agent to flush when QEMU exits, \
  and waits for the answer.

- The agent reports how many loads were checked, how many stores were posted and the peak number outstanding.

To use your own model of the range, supply ``predict_cb``. It is given the address and size of the load, must not consume time, \
and returns the predicted data or ``None`` to make the load block.

.. warning::

    Only mark a range speculative if its contents are predictable. Memory-like ranges are. Registers which change \
    on their own, such as status bits, counters or read-to-clear fields, are not, and must stay blocking. \
    Nor is memory which another CPU writes: each agent predicts from its own accesses only.

Example Waveforms
-----------------

The DUT of the example is a memory with separate store and load channels. Every request carries an ID and is answered \
four cycles later, so the loads and stores of the software running on QEMU can be seen in the waveforms of the simulation, \
along with the number outstanding on each channel. The callbacks of the example return when the response arrives.

When an example is run with Verilator the signals are written to its ``dump.vcd``. \
The waveforms below are taken from that file, and are the same for every guest. The testbench drives requests on the falling edge of the clock.

**Blocking range**

The C test stores ``0x41`` and loads it back. The load is not issued until the store has its response, \
and QEMU waits for the data of the load before the software continues. There is never more than one access outstanding.

.. wavedrom::

    { "signal": [
        {"name": "clk", "wave": "p..........", "period": 2},
        {"name": "wr_req_valid", "wave": "01.0.................1"},
        {"name": "wr_req_id", "wave": "x4.x.................4", "data": ["0", "1"]},
        {"name": "wr_req_addr[11:0]", "wave": "x4.x.................4", "data": ["000", "004"]},
        {"name": "wr_req_data", "wave": "x4.x.................4", "data": ["41", "cafebabe"]},
        {"name": "wr_rsp_valid", "wave": "0.......1.0..........."},
        {"name": "wr_rsp_id", "wave": "x.......4.x...........", "data": ["0"]},
        {},
        {"name": "rd_req_valid", "wave": "0..........1.0........"},
        {"name": "rd_req_id", "wave": "x..........5.x........", "data": ["0"]},
        {"name": "rd_req_addr[11:0]", "wave": "x..........5.x........", "data": ["000"]},
        {"name": "rd_rsp_valid", "wave": "0.................1.0."},
        {"name": "rd_rsp_id", "wave": "x.................5.x.", "data": ["0"]},
        {"name": "rd_rsp_data", "wave": "x.................5.x.", "data": ["41"]},
        {},
        {"name": "wr_outstanding", "wave": "=.=.......=...........", "data": ["0", "1", "0"]},
        {"name": "rd_outstanding", "wave": "=...........=.......=.", "data": ["0", "1", "0"]}
      ],
      "config": {"hscale": 2}
    }

**Speculative range**

The C test stores eight words and loads them back. QEMU does not wait for any of them: the stores are posted and each load \
is answered at once with the predicted data, so the software has finished the test before the first response arrives.

The stores are driven back to back, with four outstanding at the peak. Each load is issued once the store to its address \
has its response, so loads and stores are outstanding together. The loads are checked against the predictions as their \
responses arrive. QEMU exits after the last response.

.. wavedrom::

    { "signal": [
        {"name": "clk", "wave": "p.................", "period": 2},
        {"name": "wr_req_valid", "wave": "01...............0.................."},
        {"name": "wr_req_id", "wave": "x4.4.4.4.4.4.4.4.x..................", "data": ["2", "3", "4", "5", "6", "7", "8", "9"]},
        {"name": "wr_req_addr[11:0]", "wave": "x4.4.4.4.4.4.4.4.x..................", "data": ["800", "804", "808", "80c", "810", "814", "818", "81c"]},
        {"name": "wr_req_data", "wave": "x4.4.4.4.4.4.4.4.x..................", "data": ["1000", "1001", "1002", "1003", "1004", "1005", "1006", "1007"]},
        {"name": "wr_rsp_valid", "wave": "0.......1...............0..........."},
        {"name": "wr_rsp_id", "wave": "x.......4.4.4.4.4.4.4.4.x...........", "data": ["2", "3", "4", "5", "6", "7", "8", "9"]},
        {},
        {"name": "rd_req_valid", "wave": "0..........1...............0........"},
        {"name": "rd_req_id", "wave": "x..........5.5.5.5.5.5.5.5.x........", "data": ["2", "3", "4", "5", "6", "7", "8", "9"]},
        {"name": "rd_req_addr[11:0]", "wave": "x..........5.5.5.5.5.5.5.5.x........", "data": ["800", "804", "808", "80c", "810", "814", "818", "81c"]},
        {"name": "rd_rsp_valid", "wave": "0.................1...............0."},
        {"name": "rd_rsp_id", "wave": "x.................5.5.5.5.5.5.5.5.x.", "data": ["2", "3", "4", "5", "6", "7", "8", "9"]},
        {"name": "rd_rsp_data", "wave": "x.................5.5.5.5.5.5.5.5.x.", "data": ["1000", "1001", "1002", "1003", "1004", "1005", "1006", "1007"]},
        {},
        {"name": "wr_outstanding", "wave": "=.=.=.=.=.........=.=.=.=...........", "data": ["0", "1", "2", "3", "4", "3", "2", "1", "0"]},
        {"name": "rd_outstanding", "wave": "=...........=.=.=.=.........=.=.=.=.", "data": ["0", "1", "2", "3", "4", "3", "2", "1", "0"]}
      ],
      "config": {"hscale": 1}
    }

Developing C-Tests
------------------

C-Tests are written and developed exactly as you would for any embedded software. The provided example \
uses bare-metal, but using any of the OS libraries supported in QEMU is equally valid.

The test of the examples is in ``examples/common/c``:

- main.c (the test case, common to every guest)

- platform.h (the console and exit services the test needs from the machine)

- common.mk (builds the test with clang and lld)

Each guest then provides, in its ``c`` directory:

- boot.s (simple boot script)

- linker.ld (linker script placing the test in the RAM of the machine, and the memory range hooked by AVL)

- platform.c (the console and exit code of the machine)

- Makefile (the compiler target and flags of the guest)

The memory range hooked by AVL must be at an address the machine does not use. The x86 and RISC-V examples use ``0x4000000``. \
The Arm virt machine has flash there, so the Arm example uses ``0x0F000000``. The address is set by ``avl_buffer`` in linker.ld \
and passed to the environment of the example.
