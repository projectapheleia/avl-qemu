/*
 * Copyright 2025 Apheleia
 *
 * Description:
 * Interrupts of the RISC-V virt machine: the trap vector of machine mode and the PLIC
 */

#include <stdint.h>

#include "irq.h"
#include "platform.h"

#define REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

/* Line 0 of the agent is the source 64 of the PLIC (RiscvAgent.IRQ_ID) */
#define TIMER_IRQ       64

/* The PLIC. Context 0 is machine mode of hart 0 */
#define PLIC                0x0C000000
#define PLIC_PRIORITY(src)  REG32(PLIC + 4 * (src))
#define PLIC_ENABLE(n)      REG32(PLIC + 0x2000 + 4 * (n))
#define PLIC_THRESHOLD      REG32(PLIC + 0x200000)
#define PLIC_CLAIM          REG32(PLIC + 0x200004)

/* mstatus.MIE and mie.MEIE */
#define MSTATUS_MIE     (1 << 3)
#define MIE_MEIE        (1 << 11)

extern char trap_entry[];

/* The interrupt being handled, as the PLIC gave it */
static uint32_t claimed;

void irq_init(void) {
    __asm__ volatile("csrw mtvec, %0" : : "r"(trap_entry));

    PLIC_PRIORITY(TIMER_IRQ) = 1;
    PLIC_ENABLE(TIMER_IRQ / 32) = 1u << (TIMER_IRQ % 32);
    PLIC_THRESHOLD = 0;

    __asm__ volatile("csrs mie, %0" : : "r"((uint64_t)MIE_MEIE));
}

void irq_enable(void)  { __asm__ volatile("csrsi mstatus, 8"); }
void irq_disable(void) { __asm__ volatile("csrci mstatus, 8"); }

void irq_sleep(void) {
    /* wfi wakes for a masked interrupt. The handler runs once it is unmasked */
    __asm__ volatile("wfi");
    irq_enable();
}

int irq_acknowledge(void) {
    claimed = PLIC_CLAIM;

    if (claimed == 0) {
        return 0;
    }
    if (claimed != TIMER_IRQ) {
        platform_exit(0);
    }
    return 1;
}

void irq_complete(void) {
    PLIC_CLAIM = claimed;
}
