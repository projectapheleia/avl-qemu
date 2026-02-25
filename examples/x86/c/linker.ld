/* Tell the linker that the entry point is the _start label in boot.s */
ENTRY(_start)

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

    /* Move the hook to 64MB - far away from the kernel binary */
    . = 0x4000000;
    .avl_mem (NOLOAD) : {
        *(.avl_mem)
    }
}
