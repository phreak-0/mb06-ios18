<div align="center">

# MB06 iOS 18

iOS 18 / Apple Music look for the AiWorth MB06 MP3 player.

<img src="docs/images/screens.png" alt="Home screen, Now Playing and song list" width="840">

<sub>Rendered from the theme files, not photos.</sub>

</div>

> [!WARNING]
> **Can brick your player.** The flasher has the NAND block map of one MB06 built in. Use at your own risk.

## What it changes

- iOS dark theme, "iPod" boot screen, 3 × 3 home screen
- iOS status bar (bold clock, iOS battery)
- Apple Music-style lists, "Songs" list with album covers, Now Playing
- iOS lock-screen style always-on clock
- Games app (Breakout, car game) instead of FM radio

## Player

AiWorth MB06 (Actions ATJ2157, 240 × 320). The patch applies only to the "iOS 27" `FWIMAGE.FW`
(SHA-256 `5e5a506b…01475c74`), which is not included. Tested on one player, on Linux.

## Install

```bash
cc -O2 -std=c99 -DUSE_LIBUSB=1 -o tools/actions_dump tools/actions_dump.c -lusb-1.0
python3 patch/mb06patch.py apply FWIMAGE.FW mb06-ios18-v1.1.0-beta.patch mb06-ios18.bin
./tools/actions_dump --id 10d6:1101 adfu_reboot   # unmount the player first
./tools/reflash.sh mb06-ios18.bin
```

The patch is on the [Releases](../../releases) page. If the player hangs, hold power for 10 s, then
plug it in while holding the boot key.

**Go back:** `./tools/reflash.sh FWIMAGE.FW`

## Build

Needs Pillow, numpy, Noto Sans and `arm-none-eabi-gcc`.

```bash
./build.sh FWIMAGE.FW mb06-ios18.bin
```

## How it was made

Reverse-engineered with Ghidra: the theme files were redrawn, and the apps got small Thumb-2 code
patches. Flashing uses a modified [actions_flash](https://github.com/ilyakurdyukov/actions_flash).
Notes: [docs/reverse-engineering.md](docs/reverse-engineering.md).

## Known issues

- Covers only show for MP3s with a baseline JPEG in ID3v2.3 (`tools/fix_art.sh` converts them).
- Long names in lists are cut off instead of scrolling.
- No FM radio.
- Untested on other units.

MIT licence ([LICENSE](LICENSE)). `actions_dump.c` and `adfus.bin` keep their own licence.
Made with [Claude Code](https://claude.com/claude-code).
