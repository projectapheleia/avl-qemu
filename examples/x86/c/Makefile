# --- Configuration ---
CC      = gcc
LD      = ld
QEMU    = /home/abond/projects/qemu/build/qemu-system-x86_64
KERNEL  = kernel.elf

# C Flags: 32-bit, freestanding, no standard libs
CFLAGS  = -m32 -ffreestanding -O2 -Wall -fno-stack-protector -nostdlib
# Linker Flags: 32-bit ELF, use custom script, suppress RWX warnings
LDFLAGS = -m elf_i386 -T linker.ld --no-warn-rwx-segments

# --- Files ---
OBJS    = boot.o main.o

# --- Targets ---

all: $(KERNEL)

$(KERNEL): $(OBJS)
	$(LD) $(LDFLAGS) -o $(KERNEL) $(OBJS)

%.o: %.c
	$(CC) $(CFLAGS) -c $< -o $@

%.o: %.s
	$(CC) $(CFLAGS) -c $< -o $@

# Run Target
# 1. The '-' ignores the exit code from the shutdown device
# 2. -display none + -serial stdio keeps it strictly in your current shell
run: $(KERNEL)
	$(QEMU) -kernel $(KERNEL) \
	  -m 128M \
	  -display none \
	  -serial mon:stdio \
	  -device avl-hook,file=avl_map.txt \
	  -device isa-debug-exit,iobase=0x501,iosize=0x04 || true

clean:
	rm -f *.o $(KERNEL)

.PHONY: all run clean
