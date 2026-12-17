/*
 * Copyright 2025 Apheleia
 *
 * Description:
 * Interrupt services the interrupt example test needs from the machine it runs on.
 * Each architecture implements them in the irq.c and vectors.s of its interrupt example.
 */

#ifndef IRQ_H
#define IRQ_H

/* Install the exception vectors and enable the interrupt of the timer in the interrupt controller */
void irq_init(void);

/* Unmask and mask interrupts at the CPU */
void irq_enable(void);
void irq_disable(void);

/*
 * Sleep until an interrupt is pending. Called with interrupts masked, so that the handler cannot run
 * between the test deciding to sleep and sleeping. Returns with interrupts unmasked and the handler run.
 */
void irq_sleep(void);

/* In the handler: take the interrupt from the interrupt controller. Returns 0 if there is none to handle */
int irq_acknowledge(void);

/* In the handler: tell the interrupt controller the interrupt has been handled */
void irq_complete(void);

/* The handler, implemented by the test. Called by vectors.s when the CPU takes an interrupt */
void irq_handler(void);

#endif
