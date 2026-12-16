/* Tell the linker that the entry point is the _start label in boot.s */
ENTRY(_start)

SECTIONS
{
    /* RAM of the virt machine starts at 1GB. QEMU puts the device tree there, so start 1MB above it. */
    . = 0x40100000;

    .text : {
        *(.text.init)
        *(.text*)
    }

    .rodata : { *(.rodata*) }

    .data : { *(.data*) }

    .bss : {
        _bss_start = .;
        *(.bss*)
        *(COMMON)
        _bss_end = .;
    }

    /*
     * The memory hooked by AVL is at 240MB - unused by the virt machine, which has flash at 64MB.
     * It is only a symbol, not part of the image, so nothing is loaded there at boot.
     */
    avl_buffer = 0x0F000000;
}
