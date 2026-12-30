ENTRY(journal82)
SECTIONS {
    . = 0x12000;
    .text : { KEEP(*(.text.entry)) *(.text .text.*) *(.rodata .rodata.*) }
    .unexpected : { *(.data* .bss* .got* .plt* COMMON) }
    /DISCARD/ : { *(.comment .note* .eh_frame*) }
}
ASSERT(journal82 == 0x12000, "entry moved")
ASSERT(SIZEOF(.unexpected)==0, "unexpected mutable section")
ASSERT(. <= 0x14000, "two supervisor pages exceeded")
