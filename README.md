<div align="center">

# MB06 iOS 18

A custom firmware for the AiWorth MB06 MP3 player that makes it look like iOS 18 and Apple Music.

<img src="docs/images/screens.png" alt="Home screen, Now Playing and song list" width="840">

<sub>The pictures are rendered from the built theme files. They are not photos of the player.</sub>

</div>

> [!WARNING]
> **This can brick your player.** Flashing writes straight to the NAND chip. The flasher has the
> block map of **one** MB06 built in. Your player may use a different map, and a wrong map can
> leave it stuck on the boot screen. Do this only if you accept that risk. No warranty.

## What it changes

Compared with the firmware it is built on:

| Part | Base firmware | This firmware |
|---|---|---|
| Colours | Original colours | Every image recoloured to the iOS dark palette, pure black backgrounds |
| Boot screen | Original logo | "iPod" on black |
| Home screen | Icon grid | iOS-style 3 × 3 grid with app labels |
| Lists and Settings | Original rows | Apple Music-style plain rows |
| Song list | Small rows | 5 rows of 56 px, each with a cover tile on the left |
| Now Playing | Original layout | Cover up top, centred title, progress bar, time, white ⏮ ⏯ ⏭ |
| Always-on clock | Original layout | iOS lock-screen layout: large centred time, date above it |
| Radio app | FM radio | Replaced by a Games app (Breakout and a car game) |

## Which player

- **Player:** AiWorth MB06, 240 × 320 screen.
- **Chip:** Actions ATJ2157 (ARM Cortex-M3).
- **USB IDs:** `10d6:1101` in normal mode, `10d6:10d6` in flash (ADFU) mode.
- **Base firmware:** the patch applies to exactly one file, a third-party "iOS 27" themed
  firmware (`FWIMAGE.FW`, 41,659,392 bytes), SHA-256
  `5e5a506b74a3d6d6ef4f79b970088c72cca6c161037032fc1d434ef601475c74`.
  It is not included here. The patch tool refuses any other file.

Tested on one player, on Linux.

## Install

You need Linux, `python3`, `libusb-1.0` and a C compiler.

1. Download `mb06-ios18-v1.0.0-beta.patch` from [Releases](../../releases).
2. Build the flasher:
   ```bash
   cd tools
   cc -O2 -std=c99 -DUSE_LIBUSB=1 -o actions_dump actions_dump.c -lusb-1.0
   ```
3. Make the firmware from your copy of the base file:
   ```bash
   python3 patch/mb06patch.py apply FWIMAGE.FW mb06-ios18-v1.0.0-beta.patch mb06-ios18.bin
   ```
4. Connect the player by USB. Unmount its drive, then put it into flash mode:
   ```bash
   ./tools/actions_dump --id 10d6:1101 adfu_reboot
   ```
5. Wait a few seconds, then flash both firmware copies (20 blocks each). The player restarts when it's done:
   ```bash
   ./tools/reflash.sh mb06-ios18.bin
   ```

If the player hangs or doesn't show up on USB: hold the power button for about 10 seconds. Then
plug it in while holding the boot key, and it starts in flash mode.

## Go back to the original firmware

Keep your base firmware file. To go back, put the player in flash mode (step 4) and flash that file
the same way:

```bash
./tools/reflash.sh FWIMAGE.FW
```

## Build it yourself

You need `python3` with Pillow and numpy, the Noto Sans fonts (`/usr/share/fonts/noto/`) and
`arm-none-eabi-gcc`.

```bash
./build.sh FWIMAGE.FW mb06-ios18.bin
```

`build.sh` does the following:

1. Builds the game code in `game/`.
2. Copies the theme files out of the base firmware.
3. Redraws them with `theme/retheme.py`, `ios18.py` and `ios18_apps.py`, and packs them back with `pack.py`.
4. Installs the games with `game/install_games.py`.
5. Patches the always-on clock with `game/patch_aod.py`.

The output is byte-identical to the release: SHA-256
`dec6a3da58b3293587fe9a98cef128ea1355e8a0ebf2664f6954351bc5953851`.

To make a patch from your own build: `python3 patch/mb06patch.py make FWIMAGE.FW mb06-ios18.bin out.patch`.

## How it was made

- **Firmware format.** The firmware is an LFI container: magic `0x0FF0AA55`, file directory at
  `0x200`, a checksum for each file, and header checksums. The bootloader checks all of them
  except the theme files (`.STY`). `pack.py` keeps them valid.
- **Theme files.** The `.STY` files hold raw RGB565 images, string tables and a binary layout
  table with the x/y position of each screen element. Pixel `0x0000` is transparent. Most of the
  look is changed here.
- **App code.** The apps (`.AP`) are Thumb-2 code in banks that load at fixed addresses. They
  call the system through `svc` calls. The games, the clock layout and the list changes are small
  code patches, found by disassembling with Ghidra.
- **Flashing.** The flasher is a modified copy of
  [actions_flash](https://github.com/ilyakurdyukov/actions_flash), with two added commands:
  `flash_lfi` and `nand_erase`. The NAND writer (`tools/nandwrite.c`) needs ECC mode `0x122` and
  the factory spare-area layout.
- **Block map.** The bootloader doesn't find firmware blocks by their tags. It uses a block map
  saved on the chip, and the flasher must write to exactly those blocks (`docs/brec_map.txt`).

More detail: [docs/reverse-engineering.md](docs/reverse-engineering.md).

## What doesn't work yet

- **Real album covers in the song list.** The tile shows a placeholder. The code in `covers/` is an
  experiment and isn't part of the release, because covers don't appear yet.
- **Covers on Now Playing** only show when the MP3 has a small baseline JPEG in an ID3v2.3 tag.
  `tools/fix_art.sh` converts covers to that format.
- **FM radio is gone**, because the Games app takes its place.
- **Other players.** The block map is the one read from a single MB06. It hasn't been tested on any other unit.

## Licence

MIT for the code in this repository; see [LICENSE](LICENSE). `tools/actions_dump.c` and
`tools/adfus.bin` come from [actions_flash](https://github.com/ilyakurdyukov/actions_flash) and keep
their original licence. No manufacturer firmware is included.

Made with [Claude Code](https://claude.com/claude-code).
