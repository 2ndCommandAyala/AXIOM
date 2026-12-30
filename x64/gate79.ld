ENTRY(gate79)
SECTIONS {
    . = 0;
    .text : { *(.text .text.*) }
    ASSERT(gate79 == 0, "gate must start at offset zero")
    .other : { *(.data* .rodata* .bss* COMMON) }
    ASSERT(SIZEOF(.other) == 0, "unexpected external checker data")
    /DISCARD/ : { *(.note* .comment* .eh_frame*) }
}
