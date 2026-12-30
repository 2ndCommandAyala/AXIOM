ENTRY(_start)
SECTIONS {
    . = 0x40080000;
    .text : { KEEP(*(.text.boot)) *(.text .text.*) }
    .rodata : { *(.rodata .rodata.*) }
    .unexpected : { *(.data* .bss* .got* .plt* COMMON) }
    /DISCARD/ : { *(.comment .note* .eh_frame*) }
}
ASSERT(SIZEOF(.unexpected)==0,"unexpected mutable data")
ASSERT(. < 0x40090000,"image overlaps stack reserve")
