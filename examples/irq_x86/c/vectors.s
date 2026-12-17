# Segments and interrupt entry of 32-bit protected mode

.section .data
.align 8
# Flat 4GB segments: null, code (selector 0x08) and data (selector 0x10)
gdt:
    .quad 0x0000000000000000
    .quad 0x00CF9A000000FFFF
    .quad 0x00CF92000000FFFF
gdt_desc:
    .word gdt_desc - gdt - 1
    .long gdt

.section .text

# The boot loader does not leave a table of segments which can be relied on, and an interrupt reloads the code segment
.global gdt_load
gdt_load:
    lgdt gdt_desc
    ljmp $0x08, $1f
1:  mov  $0x10, %ax
    mov  %ax, %ds
    mov  %ax, %es
    mov  %ax, %fs
    mov  %ax, %gs
    mov  %ax, %ss
    ret

# Call the C handler, keeping the registers
.global irq_entry
irq_entry:
    pushal
    cld
    call irq_handler
    popal
    iret

# Any other interrupt or exception fails the test
.global bad_entry
bad_entry:
    push $0
    call platform_exit
1:  hlt
    jmp  1b

.section .note.GNU-stack,"",@progbits
