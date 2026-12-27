#!/bin/bash
# Reflash firmware to the MB06 player (must be in flash mode: 10d6:10d6).
# Usage: ./reflash.sh [firmware.bin]
set -e

FW="$(realpath "${1:?usage: reflash.sh firmware.bin}")"
cd "$(dirname "$0")"
LOG="$(mktemp)"; trap 'rm -f "$LOG"' EXIT
ad() { ./actions_dump chip 2157 simple_switch 0x118000 adfus.bin "$@"; }
for c in copy1 copy2; do
  for b in $(seq 0 19); do
    ok=0
    for t in 1 2 3; do
      if ad flash_lfi nandwrite.bin "$FW" $c $b > "$LOG" 2>&1 && grep -q "Flash complete" "$LOG" && ! grep -q FAIL "$LOG"; then ok=1; break; fi
    done
    [ $ok = 1 ] || { echo "FAILED $c block $b"; exit 1; }
  done
  echo "$c written"
done
ad reset
echo "done - player rebooting"
