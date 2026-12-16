/*
 * Copyright 2025 Apheleia
 *
 * Description:
 * Apheleia Verification Library QEMU AMBA example test
 *
 * The memory is on the AXI bus of the testbench and the registers are on its APB bus
 */

#include <stdint.h>

#include "platform.h"

/* Both are in memory unused by the virt machine, and match the ranges of the testbench */
#define AXI_BASE 0x0F000000
#define APB_BASE 0x0F100000

#define BURST 8

static volatile uint64_t* const mem64 = (volatile uint64_t*)AXI_BASE;
static volatile uint8_t*  const mem8  = (volatile uint8_t*)AXI_BASE;
static volatile uint32_t* const reg32 = (volatile uint32_t*)APB_BASE;
static volatile uint16_t* const reg16 = (volatile uint16_t*)APB_BASE;

/* Simple Print Function */
static void kprint(const char* str) {
    while (*str) {
        platform_putc(*str++);
    }
}

static void check(int pass, const char* test) {
    kprint(test);
    kprint(pass ? ": success\n" : ": failed!\n");
    if (!pass) {
        platform_exit(0);
    }
}

/* Entry point called by boot.s */
void main(void) {
    kprint("Hello from Bare Metal!\n");

    /* APB: 32-bit registers, and a 16-bit store to the upper half of one */
    reg32[0] = 0xDEADBEEF;
    reg32[1] = 0x12345678;
    check(reg32[0] == 0xDEADBEEF && reg32[1] == 0x12345678, "APB 32-bit write / read");

    reg16[1] = 0xCAFE;
    check(reg32[0] == 0xCAFEBEEF && reg16[0] == 0xBEEF, "APB 16-bit write / read");

    /* AXI: a burst of 64-bit stores then loads, which do not wait for each other */
    for (int i = 0; i < BURST; i++) {
        mem64[i] = 0x0123456789ABCDEFull + i;
    }
    uint64_t sum = 0;
    for (int i = 0; i < BURST; i++) {
        sum += mem64[i];
    }
    check(sum == BURST * 0x0123456789ABCDEFull + (BURST * (BURST - 1)) / 2, "AXI 64-bit burst write / read");

    /* AXI: a store narrower than the bus, to byte 5 of the first word */
    mem8[5] = 0x5A;
    check(mem64[0] == 0x01235A6789ABCDEFull && mem8[5] == 0x5A, "AXI 8-bit write / read");

    kprint("Exiting QEMU...\n");
    platform_exit(1);

    while(1);
}
