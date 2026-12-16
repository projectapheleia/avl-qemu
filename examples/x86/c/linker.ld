/* Tell the linker that the entry point is the _start label in boot.s */
ENTRY(_start)

SECTIONS
{
    . = 1M;

    .text : {
        *(.multiboot)
        *(.text)
    }

    .data : { *(.data) }

    .bss : {
        _bss_start = .;
        *(.bss)
        *(COMMON)
        _bss_end = .;
    }

    /*
     * The memory hooked by AVL is at 64MB - far away from the kernel binary.
     * It is only a symbol, not part of the image, so nothing is loaded there at boot.
     */
    avl_buffer = 0x4000000;
}
