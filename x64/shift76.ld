ENTRY(boot61)
SECTIONS {
    . = 0x10000;
    .text : { KEEP(*(.text.entry)) *(.text .text.*) *(.rodata .rodata.*) }
    .unexpected : { *(.data* .bss* .got* .plt* COMMON) }
    /DISCARD/ : { *(.comment .note* .eh_frame*) }
}
ASSERT(boot61 == 0x10000, "entry moved")
ASSERT(SIZEOF(.unexpected)==0, "mutable section")
ASSERT(. <= 0x14000, "four supervisor pages exceeded")
