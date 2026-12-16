#!/bin/bash

# Environment setup
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
export AVL_QEMU_ROOT="$SCRIPT_DIR"

# Graphviz setup
if ! command -v dot &> /dev/null
then
    echo "WARNING : Graphviz could not be found. Please install Graphviz and ensure it is in your PATH (see https://graphviz.org/download/) if you want to generate docs and run all examples."
fi

# Python setup

pushd $AVL_QEMU_ROOT 1>/dev/null

python_packages=(\
".[dev]"
)

python3 -m venv venv
source ./venv/bin/activate
for p in ${python_packages[@]}; do
    python3 -m pip install --editable $p
done

popd 1>/dev/null

# Example software setup
# clang and lld build the example software for every architecture. On macOS the clang of Xcode
# only targets x86 and Arm, so use the LLVM of Homebrew when it is installed.
if command -v brew &> /dev/null; then
    LLVM_BIN="$(brew --prefix llvm 2>/dev/null)/bin"
    if [ -x "$LLVM_BIN/clang" ]; then
        export PATH="$LLVM_BIN:$PATH"
    fi
fi

# Default Simulation setup
export CXXFLAGS=${CXXFLAGS:--std=c++17}
export PYTHONPATH=${PYTHONPATH}
export SIM=${SIM:-verilator}
export TOPLEVEL_LANG=${TOPLEVEL_LANG:-verilog}
