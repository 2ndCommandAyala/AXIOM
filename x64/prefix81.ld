ENTRY(prefix81)
SECTIONS {
    . = 0;
    .text : { *(.text .text.*) }
    ASSERT(prefix81 == 0, "prefix guard must start at offset zero")
    .other : { *(.data* .rodata* .bss* COMMON) }
    ASSERT(SIZEOF(.other) == 0, "unexpected external guard data")
    /DISCARD/ : { *(.note* .comment* .eh_frame*) }
}
