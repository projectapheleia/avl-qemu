// Exception vectors of EL1. Only an interrupt is expected: anything else fails the test.

.macro vector target
    .balign 128
    b \target
.endm

.section .text
.balign 2048
.global vectors
vectors:
    // From EL1 using SP_EL0 - not used
    vector bad_exception
    vector bad_exception
    vector bad_exception
    vector bad_exception

    // From EL1 using SP_EL1 - synchronous, IRQ, FIQ, SError
    vector bad_exception
    vector irq_entry
    vector bad_exception
    vector bad_exception

    // From a lower exception level - not used
    .rept 8
    vector bad_exception
    .endr

// Call the C handler, keeping the registers a C function may change
irq_entry:
    sub  sp, sp, #176
    stp  x0, x1, [sp, #0]
    stp  x2, x3, [sp, #16]
    stp  x4, x5, [sp, #32]
    stp  x6, x7, [sp, #48]
    stp  x8, x9, [sp, #64]
    stp  x10, x11, [sp, #80]
    stp  x12, x13, [sp, #96]
    stp  x14, x15, [sp, #112]
    stp  x16, x17, [sp, #128]
    stp  x18, x29, [sp, #144]
    str  x30, [sp, #160]
    bl   irq_handler
    ldp  x0, x1, [sp, #0]
    ldp  x2, x3, [sp, #16]
    ldp  x4, x5, [sp, #32]
    ldp  x6, x7, [sp, #48]
    ldp  x8, x9, [sp, #64]
    ldp  x10, x11, [sp, #80]
    ldp  x12, x13, [sp, #96]
    ldp  x14, x15, [sp, #112]
    ldp  x16, x17, [sp, #128]
    ldp  x18, x29, [sp, #144]
    ldr  x30, [sp, #160]
    add  sp, sp, #176
    eret

bad_exception:
    mov  x0, #0
    bl   platform_exit
1:  b    1b
