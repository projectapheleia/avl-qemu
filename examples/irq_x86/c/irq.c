/*
 * Copyright 2025 Apheleia
 *
 * Description:
 * Interrupts of the x86 PC machine: the interrupt descriptor table and the two 8259 PICs
 */

#include <stdint.h>

#include "irq.h"
#include "platform.h"

/* The line of the agent is the IRQ number */
#define TIMER_IRQ       5

/* The PICs: command and data ports of the master and the slave */
#define PIC1_CMD        0x20
#define PIC1_DATA       0x21
#define PIC2_CMD        0xA0
#define PIC2_DATA       0xA1
#define PIC_EOI         0x20

/* The vectors given to IRQ 0 to 7 and IRQ 8 to 15: those below 32 are the exceptions of the CPU */
#define PIC1_VECTOR     0x20
#define PIC2_VECTOR     0x28

#define NUM_VECTORS     48
#define CODE_SEGMENT    0x08
#define INTERRUPT_GATE  0x8E

struct idt_entry {
    uint16_t offset_low;
    uint16_t selector;
    uint8_t  zero;
    uint8_t  type;
    uint16_t offset_high;
} __attribute__((packed));

struct idt_desc {
    uint16_t limit;
    uint32_t base;
} __attribute__((packed));

static struct idt_entry idt[NUM_VECTORS];

void gdt_load(void);
void irq_entry(void);
void bad_entry(void);

static inline void outb(uint16_t port, uint8_t val) {
    __asm__ volatile("outb %b0, %w1" : : "a"(val), "Nd"(port) : "memory");
}

static void idt_set(int vector, void (*entry)(void)) {
    uint32_t offset = (uint32_t)entry;

    idt[vector].offset_low = offset & 0xFFFF;
    idt[vector].selector = CODE_SEGMENT;
    idt[vector].zero = 0;
    idt[vector].type = INTERRUPT_GATE;
    idt[vector].offset_high = offset >> 16;
}

void irq_init(void) {
    struct idt_desc desc = { sizeof(idt) - 1, (uint32_t)idt };

    gdt_load();

    for (int i = 0; i < NUM_VECTORS; i++) {
        idt_set(i, bad_entry);
    }
    idt_set(PIC1_VECTOR + TIMER_IRQ, irq_entry);
    __asm__ volatile("lidt %0" : : "m"(desc));

    /* Initialise the PICs: cascaded on IRQ 2, 8086 mode, and the vectors of their interrupts */
    outb(PIC1_CMD, 0x11);
    outb(PIC2_CMD, 0x11);
    outb(PIC1_DATA, PIC1_VECTOR);
    outb(PIC2_DATA, PIC2_VECTOR);
    outb(PIC1_DATA, 0x04);
    outb(PIC2_DATA, 0x02);
    outb(PIC1_DATA, 0x01);
    outb(PIC2_DATA, 0x01);

    /* Mask every interrupt but that of the timer */
    outb(PIC1_DATA, (uint8_t)~(1u << TIMER_IRQ));
    outb(PIC2_DATA, 0xFF);
}

void irq_enable(void)  { __asm__ volatile("sti"); }
void irq_disable(void) { __asm__ volatile("cli"); }

void irq_sleep(void) {
    /* sti takes effect after the next instruction, so the handler cannot run before hlt */
    __asm__ volatile("sti\nhlt");
}

int irq_acknowledge(void) {
    /* The CPU took the interrupt from the PIC, and the vector is only that of the timer */
    return 1;
}

void irq_complete(void) {
    outb(PIC1_CMD, PIC_EOI);
}
