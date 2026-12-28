#!/bin/bash
# Build the firmware from the base firmware.  usage: ./build.sh base_firmware.bin out.bin
# Needs: python3 with Pillow + numpy, Noto Sans fonts, arm-none-eabi-gcc.
set -e
BASE="$(realpath "$1")"; OUT="$(realpath -m "$2")"; cd "$(dirname "$0")"
W="$(mktemp -d)"; trap 'rm -rf "$W"' EXIT
(cd game && for n in menu car game; do
  arm-none-eabi-gcc -mcpu=cortex-m3 -mthumb -Os -ffreestanding -nostdlib -fno-builtin \
    -fno-tree-loop-distribute-patterns -Wl,--no-warn-rwx-segments -T bank.ld -o $n.elf $n.c start.S
  arm-none-eabi-objcopy -O binary -j .text $n.elf $n.bin; done)
cd theme
python3 extract_sty.py "$BASE"; mkdir -p out
python3 retheme.py; python3 ios18.py; python3 ios18_apps.py | tee "$W/apps.log"; grep -q 'apps ok' "$W/apps.log"
args=(); for f in out/*.sty; do n=$(basename "$f" .sty); args+=("${n^^}=$f"); done
python3 pack.py "$BASE" "$W/theme.bin" "${args[@]}"
cd ../game
python3 install_games.py "$W/theme.bin" "$W/games.bin"
python3 patch_aod.py "$W/games.bin" "$W/aod.bin"
cd ../covers && sh build.sh >/dev/null
python3 patch_covers.py "$W/aod.bin" "$OUT"
sha256sum "$OUT"
