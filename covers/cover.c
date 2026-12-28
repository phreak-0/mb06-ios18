/* Album covers in the MUSIC.AP song list.
 * Installed as resident code at 0x110578 (free tail of MUSIC.AP's resident window, below MENGINE at 0x110800).
 * The song-list bank (tag 0x18661200) reaches svc 6 through a veneer; patch_covers.py points that veneer here.
 * After the list draw (svc6 sel 8) we draw each visible song's embedded cover over its row tile, using the
 * firmware's own chain (same as Now Playing): fsel index -> location -> set location -> ID3 parse -> show picture.
 * Only banks that do NOT load into the app slot 0x101000 are called (the list lives there). */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32;
typedef int (*fn4)(int, int, int, int);
typedef int (*fn5)(int, int, int, int, int);

#define SVC6        ((fn4)0x1102b9)        /* resident "svc 6" stub (UI driver) */
#define FSEL_INDEX  ((fn4)0x1c0a2077)      /* fsel_set_index(i)            -> 1 ok */
#define FSEL_GETLOC ((fn4)0x1c0a20cb)      /* fsel_get_location(loc, disk) -> 1 ok */
#define FSEL_SETLOC ((fn4)0x1c0a21b9)      /* fsel_set_location(loc, disk) */
#define ID3_GET     ((fn4)0x1c0e2001)      /* id3_get(info, name=0 current, parser type, 0) */
#define SHOW_PIC    ((fn5)0x18821801)      /* show_picture(mode, audio, offset, rect*, out*) */

#define LISTDATA    0x10116c               /* page data the song list hands to svc6 sel 8 */
#define CTRL        0x200754               /* list control: +1 disk, +8 top index (1-based) */
#define N_EXTRA     (*(volatile u16 *)0x20074a)   /* fixed entries before the folders */
#define N_DIRS      (*(volatile u16 *)0x20073c)
#define N_FILES     (*(volatile u16 *)0x20073e)
#define ROW_H 56
#define TILE_X 6
#define TILE_Y 41
#define TILE 44

#ifndef DIAG
static u32 locw[0xa0 / 4];                       /* fsel location (0x9c bytes) */
#endif
#define loc ((u8 *)locw)
#define info ((u8 *)0x2007d0)                    /* 0x2c bytes: free tail of MUSIC bss (0x2007cc..0x200800) */
static u16 rect[4], out[4];

/* shortcut: MP3 only (the only format the firmware's own cover reader handles reliably); add types if needed */
static int parser_type(const u8 *e)
{
    return ((e[0] | 32) == 'm' && (e[1] | 32) == 'p' && e[2] == '3') ? 5 : -1;
}

static u8 busy;                                  /* a cover decode yields; keep list redraws off the LCD meanwhile */

#ifdef DIAG
/* test build: log each row's last step to RAM that survives the warm reboot into flash mode */
#define LOG ((volatile u32 *)0x135f00)          /* [0] magic, [1] hook calls, [2] list draws, [4+row*4..] row records */
static void __attribute__((noinline)) mark(int n, int row, u32 a, u32 b) {
    volatile u32 *r = LOG + 4 + (row & 7) * 2; r[0] = n | a << 8; r[1] = b; }
#define MARK(n) mark(n, row, abs, 0)
#define MARKV(n, v) mark(n, row, abs, v)
#else
#define MARKV(n, v)
#define MARK(n)
#endif

static void cover(int row)
{
#ifdef DIAG
    u32 locw[0xa0 / 4];                             /* test build: on the stack (resident space) */
#endif
    u8 *ctrl = (u8 *)CTRL;
    int abs = *(u16 *)(ctrl + 8) + row;            /* 1-based list index; folders come first */
    int ex = N_EXTRA;                              /* same test as the list's own select handler (bank 0x18681200) */
    if (abs <= ex + N_DIRS || abs > ex + N_DIRS + N_FILES) { MARK(1); return; }
    int rv = FSEL_INDEX(abs - ex, 0, 0, 0);
    if (rv != 1) { MARKV(2, rv); return; }
    loc[0] = ctrl[1];
    rv = FSEL_GETLOC((int)(loc + 4), loc[0], 0, 0);
    if (rv != 1) { MARKV(3, rv); return; }
    int t = parser_type(loc + 8);
    if (t < 0) { MARKV(4, *(u32 *)(loc + 8)); return; }
    FSEL_SETLOC((int)(loc + 4), loc[0], 0, 0);
    for (int i = 0; i < 0x2c; i++) info[i] = 0;
    info[0x1f] = 1;                                 /* want album art */
    *(u32 *)(info + 0x28) = (u32)loc;               /* scratch for folder-art path; location no longer needed */
    rv = ID3_GET((int)info, 0, t, 0);
    if (info[0x1e] != 1) { MARKV(5, rv | info[0x1e] << 8 | t << 16); return; }       /* 1 = embedded JPEG found */
    rect[0] = TILE_X; rect[1] = TILE_Y + row * ROW_H; rect[2] = TILE; rect[3] = TILE;
    SHOW_PIC(0, 1, *(int *)(info + 0x28), (int)rect, (int)out);
    MARKV(6, *(u32 *)(info + 0x28));
}

int hook(int a, int b, int mode, int sel)
{
    if (sel == 8 && b == LISTDATA && mode == 5) return 0;   /* no name scrolling: its redraw garbles the cover (static text like iOS) */
    if (busy) return SVC6(a, b, mode, sel);
    int r = SVC6(a, b, mode, sel);
#ifdef DIAG
    if (LOG[0] != 0x52564f43) { for (int i = 0; i < 20; i++) LOG[i] = 0; LOG[0] = 0x52564f43; }
    LOG[1]++;
#endif
    if (sel != 8 || b != LISTDATA) return r;
#ifdef DIAG
    LOG[2]++;
#endif
    u16 *ld = (u16 *)LISTDATA;
    busy = 1;
    if (mode == 2 || mode == 3) {
        SVC6(0x8000 | 510, 8, 18, 0x1f);            /* "Songs" title (common.sty 510, theme/ios18_apps.py TITLE) */
        for (int i = 0; i < ld[0x58 / 2] && i < 8; i++) cover(i);
    } else {
        cover(ld[0x5c / 2]);                        /* old cursor row */
        if (ld[0x5a / 2] != ld[0x5c / 2]) cover(ld[0x5a / 2]);
    }
    busy = 0;
    return r;
}
