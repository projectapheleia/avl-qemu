# Multiboot macros
.set MAGIC,    0x1BADB002
.set FLAGS,    0x00000003 # ALIGN + MEMINFO
.set CHECKSUM, -(MAGIC + FLAGS)

.section .multiboot
.align 4
.long MAGIC
.long FLAGS
.long CHECKSUM

.section .text
.global _start
_start:
    mov $stack_top, %esp # Set up 32-bit stack
    call main
    hlt

.section .bss
.align 16
stack_bottom:
    .skip 16384
stack_top:

.section .note.GNU-stack,"",@progbits
