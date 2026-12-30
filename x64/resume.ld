/* Include only the two-argument entry and its functions, not the old wrapper. */
ENTRY(resume_batch)
SECTIONS {
    . = 0;
    /DISCARD/ : { *(.text.entry .comment .note* .eh_frame*) }
    .text : { *(.text.resume) *(.text .text.*) }
    .unexpected : { *(.data* .bss* .rodata* .got* .plt* COMMON) }
}
ASSERT(resume_batch == 0, "entry offset changed")
ASSERT(SIZEOF(.unexpected) == 0, "expected freestanding code only")
