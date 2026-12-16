/*
 * Copyright 2025 Apheleia
 *
 * Description:
 * Services the example test needs from the machine it runs on.
 * Each architecture implements them in its platform.c.
 */

#ifndef PLATFORM_H
#define PLATFORM_H

/* Write a character to the console */
void platform_putc(char c);

/* Exit QEMU, reporting whether the test passed */
void platform_exit(int pass);

#endif
