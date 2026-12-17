/*
 * Copyright 2025 Apheleia
 *
 * Description:
 * Apheleia Verification Library QEMU interrupt example test, common to every architecture
 *
 * The timer of the testbench interrupts the software, which jumps to its handler
 */

#include <stdint.h>

#include "irq.h"
#include "platform.h"

/* The registers of the timer: the memory hooked by AVL - placed by the linker script */
extern volatile uint32_t avl_buffer[];

#define TIMER_COUNT  avl_buffer[0]
#define TIMER_STATUS avl_buffer[1]

#define ROUNDS 3

/* Interrupts taken */
static volatile int taken;

/* Simple Print Function */
static void kprint(const char* str) {
    while (*str) {
        platform_putc(*str++);
    }
}

static void fail(const char* why) {
    kprint(why);
    platform_exit(0);
}

/* Called by vectors.s when the CPU takes an interrupt */
void irq_handler(void) {
    if (!irq_acknowledge()) {
        return;
    }

    /* The handler must only run when the timer has expired */
    if (!(TIMER_STATUS & 1)) {
        fail("Interrupt without the timer expired!\n");
    }

    /*
     * Clear the timer, which lowers the interrupt. QEMU does not wait for a store, so read the status back:
     * the load waits for the store, and the software sees the interrupt low before the next instruction.
     * Without it the handler could return while QEMU still has the interrupt high, and be entered again.
     */
    TIMER_STATUS = 1;
    if (TIMER_STATUS & 1) {
        fail("Timer did not clear!\n");
    }

    taken++;
    irq_complete();
}

/* Sleep until n interrupts have been taken */
static void sleep_until(int n) {
    for (;;) {
        /* With interrupts masked the handler cannot run between the check and the sleep */
        irq_disable();
        if (taken >= n) {
            irq_enable();
            return;
        }
        irq_sleep();
    }
}

/* Entry point called by boot.s */
void main(void) {
    kprint("Hello from Bare Metal!\n");

    irq_init();
    irq_enable();

    /* The CPU sleeps, and the interrupt wakes it */
    for (int i = 1; i <= ROUNDS; i++) {
        TIMER_COUNT = 10 * i;
        sleep_until(i);
        kprint("Woken by the timer interrupt\n");
    }

    /* The CPU is busy, and the interrupt takes it from whatever it is doing */
    TIMER_COUNT = 20;
    while (taken < ROUNDS + 1);
    kprint("Interrupted by the timer while busy\n");

    if (taken != ROUNDS + 1) {
        fail("Wrong number of interrupts!\n");
    }

    kprint("Exiting QEMU...\n");
    platform_exit(1);

    while(1);
}
