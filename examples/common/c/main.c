/*
 * Copyright 2025 Apheleia
 *
 * Description:
 * Apheleia Verification Library QEMU example test, common to every architecture
 */

#include <stdint.h>

#include "platform.h"

/* Index of the first word of the speculative range, and the length of the burst test */
#define SPECULATIVE 512
#define BURST 8

/* The memory hooked by AVL - placed by the linker script */
extern volatile uint32_t avl_buffer[1024];

/* Simple Print Function */
void kprint(const char* str) {
    while (*str) {
        platform_putc(*str++);
    }
}

/* Entry point called by boot.s */
void main(void) {
    kprint("Hello from Bare Metal!\n");

    kprint("Testing 32-bit write / read of 0x41\n");
    avl_buffer[0] = 0x41; // Write 'A' to the buffer
    if (avl_buffer[0] == 0x41) {
        kprint("Read back success: Got 'A'\n");
    } else {
        kprint("Read back failed! Check AVL map.\n");
        platform_exit(0);
    }

    kprint("Testing 32-bit write / read of 0xCAFEBABE\n");
    avl_buffer[1] = 0xCAFEBABE; // Write a known pattern
    if (avl_buffer[1] == 0xCAFEBABE) {
        kprint("Read back success: Got 0xCAFEBABE\n");
    } else {
        kprint("Read back failed! Check AVL map.\n");
        platform_exit(0);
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
        platform_exit(0);
    }

    kprint("Exiting QEMU...\n");
    platform_exit(1);

    while(1);
}
