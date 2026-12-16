// Entry point - QEMU jumps to the entry point of the ELF
.section .text.init
.global _start
_start:
    adrp x0, stack_top   // Set up the stack
    add  x0, x0, :lo12:stack_top
    mov  sp, x0
    bl   main
1:  wfi
    b    1b

.section .bss
.align 4
stack_bottom:
    .skip 16384
stack_top:
