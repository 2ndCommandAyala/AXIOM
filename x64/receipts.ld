/* Entry at offset zero. Relative calls only; copied as one immutable unit. */
ENTRY(receipt_batch)
SECTIONS {
    . = 0;
    .text : { *(.text.entry) *(.text .text.*) }
    .unexpected : { *(.data* .bss* .rodata* .got* .plt* COMMON) }
    /DISCARD/ : { *(.comment .note* .eh_frame*) }
}
ASSERT(receipt_batch == 0, "entry offset changed")
ASSERT(SIZEOF(.unexpected) == 0, "expected freestanding code only")
