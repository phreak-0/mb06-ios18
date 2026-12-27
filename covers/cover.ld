ENTRY(hook)
SECTIONS { . = 0x110578; .text : { *(.text.hook) *(.text*) *(.rodata*) *(.data*) *(.bss*) *(COMMON) } }
