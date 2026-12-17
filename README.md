# AVL-QEMU - Apheleia Verification Library QEMU Component

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)


AVL-QEMU has been developed by experienced, industry professional verification engineers to provide a simple, \
extensible verification component integrating [QEMU](https://www.qemu.org/) emulation \
developed in [Python](https://www.python.org/) and the [AVL](https://avl-core.readthedocs.io/en/latest/index.html) library.

AVL is built on the [CocoTB](https://docs.cocotb.org/en/stable/) framework.

## CocoTB 2.0

AVL-QEMU supports CocoTB2.0 https://docs.cocotb.org/en/development/upgrade-2.0.html.

## Platform Support

- Linux (x86_64)
- macOS (Apple Silicon)

## Component Features

- x86, RISC-V and Arm guests
- Multiple CPUs, of different architectures, in one simulation
- Custom address map device integration to QEMU with dedicated, time-consuming read and write callbacks
- File system PIPE interface between QEMU and AVL / CocoTB
- Interrupts: a signal of the HDL interrupts the software, which jumps to its handler
- Speculative ranges, checked in the background, for multiple outstanding loads and stores from a single CPU

---

## 🚀 Getting Started From a Clean Machine

These four steps take a clean machine to a passing example. The [Quickstart Guide](doc/source/quickstart/quickstart.rst) has the same steps with more detail and a troubleshooting section.

### 1. Install the tools

You need Python 3.10 or later, an HDL simulator ([Verilator](https://www.veripool.org/verilator/) below), the tools to build QEMU and [clang](https://clang.llvm.org/) with [lld](https://lld.llvm.org/) for the example C test.

Linux (Debian / Ubuntu):
```sh
sudo apt install build-essential git python3 python3-venv python3-dev \
    ninja-build pkg-config libglib2.0-dev libpixman-1-dev flex bison \
    clang lld verilator graphviz
```

macOS ([Homebrew](https://brew.sh/)):
```sh
xcode-select --install
brew install python ninja pkgconf glib pixman \
    llvm lld verilator graphviz
```

### 2. Install AVL-QEMU

This creates a [virtual environment](https://docs.python.org/3/library/venv.html), installs AVL-QEMU in editable mode with all dependencies and selects Verilator as the default simulator. Source it again in every new terminal. On macOS it also puts the LLVM of Homebrew on the `PATH`, so that one compiler builds the example software for every architecture.

```sh
git clone https://github.com/projectapheleia/avl-qemu.git
cd avl-qemu
source avl-qemu.sh
```

### 3. Build QEMU with the AVL device

AVL-QEMU relies on a custom QEMU device, which can only be added when you [build QEMU from source](https://www.qemu.org/download/). The `install-qemu-avl-device` command clones QEMU, adds the device and builds it for x86, RISC-V and Arm guests. The build takes several minutes. Use `--arch` to build only the architectures you need.

```sh
install-qemu-avl-device --path ~/qemu-avl
export QEMU_HOME=~/qemu-avl/build/qemu-bundle/usr/local
```

Set `QEMU_HOME` in every terminal that runs a simulation. To rebuild into an existing path add `--clean`, which deletes that directory first.

### 4. Run an example

The same test runs on each architecture, from `examples/x86`, `examples/riscv` and `examples/arm`. `examples/system` runs all three CPUs in one simulation, sharing the memory of the DUT. `examples/amba` drives the loads and stores of an Arm CPU onto an AXI and an APB bus with the [avl-axi](https://github.com/projectapheleia/avl-axi) and [avl-apb](https://github.com/projectapheleia/avl-apb) UVCs. `examples/irq_x86`, `examples/irq_riscv` and `examples/irq_arm` have a timer in the DUT which interrupts the CPU.

```sh
cd examples/riscv
make sim
```

A passing run prints the `[QEMU]` output of the C test, ending in `Exiting QEMU...`, followed by `example.test passed`.

## 📦 Installing Only the Library

```sh
# From PyPI
pip install avl-qemu

# From source
pip install .

# From source, with the development tools
pip install .[dev]
```

## 📖 Documentation

In order to build the documentation you must have installed the development build.

### Build from Source
```sh
cd doc
make html
<browser> build/html/index.html
```
## 🏃 Examples

In order to run all the examples you must have installed the development build.

To run all examples:

```sh
cd examples

# To run
make -j 8 sim

# To clean
make -j 8 clean
```

To run an individual example:

```sh
cd examples/THE EXAMPLE YOU WANT

# To run
make sim

# To clean
make clean
```

The examples use the [CocoTB Makefile](https://docs.cocotb.org/en/stable/building.html) and default to [Verilator](https://www.veripool.org/verilator/) with all waveforms generated. This can be modified using the standard CocoTB build system.

---


## 🧹 Code Style & Linting

This project uses [**Ruff**](https://docs.astral.sh/ruff/) for linting and formatting.

Check code for issues:

```sh
ruff check .
```

Automatically fix common issues:

```sh
ruff check . --fix
```



## 📧 Contact

- Email: avl@projectapheleia.net
- GitHub: [projectapheleia](https://github.com/projectapheleia)
