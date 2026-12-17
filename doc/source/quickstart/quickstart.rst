Quickstart Guide
================

This guide takes you from a clean machine to a passing example. It covers the tools to install, the AVL-QEMU library, \
the custom QEMU build and the examples.

Before you start, you should have a basic understanding of `AVL <https://avl-core.readthedocs.io/en/latest/>`_, \
`cocotb <https://docs.cocotb.org/en/stable/>`_ and `QEMU <https://www.qemu.org/>`_.

AVL-QEMU supports `CocoTB2.0 <https://docs.cocotb.org/en/development/upgrade-2.0.html>`_.

Supported Platforms
-------------------

- Linux (x86_64)

- macOS (Apple Silicon)

Supported Guests
----------------

- x86, on the PC machine of QEMU

- RISC-V, 64-bit, on the virt machine of QEMU

- Arm, 64-bit (AArch64), on the virt machine of QEMU

Step 1: Install the Tools
-------------------------

You need Python 3.10 or later, an HDL simulator, the tools to build QEMU from source, and `clang <https://clang.llvm.org/>`_ with `lld <https://lld.llvm.org/>`_ for the example software.

The commands below use `Verilator <https://www.veripool.org/verilator/>`_ as the simulator. Any simulator supported by cocotb can be used instead.

**Linux (Debian / Ubuntu)**

.. code-block:: bash

    sudo apt install build-essential git python3 python3-venv python3-dev \
        ninja-build pkg-config libglib2.0-dev libpixman-1-dev flex bison \
        clang lld verilator graphviz

**macOS** (using `Homebrew <https://brew.sh/>`_)

.. code-block:: bash

    xcode-select --install
    brew install python ninja pkgconf glib pixman \
        llvm lld verilator graphviz

`Graphviz <https://graphviz.org/download/>`_ is only needed to build the documentation.

Step 2: Install AVL-QEMU
------------------------

A script is provided to create a Python virtual environment, install AVL-QEMU in editable mode with all dependencies \
and select Verilator as the default simulator. Source it from the top of the repository:

.. code-block:: bash

    git clone https://github.com/projectapheleia/avl-qemu.git
    cd avl-qemu
    source avl-qemu.sh

Source the script again in every new terminal.

On macOS the script also puts the LLVM of Homebrew on the ``PATH``, so that one compiler builds the example software for every architecture.

If you only want the library, and not the examples, it can be installed directly:

.. code-block:: bash

    # From PyPI
    pip install avl-qemu

    # From source
    pip install .

    # From source, editable, with the development tools
    pip install --editable .[dev]

Step 3: Build QEMU With the AVL Device
--------------------------------------

AVL-QEMU relies on a custom QEMU device, ``avl-hook``, which can only be added when QEMU is built from source.

The ``install-qemu-avl-device`` command, installed in step 2, clones QEMU, adds the device and builds it for every supported guest. \
The build takes several minutes. Use ``--arch`` to build only the guests you need.

.. code-block:: bash

    install-qemu-avl-device --path ~/qemu-avl

When it finishes it prints the ``QEMU_HOME`` to use. Set it in every terminal that runs a simulation:

.. code-block:: bash

    export QEMU_HOME=~/qemu-avl/build/qemu-bundle/usr/local

To check the build:

.. code-block:: bash

    $QEMU_HOME/bin/qemu-system-x86_64 -device help | grep avl-hook
    $QEMU_HOME/bin/qemu-system-riscv64 -device help | grep avl-hook
    $QEMU_HOME/bin/qemu-system-aarch64 -device help | grep avl-hook

The options of the command are:

.. code-block:: text

    usage: install-qemu-avl-device [-h] --path PATH [--clean] [--nproc NPROC]
                                   [--arch {arm,riscv,x86} [{arm,riscv,x86} ...]]

    options:
      -h, --help     show this help message and exit
      --path PATH    Install Path
      --clean        Clean existing installation
      --nproc NPROC  Number of processors to use when building QEMU (default: all)
      --arch         Guest architectures to build QEMU for (default: all)

.. warning::

    ``--clean`` deletes the directory given by ``--path`` before cloning. It is required to rebuild into an existing path, \
    for example after a failed build or after a change to the device.

See :doc:`install-qemu-avl-device </modules/avl_qemu.tools.install_qemu_avl_device>` for more information.

Step 4: Run an Example
----------------------

There is one example for each guest: ``examples/x86``, ``examples/riscv`` and ``examples/arm``. They run the same C test against the same DUT. \
Only the boot code, the linker script and the console and exit code of the machine differ.

.. code-block:: bash

    cd examples/riscv
    make sim

This compiles the bare-metal C test into ``c/kernel.elf``, builds the simulation and runs it. The simulation starts QEMU, \
which runs the C test. Its loads and stores to the hooked memory range are driven onto the bus of a memory in the DUT.

A passing run ends with:

.. code-block:: text

    [QEMU] Hello from Bare Metal!
    [QEMU] Testing 32-bit write / read of 0x41
    [QEMU] Read back success: Got 'A'
    [QEMU] Testing 32-bit write / read of 0xCAFEBABE
    [QEMU] Read back success: Got 0xCAFEBABE
    [QEMU] Testing burst of 8 reads from the speculative range
    [QEMU] Burst read back success
    [QEMU] Exiting QEMU...
    8 speculative loads checked, 8 stores posted, peak of 16 outstanding
    example.test passed

The ``examples/system`` example runs an x86, a RISC-V and an Arm CPU in one simulation, sharing the memory of the DUT. \
It needs QEMU built for all three guests.

The ``examples/amba`` example drives the loads and stores of an Arm CPU onto an AXI and an APB bus, using the \
`avl-axi <https://github.com/projectapheleia/avl-axi>`_ and `avl-apb <https://github.com/projectapheleia/avl-apb>`_ UVCs. \
Both are installed by ``avl-qemu.sh`` and by ``pip install .[dev]``. See :doc:`/integration/integration`.

The ``examples/irq_x86``, ``examples/irq_riscv`` and ``examples/irq_arm`` examples have a timer in the DUT which interrupts the CPU. \
The software sleeps, and jumps to its interrupt handler when the timer expires.

To run all examples, with a pass / fail summary and the output of each in its own ``sim.log``:

.. code-block:: bash

    cd examples
    make sim

To clean up:

.. code-block:: bash

    cd examples
    make clean

If using Verilator all examples generate `vcd <https://en.wikipedia.org/wiki/Value_change_dump>`_ files. The loads and stores of the C test, \
and the number outstanding, can be seen on the bus of the DUT in the ``dump.vcd`` of the example. See :doc:`/integration/integration` for annotated waveforms.

Troubleshooting
---------------

``ERROR: Cannot find Ninja``
    A QEMU build tool is missing. Install the tools in step 1, then run ``install-qemu-avl-device`` again with ``--clean``.

``FileNotFoundError: ... bin/qemu-system-x86_64``
    ``QEMU_HOME`` is not set, or does not point at the build from step 3.

``No module named 'avl_qemu'`` or ``cocotb-config: command not found``
    The virtual environment is not active. Source ``avl-qemu.sh`` from the top of the repository.

``clang: command not found`` or ``ld.lld: command not found``
    The compiler or linker for the C test is missing. Install the tools in step 1.

``QEMU exited with code 3``
    The C test reported a failure, on either guest. The ``[QEMU]`` lines in the log show which check failed.

Building The Docs
-----------------

.. code-block:: bash

    cd doc
    make html
    <browser> build/html/index.html
