#!/usr/bin/env python3
# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU installer

"""
Clone QEMU, add the custom AVL device (avl-hook) and build it from source.

Installed as the ``install-qemu-avl-device`` command.
"""

import argparse
import os
import shutil
import subprocess
import sys


def run_command(command: list[str], cwd: str | None = None) -> int:
    """
    Run a command, streaming its output to the console.

    :param command: The command and its arguments.
    :type command: list[str]
    :param cwd: Directory to run the command in.
    :type cwd: str | None
    :return: The exit code of the command.
    :rtype: int
    """
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1, # Line buffered
        cwd=cwd
    )

    # Read output line by line as it arrives
    for line in process.stdout:
        print(line.strip())
        sys.stdout.flush()

    process.wait() # Wait for the process to actually close

    if process.returncode != 0:
        print(f"--- Command Failed (Exit Code: {process.returncode}) ---")
    return process.returncode

# QEMU system emulators which can be built, by the architecture of the guest
TARGETS = {"arm": "aarch64", "riscv": "riscv64", "x86": "x86_64"}


def main() -> int:
    """
    Clone QEMU into ``--path``, add the AVL device and build it.

    :return: 0 on success, 1 on failure.
    :rtype: int
    """
    nproc = os.cpu_count()
    parser = argparse.ArgumentParser(description="Git Clone and configure qemu with the custom avl device")
    parser.add_argument("--path", type=str, required=True, help="Install Path")
    parser.add_argument("--clean", action="store_true", help="Clean existing installation")
    parser.add_argument("--nproc", type=int, default=nproc, help="Number of processors to use when building QEMU (default: all)")

    parser.add_argument("--arch", nargs="+", choices=sorted(TARGETS), default=sorted(TARGETS),
                        help="Guest architectures to build QEMU for (default: all)")

    args = parser.parse_args()
    targets = [TARGETS[a] for a in args.arch]

    # Check if the path already exists and clean it if --clean is specified
    if os.path.exists(args.path):
        if args.clean:
            print(f"Cleaning existing directory {args.path}...")
            if os.path.isdir(args.path) and not os.path.islink(args.path):
                shutil.rmtree(args.path)
            else:
                os.remove(args.path)
        else:
            print(f"Directory {args.path} already exists. Please choose a different path.")
            return 1

    # Create the directory if it doesn't exist
    print(f"Creating directory {args.path}...")
    os.makedirs(args.path, exist_ok=True)

    # Clone the qemu repository - stream the output to the console in real-time
    print("Cloning qemu repository...")
    repo_url = "https://github.com/qemu/qemu.git"
    version = "v9.2.2"

    command = ["git", "clone", "--depth", "1", "-b", version, "--progress", repo_url, args.path]
    if run_command(command) != 0:
        return 1

    # Copy the custom device files to the qemu source directory
    print("Copying custom device files...")
    custom_device_file = os.path.join(os.path.dirname(__file__), "../device/avl.c")
    qemu_source_dir = os.path.join(args.path, "hw", "misc")
    try:
        shutil.copy(custom_device_file, qemu_source_dir)
    except OSError as e:
        print(f"Error copying file {custom_device_file} to {qemu_source_dir}: {e}")
        return 1

    print("Registering the custom device in qemu...")
    meson_build_file = os.path.join(args.path, "hw", "misc", "meson.build")
    try:
        with open(meson_build_file, "a") as f:
            f.write("\n# AVL device\n")
            f.write("system_ss.add(files('avl.c'))\n")
    except Exception as e:
        print(f"Error writing to meson.build file: {e}")
        return 1

    print("Configuring and building qemu with the custom device...")
    cmd = ["../configure", "--enable-plugins", "--target-list=" + ",".join(f"{t}-softmmu" for t in targets), "--disable-werror", "--disable-docs"]
    cwd = os.path.join(args.path, "build")
    os.makedirs(cwd, exist_ok=True)
    if run_command(cmd, cwd=cwd) != 0:
        return 1

    cmd = ["make", f"-j{args.nproc}"]
    if run_command(cmd, cwd=cwd) != 0:
        return 1

    install_dir = os.path.join(args.path, "build/qemu-bundle/usr/local")
    if not os.path.exists(install_dir):
        print(f"Error creating install directory: {install_dir}")
        return 1

    # On macOS the bundle only holds the unsigned binaries - link the signed ones so QEMU_HOME/bin is the same on every host
    for target in targets:
        qemu_bin = os.path.join(install_dir, "bin", f"qemu-system-{target}")
        built_bin = os.path.join(cwd, f"qemu-system-{target}")
        if not os.path.exists(qemu_bin):
            if not os.path.exists(built_bin):
                print(f"Error: QEMU binary not found: {built_bin}")
                return 1
            os.symlink(os.path.abspath(built_bin), qemu_bin)

    print(f"Install successful. To use: export QEMU_HOME={os.path.abspath(install_dir)}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
