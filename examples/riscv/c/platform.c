/*
 * Copyright 2025 Apheleia
 *
 * Description:
 * The RISC-V virt machine: a 16550 UART and the test device, both memory mapped
 */

#include <stdint.h>

#include "platform.h"

#define UART_THR    (*(volatile uint8_t *)0x10000000)
#define TEST_DEVICE (*(volatile uint32_t *)0x100000)
#define TEST_PASS   0x5555
#define TEST_FAIL   0x3333
#define FAIL_CODE   3

void platform_putc(char c) {
    UART_THR = c;
}

/* QEMU exits with the code 0 on a pass, and FAIL_CODE on a failure */
void platform_exit(int pass) {
    TEST_DEVICE = pass ? TEST_PASS : (TEST_FAIL | (FAIL_CODE << 16));
}
