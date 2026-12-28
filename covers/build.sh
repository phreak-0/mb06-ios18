#!/bin/sh
# builds cover.bin (release) and diag.bin (logs each row's last step to RAM 0x135f00)
set -e; cd "$(dirname "$0")"
F="-mcpu=cortex-m3 -mthumb -Os -ffreestanding -nostdlib -fno-builtin -ffunction-sections -fno-tree-loop-distribute-patterns -Wl,--no-warn-rwx-segments -T cover.ld"
arm-none-eabi-gcc $F -o cover.elf cover.c && arm-none-eabi-objcopy -O binary -j .text cover.elf cover.bin
arm-none-eabi-gcc $F -DDIAG -o diag.elf cover.c && arm-none-eabi-objcopy -O binary -j .text diag.elf diag.bin
ls -l cover.bin diag.bin | awk '{print $9, $5}'
