/*
 * Copyright 2025 Apheleia
 *
 * Description:
 * The Arm virt machine: a PL011 UART, memory mapped, and exit by semihosting
 */

#include <stdint.h>

#include "platform.h"

#define UART_DR     (*(volatile uint32_t *)0x09000000)

/* Semihosting: the SYS_EXIT call and the reason for a normal exit */
#define SYS_EXIT                    0x18
#define ADP_STOPPED_APPLICATIONEXIT 0x20026
#define FAIL_CODE                   3

void platform_putc(char c) {
    UART_DR = c;
}

/* QEMU exits with the code 0 on a pass, and FAIL_CODE on a failure */
void platform_exit(int pass) {
    volatile uint64_t block[2] = { ADP_STOPPED_APPLICATIONEXIT, pass ? 0 : FAIL_CODE };
    register uint64_t x0 asm("x0") = SYS_EXIT;
    register uint64_t x1 asm("x1") = (uint64_t)block;

    asm volatile ("hlt #0xf000" : "+r"(x0) : "r"(x1) : "memory");
}
