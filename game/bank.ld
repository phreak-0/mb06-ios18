/* App banks are loaded at 0x101000; the common library starts at 0x101800, so everything must end below it. */
SECTIONS
{
    . = 0x101000;
    .text : { *(.text.entry) *(.text*) *(.rodata*) *(.data*) }
    .bss : { *(.bss*) *(COMMON) }
    ASSERT(. <= 0x101800, "game bank too big")
    /DISCARD/ : { *(.ARM.*) *(.comment) }
}
