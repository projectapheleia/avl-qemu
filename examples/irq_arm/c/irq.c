/*
 * Copyright 2025 Apheleia
 *
 * Description:
 * Interrupts of the Arm virt machine: the exception vectors of EL1 and a GICv2
 */

#include <stdint.h>

#include "irq.h"
#include "platform.h"

#define REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))
#define REG8(addr)  (*(volatile uint8_t *)(uintptr_t)(addr))

/* Line 0 of the agent is the interrupt ID 144 (ArmAgent.IRQ_ID) */
#define TIMER_IRQ       144

/* The GICv2: distributor and CPU interface */
#define GICD_CTLR           REG32(0x08000000)
#define GICD_ISENABLER(n)   REG32(0x08000100 + 4 * (n))
#define GICD_IPRIORITYR(id) REG8(0x08000400 + (id))
#define GICD_ITARGETSR(id)  REG8(0x08000800 + (id))
#define GICC_CTLR           REG32(0x08010000)
#define GICC_PMR            REG32(0x08010004)
#define GICC_IAR            REG32(0x0801000C)
#define GICC_EOIR           REG32(0x08010010)
#define GIC_SPURIOUS        1023

extern char vectors[];

/* The interrupt being handled, as the GIC gave it */
static uint32_t iar;

void irq_init(void) {
    __asm__ volatile("msr vbar_el1, %0\nisb" : : "r"(vectors));

    GICD_CTLR = 1;
    GICD_IPRIORITYR(TIMER_IRQ) = 0xA0;
    GICD_ITARGETSR(TIMER_IRQ) = 1;
    GICD_ISENABLER(TIMER_IRQ / 32) = 1u << (TIMER_IRQ % 32);
    GICC_PMR = 0xF0;
    GICC_CTLR = 1;
}

void irq_enable(void)  { __asm__ volatile("msr daifclr, #2"); }
void irq_disable(void) { __asm__ volatile("msr daifset, #2"); }

void irq_sleep(void) {
    /* wfi wakes for a masked interrupt. The handler runs once it is unmasked */
    __asm__ volatile("wfi");
    irq_enable();
}

int irq_acknowledge(void) {
    iar = GICC_IAR;
    uint32_t id = iar & 0x3FF;

    if (id == GIC_SPURIOUS) {
        return 0;
    }
    if (id != TIMER_IRQ) {
        platform_exit(0);
    }
    return 1;
}

void irq_complete(void) {
    GICC_EOIR = iar;
}
