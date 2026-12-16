/*
 * Copyright 2025 Apheleia
 *
 * Description:
 * The x86 PC machine: a 16550 UART and the isa-debug-exit device, both on I/O ports
 */

#include <stdint.h>

#include "platform.h"

#define UART_PORT       0x3f8
#define DEBUG_EXIT_PORT 0x501
#define STATUS_PASS     0x10
#define STATUS_FAIL     0x01

static inline void outb(uint16_t port, uint8_t val) {
    asm volatile ( "outb %b0, %w1" : : "a"(val), "Nd"(port) : "memory");
}

void platform_putc(char c) {
    outb(UART_PORT, c);
}

/* QEMU exits with the code (status << 1) | 1 */
void platform_exit(int pass) {
    outb(DEBUG_EXIT_PORT, pass ? STATUS_PASS : STATUS_FAIL);
}
