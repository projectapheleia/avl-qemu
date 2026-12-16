#include <stdint.h>

#define PORT 0x3f8
#define DEBUG_EXIT_PORT 0x501
#define STATUS_PASS 0x10
#define STATUS_FAIL 0x01

/* Index of the first word of the speculative range, and the length of the burst test */
#define SPECULATIVE 512
#define BURST 8

/* The memory hooked by AVL - placed by the linker script */
extern volatile uint32_t avl_buffer[1024];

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

    /* Reads of the speculative range (second half of the buffer) do not wait for each other */
    kprint("Testing burst of 8 reads from the speculative range\n");
    for (int i = 0; i < BURST; i++) {
        avl_buffer[SPECULATIVE + i] = 0x1000 + i;
    }
    uint32_t sum = 0;
    for (int i = 0; i < BURST; i++) {
        sum += avl_buffer[SPECULATIVE + i];
    }
    if (sum == BURST * 0x1000 + (BURST * (BURST - 1)) / 2) {
        kprint("Burst read back success\n");
    } else {
        kprint("Burst read back failed!\n");
        outb(DEBUG_EXIT_PORT, STATUS_FAIL);
    }

    /* Shutdown QEMU via the debug-exit device we added in the Makefile */
    kprint("Exiting QEMU...\n");
    outb(DEBUG_EXIT_PORT, STATUS_PASS);

    while(1);
}
