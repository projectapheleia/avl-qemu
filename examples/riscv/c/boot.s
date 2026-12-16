# Entry point - QEMU jumps to the start of RAM
.section .text.init
.global _start
_start:
    la sp, stack_top     # Set up the stack
    call main
1:  wfi
    j 1b

.section .bss
.align 4
stack_bottom:
    .skip 16384
stack_top:
