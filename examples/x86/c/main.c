#include <stdint.h>

#define PORT 0x3f8
#define DEBUG_EXIT_PORT 0x501
#define STATUS_PASS 0x10
#define STATUS_FAIL 0x01

/* Special section to avoid BSS zeroing spam */
__attribute__((section(".avl_mem")))
volatile uint32_t avl_buffer[1024];

/* Low-level hardware output */
static inline void outb(uint16_t port, uint8_t val) {
    asm volatile ( "outb %b0, %w1" : : "a"(val), "Nd"(port) : "memory");
}

/* Simple Print Function */
void kprint(const char* str) {
    while (*str) {
        outb(PORT, *str++);
    }
}

/* Entry point called by boot.s */
void main() {
    kprint("Hello from Bare Metal!\n");

    kprint("Testing 32-bit write / read of 0x41\n");
    avl_buffer[0] = 0x41; // Write 'A' to the buffer
    if (avl_buffer[0] == 0x41) {
        kprint("Read back success: Got 'A'\n");
    } else {
        kprint("Read back failed! Check AVL map.\n");
        outb(DEBUG_EXIT_PORT, STATUS_FAIL);
    }

    kprint("Testing 32-bit write / read of 0xCAFEBABE\n");
    avl_buffer[1] = 0xCAFEBABE; // Write a known pattern
    if (avl_buffer[1] == 0xCAFEBABE) {
        kprint("Read back success: Got 0xCAFEBABE\n");
    } else {
        kprint("Read back failed! Check AVL map.\n");
        outb(DEBUG_EXIT_PORT, STATUS_FAIL);
    }

    /* Shutdown QEMU via the debug-exit device we added in the Makefile */
    kprint("Exiting QEMU...\n");
    outb(DEBUG_EXIT_PORT, STATUS_PASS);

    while(1);
}
