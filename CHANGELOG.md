# Changelog

## [v1.0.0] - 2026-12-16

### Added
- RISC-V support: `RiscvAgent`, for the 64-bit virt machine, and a RISC-V example
- Arm support: `ArmAgent`, for the 64-bit (AArch64) virt machine, and an Arm example
- Multiple agents in one simulation: the pipes and ranges file are named after the agent. `examples/system` runs an x86, a RISC-V and an Arm CPU sharing one DUT
- `examples/amba`: an Arm CPU whose loads and stores are driven onto an AXI and an APB bus by the avl-axi and avl-apb UVCs
- Interrupts: `add_irq()` and `set_irq()` of the agent make a signal of the HDL interrupt the software. `examples/irq_x86`, `examples/irq_riscv` and `examples/irq_arm` have a timer which interrupts the CPU
- `event_pipe` factory variable of the agent
- `ranges_file` factory variable of the agent
- `QemuAgent`, the base class common to every architecture
- `install-qemu-avl-device --arch` selects the guest architectures QEMU is built for
- Speculative ranges: loads answered from a prediction and checked in the background, and stores posted, giving multiple outstanding accesses
- QEMU flushes the agent at exit, so it cannot exit until every access has completed
- macOS (Apple Silicon) support
- Example DUT with a store / load bus, so the accesses of the C test are visible in the waveforms
- WaveDrom waveforms in the integration documentation

### Changed
- The QEMU device is no longer a PCI device, so it can be added to any machine. Existing QEMU builds must be rebuilt
- The Arm machine is given a GICv2 (`gic-version=2`)
- The x86 machine no longer restarts after a fault the software cannot handle (`-no-reboot`), so the test fails instead of running forever
- Every agent needs a QEMU built with this version of the device
- A 64-bit access of the software is one access of a range. QEMU split it into two 32-bit accesses before. Existing QEMU builds must be rebuilt
- The example DUT, testbench and C test are shared by the examples of every architecture
- A failure of the link between QEMU and AVL stops the test with the cause, instead of hanging
- Example C test builds with clang and lld on Linux and macOS

## [v0.1.0] - 2026-02-25

### Added
- First version
