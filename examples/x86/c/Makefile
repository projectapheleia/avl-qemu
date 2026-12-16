# --- Configuration ---
# clang and lld build the 32-bit x86 ELF on any host, so the flow is the same on Linux and macOS
CC      = clang
LD      = ld.lld
QEMU    = $(QEMU_HOME)/bin/qemu-system-x86_64
KERNEL  = kernel.elf

# Target: bare-metal 32-bit x86 ELF
TARGET  = --target=i686-unknown-none-elf
# C Flags: freestanding, no standard libs
CFLAGS  = $(TARGET) -ffreestanding -O2 -Wall -fno-stack-protector
# Assembler Flags
ASFLAGS = $(TARGET)
# Linker Flags: 32-bit ELF, use custom script
LDFLAGS = -m elf_i386 -T linker.ld

# --- Files ---
OBJS    = boot.o main.o

# --- Targets ---

all: $(KERNEL)

$(KERNEL): $(OBJS)
	$(LD) $(LDFLAGS) -o $(KERNEL) $(OBJS)

%.o: %.c
	$(CC) $(CFLAGS) -c $< -o $@

%.o: %.s
	$(CC) $(ASFLAGS) -c $< -o $@

# Run Target
# 1. The '|| true' ignores the exit code from the shutdown device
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
