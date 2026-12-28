<div align="center">

# MB06 iOS 18

iOS 18 / Apple Music look for the AiWorth MB06 MP3 player.

<img src="docs/images/screens.png" alt="Home screen, Now Playing and song list" width="840">

</div>

> [!WARNING]
> **Can brick your player.** Tested on one MB06 only. Use at your own risk.

## Install

Needs the "iOS 27" `FWIMAGE.FW` (SHA-256 `5e5a506b…01475c74`, not included) and the patch from [Releases](../../releases).

```bash
cc -O2 -std=c99 -DUSE_LIBUSB=1 -o tools/actions_dump tools/actions_dump.c -lusb-1.0
python3 patch/mb06patch.py apply FWIMAGE.FW mb06-ios18-v1.1.0-beta.patch mb06-ios18.bin
./tools/actions_dump --id 10d6:1101 adfu_reboot
./tools/reflash.sh mb06-ios18.bin
```

Go back: `./tools/reflash.sh FWIMAGE.FW`

## Known issues

- Covers need MP3s with a baseline JPEG (`tools/fix_art.sh` fixes them).
- No FM radio.

Build: `./build.sh FWIMAGE.FW mb06-ios18.bin`. How it works: [docs/reverse-engineering.md](docs/reverse-engineering.md). MIT licence.
