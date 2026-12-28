# Reverse engineering of the player's apps (.AP) — status

## App container (ARM / ATJ2157), "YQHX"
All `.AP` share one header (example WORKSTEP.AP):
```
+00 00040150        version/flags
+04 'yqhx'          magic
+08 0x2800          file offset of resident code
+0C 0x234           resident code size
+10 0x110000        resident code load address (RAM)
+14 0x3000          file offset of initialised data
+18 0x98..0x200     data size
+1C 0x200000        data load address
+20 0x23c..0x618    bss size (?)
+24 0x200098..      bss start (= data load + data size)
+28 0x110001        entry point (Thumb)
```
After the data block come swappable **code banks** (overlays), as documented for the MIPS sibling chip in
https://github.com/kilicdev/actions_flash `RE_NOTES.md` §1.2 (bank tags, 0x800-byte bank slots).
Kernel: `KERNEL.DRV` (same yqhx container), `KER_TEXT.BIN`, `KER_INIT.BIN`; `KER_DATA.BIN` is a table of
Thumb function pointers (0x0011c7eb, …) = kernel API table.

## System calls
- Apps call stubs in their resident code (WORKSTEP: 0x110104…0x11012c), each stub is a single
  `svc N` (Thumb `0xDFnn`); the SVC handler returns via `lr`, so `bl stub` == syscall N.
- Observed N: 0,1,2,6,7,8,9,10,11,15,16,17,64,65,66,67,69.
- Some are multiplexed: `svc 16` called with selector in `r3` (0x10, 0x33, 0x0d …), args in r0–r2.
- Next step: map selectors → functions by cross-referencing the strings/log messages each app prints
  right before the call, and the handler table in KERNEL.DRV / KER_TEXT.BIN.

## Screen layout (done, see README §4b)
Binary layout table after `</ResDescriptor>` in each .STY; dumps in `notes/layouts/`.

## What a custom app (e.g. a game) still needs
1. Which syscall/selector: draw picture / fill rect / LCD update (UI driver = DRV_UI.DRV, DRV_LCD.DRV).
2. Which syscall: get key / message loop, and how an app exits back to the main menu (return value =
   next app id; see MAINMENU_AP_ID_ARRAY in CONFIG.TXT).
3. Build: Thumb-2 code linked at 0x110000, data at 0x200000, wrap in the header above, replace a
   rarely used app (WORKSTEP.AP = "Steps") so it appears in the menu without touching the menu code,
   update LFI checksums (pack.py must be extended for non-STY files — the bootloader checks .AP sums).

## Progress 2026-12-15
- `re/ap/svcmap.py` (copied to handoff/tools): counts (svc, r3-selector) pairs. Most used:
  svc15 sel 28 (60), sel 25 (55), sel 51/52 (21 each), sel 30, 49 …; svc16 sel 11 (48), sel 0 (29), sel 13/14/16/17 (20 each).
  (Only resident code scanned; bank code reaches stubs through other addresses — extend the scanner.)
- Driver header (DRV_UI/KEY/DRV_LCD/...): same yqhx layout, plus +0x28/+0x2C = two tagged entry points
  (DRV_UI 0x03000c01/0x03000d11, KEY 0x0c800453/0x0c820401, DRV_LCD 0x13800001/0x13800041),
  +0x30.. = bank file offsets, +0x3C = RAM address of the driver's API table.
- DRV_UI API table @0x10fed4: 35 entries, mix of resident Thumb pointers (0x0010e2f7…) and
  bank-tagged pointers (0x13080063, 0x0b180401, 0x03020c01 …). Tag format still to decode
  (top byte = bank group, next byte = bank index?, low 16 bits = offset|1).
- KER_DATA.BIN = kernel syscall table (256 words): idx 0–31 resident kernel functions
  (KERNEL.DRV resident vma 0x11a980..0x11e7d8), higher indexes mix tagged bank pointers 0x0f8…/0x178….
  svc15 selectors (≤62) probably index this table.
- No API name strings anywhere -> functions must be identified from their code (e.g. which one writes
  the LCD controller registers, which one reads the key driver).
- Next: decode the bank tag format (find the kernel's bank loader that consumes tags), then follow
  svc15 sel 25/28 into the kernel/UI driver to find "show picture" and "get message/key".
- **Bank tag format (decoded from the kernel bank loader at 0x11b02c):** a "tagged" code address is
  `tag = (type << 23) | (bank << 17) | offset17 | 1`. type (6 bits) 48..61 selects the module/slot
  (48 = current app, slot 4; others = drivers, slots 5..17), bank (6 bits) = index into that module's
  bank table (12-byte entries: file offset, load info, size), offset17 = position; the bank is loaded to
  `0x100000 + (load info & 0x1ffff)` and the call continues there. Verified: MUSIC.AP has 297 type-48
  tags over banks 4..25, SETTING.AP 402 (mostly bank 6).

## SYSTEM CALLS — fully mapped (2026-12-15)
SVC handler in KERNEL.DRV resident @0x11ac80: reads the svc immediate from the stacked PC.
- svc N >= 64  -> table64[N & 15] (RAM 0x2020ec)
- 17 <= N < 64 -> fixed handler 0x11c3bf
- N < 17       -> subtable_dir[N][r3]  (RAM dir 0x202914), args r0..r2, r3 = function index.
  The handler rewrites the stacked PC, so the function returns directly to the app.
**svc N == driver/module id N** (header word0 bits 8..15); each module registers its API table
(header +0x3C) in the dir when loaded:
| svc | module | API table (vma) | entries |
|---|---|---|---|
| 0 | NAND.DRV | 0x203000 | 13 |
| 1 | CARD.DRV / CARDS.DRV | 0x11a884 | 6 |
| 2 | UHOST.DRV | 0xbfc36c1c | 6 |
| 3/4/5 | FAT32N/FAT16N/EXFATN.DRV (file system) | 0x302fc0 / 0x30315c | 31 |
| **6** | **DRV_UI.DRV (all UI drawing)** | 0x10fed4 | 35 |
| **7** | **DRV_LCD.DRV** | 0x202e94 (in its data section) | ? |
| 8 | DRV_FM.DRV | 0x200b30 | ? |
| **9** | **KEY.DRV (buttons)** | 0x2030e0 (data section) | ? |
| 10 | DRV_I2C.DRV | 0x301150 | ? |
| 11 | AUD_DEV.DRV | 0x307c64 | 39 |
| 15 | kernel (table at KERNEL data +0x88 = vma 0x201e88) | 64 |
| 16 | core system (KERNEL data +0x00 = vma 0x201e00, same as KER_DATA.BIN) | 32 |
Kernel init (KER_INIT.BIN @0x3f8) sets dir[15]=0x201e88, dir[16]=0x201e00.
App ids: MUSIC.AP 1, MENGINE.AP 2, MANAGER.AP 3 (header word0 0x0150 / 0x0250 / 0x0350).

## NEXT for a game
1. Name the 35 DRV_UI functions (svc 6, r3=0..34): disassemble each (tagged ones live in DRV_UI banks:
   bank table at DRV_UI header +0x30..), find "draw picture by style id", "fill rect", "update".
   The SDK header is not public (searched).
2. KEY.DRV API (svc 9) for reading buttons; or the core message loop in svc 16 (sel 11 is the most used).
3. Write the game as a Thumb app: resident code at 0x110000, data 0x200000, header as above, replace
   WORKSTEP.AP ("Steps"), fix its LFI checksum (bootloader checks .AP files).

## Function usage across all apps (tools/calls.py; outputs notes/usage_svc*.txt)
- App banks: bank table at **file 0x800** (12-byte entries: file offset, load tag, size); banks run at
  `0x100000 + (load & 0x1ffff)` = **0x101000** for apps. Banks reach syscall stubs through veneers
  `movw ip,#lo; movt ip,#hi; bx ip` (target = resident `svc N` stub).
- Driver banks (DRV_UI): group0 (tags 0x03…) file base 0xE400, group2 (0x13…) base 0x3000, 0x400-byte banks;
  group1 (0x0b…) base probably 0x7400 (unconfirmed).
- Identified: **svc16 sel0 = memcpy(dst,src,len)**, **svc16 sel1 = memset(dst,val,len)**,
  svc16 sel13/14/16/17 = per-app start/exit housekeeping (every app once).
- UI (svc6) most used: sel8 (103, r2=5, ids 81/57 → probably "show element N of layout"), sel3 (63),
  sel31 (65), sel2 (58), sel0/1 (45/44), sel14 (42), sel10/11 (once per app, no args → open/close style
  file?), sel18/19/20 (r0 240/31/100 → regions/clear?), sel21 (EBOOK/TOOLS, coords 126/20/16/128 → text/rect at x,y?).
- LCD (svc7) used only by PICTURE/VIDEO/UDISK/CONFIG = raw pixel output → best path for a game.
- KEY (svc9) used by engines/SETTING; normal apps probably receive keys as messages via svc16 sel10/11.

## LCD driver (svc 7) — raw drawing API FOUND
DRV_LCD resident vma 0x119700 (file 0x800), API table (data section, vma 0x202e94), 14 entries:
`0:0x119b89 1:tag 2:0x119c89 3:tag 4:tag 5:tag 6:0x1197d5 7:0x119815 8:tag 9:0x1198e9 10:0x119aa5 11:0x1199b7 12:0x119965 13:0x11993d`
- **svc7 sel0 = lcd_set_window(rect*)**, rect = `u16 x, y, w, h` (computes x+w-1, y+h-1; handles rotation modes 3/5).
- **svc7 sel6 = lcd_write_pixels(buf, pixel_count, r2=0)**: RGB565 data into the current window (count*2 bytes).
- svc7 sel2 = set mode/rotation (sends LCD cmd 0x36 MADCTL). sel9 = transfer mode (DMA 0x9600 = 240×160 px).
- sel7 = empty stub (bx lr). Internals: 0x119b20 lock, 0x119b4e unlock, 0x119700 = write LCD command byte
  (controller base literal @0x119818, command reg +0x14).
- MMIO: LCD 0xC01A0000, DMA 0xC0070000/0xC0070200/0xC0071000, GPIO/mux 0xC01C0000, CMU 0xC0001000.
=> a game can draw with: svc7(sel0, &rect) then svc7(sel6, pixels, n).

## Input, messages, app lifecycle — DECODED (2026-12-15, offline, nothing flashed)
Kernel is **uC/OS-II** (TCB fields, OSRdyTbl). svc15 = kernel API:
| svc15 sel | function |
|---|---|
| 25 | `mq_receive(queue, buf)` non-blocking, 0 = got msg, -34 = empty. queue 3 = system msgs (u16), **queue 4 = keys (u32)**, others 16-byte msgs |
| 24 | `mq_send(queue, buf)` (KEY driver sends to queue 4) ; 26 = queue flush/count |
| 28 | time counter (timer/24000 → ms) ; used by the app timer list (period u16 @+2, next @+8, callback @+12) |
| 49 | `OSTimeDly(ticks)` sleep |
| 51/52 | scheduler lock / unlock |
| 18/19 | VM (settings storage) read/write |
svc16: sel16 alloc process id, **sel13 create app process**(&{entry, arg, …}, prio, pid), **sel14 exit process(code)**, sel17 free pid.

**Key message** (queue 4, u32): `byte0 type (0 = key) | key << 8 | event << 16`;
event 0x2000 down, 0x1000 long (5 scans), 0x0800 hold repeat, 0x0400 up (KEY.DRV 0x112718).
**Key codes** (from the stock key-map tables {u8 key,0,u16 event,u16 action}, e.g. MUSIC file 0x5da4/0xa32e,
common 0x9250): **3 = back, 4 = prev, 5 = play/OK, 6 = next**, 10 = back too, 7/9 others (volume/M).
Hardware: KEY.DRV reads ADC `[0xc0010000+0x64]&0x3ff` (thresholds 0x86, 0xf0 → keys 1,2), on-key bit
`[0xc0010000+0x2c]&2` → key 0, 5 GPIO keys → 3..7, then remap table (bss 0x20310c, identity by default).

**App lifecycle** (WORKSTEP resident 0x110000): entry allocs pid, creates the main process (0x110075),
which calls bank 1 main (tag 0x18021001) and exits with its result via svc16 sel14. Main returns an
app result (Steps exits with **0x8006**, 0x8015 = no "back to menu" message; others post msg 0x201 to queue 15).

**Banks — exact call model**: bank code is LINKED at its tag address (e.g. bank1 at 0x18021000) but RUNS at
0x101000; a BL to another bank lands on an unmapped low address, the kernel's abort handler rebuilds the
tag from the caller's link base and loads the bank (verified: bank1 `bl 0x141000` = tag 0x18061000 = bank 3).
Type 48 = app banks (table @file 0x800, load 0x101000, max 0x800 bytes); **type 49 = the common UI
library, a second bank table inside every app @file 0x1000** (load 0x101800/0x101a00).
Kernel bank loader 0x11b02c: only checks entry size != 0, copies to 0x100000+(load & 0x1ffff).

**Raw LCD drawing (stock sequence, UDISK 0x10c5f8)**: svc7 sel2(0) portrait → sel0(&rect{x,y,w,h}) →
fill LCD buffer **0x306700 (max 0x800 bytes = 1024 px; AUD_DEV data starts at 0x306f00)** →
sel10(n_pixels, w) → sel11(0) DMA + wait. (sel11(1) uses buffer 0x304f00.)

## GAME — built (handoff/game/), NOT flashed
Breakout (iOS colours), `game.c` + `start.S` + `bank.ld` → `game.bin` (1528 bytes, linked at 0x101000,
only svc7/svc15, no libc). Installed by `install_game.py in_fw out_fw` into WORKSTEP.AP:
free hole file 0x3200..0x37ff, bank table entry 8 = (0x3200, 0x18101000, size), Steps' main loop
BLs at 0x101214 (bank 3) and 0x101256 (bank 5) → bank 8; game returns 0x8006 = Steps' own exit path.
Menu label "Step" → "Game" (setting.sty 25×, mainmenu.sty 28×). Output: firmware/firmware_ios18_game.bin
(= firmware_ios18_next.bin + game; all LFI sums verified).
Controls: prev/next = move paddle (hold), play = launch / pause / restart, back = leave.
Tested on PC: `sim.c` / `sim_auto.c` emulate the syscalls (autoplay cleared 11 levels in 60k frames,
all LCD windows in bounds, exit 0x8006). Screenshots: game/game_sim.png.
Known limits: system messages (queue 3, e.g. USB plug) are not read while the game runs — they are
handled after leaving. Not yet run on hardware.

## Games app (2026-12-15, flashed: firmware/firmware_ios18_games.bin)
Home "Game" (Radio slot) opens a menu (bank 8) -> Breakout (bank 9) / Highway car game (bank 10). Built into RADIO.AP file space by game/install_games.py (copy of WORKSTEP.AP + banks at 0x11000/0x11800/0x12000). Bank code runs at its tag address, so bank->bank calls/returns are handled by the kernel abort handler (0x11ac4c -> 0x11b1b4). Each bank <= 0x800 incl. bss.

## Lists (song list etc.) — RE in progress (2026-12-18)
- All lists use common.sty rows 434 (normal) / 435 (selected), 240x43. Selected-text colour was 0xFE00.
- 13 list styles in common.sty layout 0x939424..0x93a2b8. Each: 6-word header `(a, b, 100|128, 25|16|18|20|24, 0xFFFF, N)`
  (N = 1/4/5/6, maybe rows per page) + 6 identical 22-halfword row records:
  `[233|0x8000, icon, icon_sel, ix, iy, 434, 435, 0, 35, arrow, arrow_sel, ax, ay, 20, 45, 175, 24, txt_col, sel_col, 1280|1360, 3218|3202, 0]`.
  Rows carry no per-row y -> the driver steps them (pitch probably = 434's height). No 43 / 44 constants in app code.
- List drawing is NOT app code: it is a UI-driver API. DRV_UI.DRV: resident code file 0x800 -> 0x10e000, banked code
  file 0x3000.. -> 0x30X0000 (bank X<<17), API pointer table at file 0x2714 (0x3020c01, 0x10f20d, 0x3060c01, ...).
  App veneers 0x1101xx (movw/movt ip; bx ip) are svc stubs; 0x11010d = draw picture (id|0x8000, x, y, 31).
- Next: map which API index is listbox (follow the 0x1101xx stub -> svc number -> table index), find the row loop.
- Free space for taller row images: the XML <ResDescriptor> in common.sty (0x92363d..0x937ef4, 84 KB), assumed unread.
- SOLVED: Ghidra 12.1.4 in ~/tools (JDK 21 in ~/tools/jdk-21*, set in support/launch.properties). Scripts: tools/ghidra/MapUI.java + Dump.java
  (must be copied to ~/tools/ghidra_scripts, Ghidra refuses hidden dirs). Output tools/ghidra/drv_ui.c.
  Listbox header word 0x062b: byte +0x16 = row height (43), +0x17 = rows/page (6); DRV_UI FUN_030c0c00 does y = (i % rows)*h + base.
  ios18_apps.bigger_lists(): 56px rows x5, 434/435 + icons 80/89 (44x44 art tile) relocated into XML region. Flashed firmware_ios18_bigrows.bin.
- Row record (22 hw): f1/f2 icon, f3/f4 icon x/y, f5/f6 bg normal/sel, f7/f8 bg x/y, f9/f10 arrow, f13 text x, f15 text w,
  f19 flags: bits 0x30 normal-icon mode, 0xc0 sel-icon mode (1 = fixed f1/f2; 0 = no icon), 0x300/0xc00 bg modes. Text y is centred by the driver.
  Song list = row style with icon 383 (music file). Scrolling selected name redraws from a copy stored RIGHT AFTER image 435
  (FUN_0010e07c: off + w*h*2) -> 435 must be written twice. firmware_ios18_art.bin = tile + scroll fix (not yet flashed).

## Album covers in the song list (2026-12-18) — covers/cover.c + covers/patch_covers.py, firmware_ios18_covers.bin
- Song/file list = MUSIC.AP bank tag 0x18661200 (runs at 0x101200; page names at 0x101000, page data 0x10116c,
  ctrl 0x200754: +1 disk, +8 top (1-based); dirs u16 @0x20074a, files u16 @0x20073c, folders listed first).
- svc6 sel 8 = listbox draw (DRV_UI 0x10e2f6): r0 style, r1 page data (+0x58 rows, +0x5a cursor row, +0x5c old row),
  r2 mode (5 = text scroll only, 2/3 = whole page, else 2 rows). Row draw = DRV_UI bank 0x13180000.
- Cover chain (same as Now Playing): fsel_set_index 0x1c0a2077 -> fsel_get_location 0x1c0a20cb(loc+4, disk) ->
  fsel_set_location 0x1c0a21b9 -> id3_get 0x1c0e2001(info,0,type) [info+0x1f=1 want art, +0x1e==1 found,
  +0x28 = JPEG offset] -> show_picture 0x18821801(0, 1, offset, rect*, out*) (loads mmm_id.al = JPEG decoder,
  scales into rect, draws to LCD). Parser types: MP1/2/3 5, WMA 7, APE 3, FLAC 4, OGG 6, AAC/M4A 1, AAX 2.
- Hook: resident 0x110578..0x1107fc (MENGINE owns 0x110800+), info block at 0x2007d0 (free bss tail);
  the bank's svc6 veneer (link 0x186616c8) -> hook. Never call type-48 banks from the hook (they load over the list).
- Ghidra: tools/ghidra/MapAP.java maps any YQHX module (banks at tag addresses, tables 0x800/0x1000/0x1800/0x2000).

## List styles and covers (v1.1.0)
- common.sty layout index at 0x938000: 8-byte entries (ptr, count). Entry 6 = list styles, 16 entries of 28 bytes
  at 0x938cc4. Each entry: +0 u32 row-records ptr (records at ptr+12, 44 bytes each), +0x16 u16 header
  (rows<<8 | row height). The Music song list asks for style 0x6000 = entry 0.
- Row draw (DRV_UI bank 0x13180000): icon at (+6, row*h + +8), text x = +0x1a, width +0x1e,
  text y = row*h + bg y + (h-16)/2. The bl at 0x13180340 starts name scrolling (NOPed: its redraw broke covers).
- Song list: fsel index = list index - fixed entries (u16 0x20074a); folders u16 0x20073c, files u16 0x20073e.
- svc6 sel 0x1f draws a common.sty picture (id|0x8000, x, y); slot 510 holds the "Songs" title.
