# Changelog

## [Unreleased]

### Added
- Speculative ranges: loads answered from a prediction and checked in the background, and stores posted, giving multiple outstanding accesses
- QEMU flushes the agent at exit, so it cannot exit until every access has completed
- macOS (Apple Silicon) support
- Example DUT with a store / load bus, so the accesses of the C test are visible in the waveforms
- WaveDrom waveforms in the integration documentation

### Changed
- A failure of the link between QEMU and AVL stops the test with the cause, instead of hanging
- Example C test builds with clang and lld on Linux and macOS

## [v0.1.0] - 2026-02-25

### Added
- First version
