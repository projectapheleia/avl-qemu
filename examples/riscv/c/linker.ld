/* Tell the linker that the entry point is the _start label in boot.s */
ENTRY(_start)

SECTIONS
{
    /* Start of RAM of the virt machine - QEMU jumps here when there is no firmware */
    . = 0x80000000;

    .text : {
        *(.text.init)
        *(.text*)
    }

    .rodata : { *(.rodata*) }

    .data : { *(.data*) *(.sdata*) }

    .bss : {
        _bss_start = .;
        *(.bss*)
        *(.sbss*)
        *(COMMON)
        _bss_end = .;
    }

    /*
     * The memory hooked by AVL is at 64MB - unused by the virt machine.
     * It is only a symbol, not part of the image, so nothing is loaded there at boot.
     */
    avl_buffer = 0x4000000;
}
