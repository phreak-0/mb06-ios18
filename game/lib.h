/* Shared helpers, compiled into every bank separately (banks share the 0x101000 slot, so no
 * cross-bank data). Syscalls are documented in game.c / notes/RE_apps.md. */
typedef unsigned short u16;
typedef unsigned int u32;

int svc7(int a, int b, int c, int sel);
int svc15(int a, int b, int c, int sel);

#ifndef LCD_BUF
#define LCD_BUF ((volatile u16 *)0x306700)   /* 0x800 bytes; AUD_DEV data starts at 0x306f00 */
#endif
#define MAXPX 960
#define RGB(r, g, b) (u16)((((r) >> 3) << 11) | (((g) >> 2) << 5) | ((b) >> 3))
#define BLACK 0
#define WHITE RGB(255, 255, 255)
#define UNUSED __attribute__((unused))

#define K_BACK 3
#define K_PREV 4
#define K_PLAY 5
#define K_NEXT 6
#define EV_DOWN 0x2000
#define EV_UP 0x0400

static void flush(int x, int y, int w, int r)
{
    u16 rect[4] = {(u16)x, (u16)y, (u16)w, (u16)r};
    svc7((int)rect, 0, 0, 0);
    svc7(w * r, w, 0, 10);
    svc7(0, 0, 0, 11);
}

static UNUSED void fill(int x, int y, int w, int h, u16 c)
{
    if (x < 0) { w += x; x = 0; }
    if (y < 0) { h += y; y = 0; }
    if (x + w > 240) w = 240 - x;
    if (y + h > 320) h = 320 - y;
    if (w <= 0 || h <= 0) return;
    int rows = MAXPX / w;
    while (h > 0) {
        int r = h < rows ? h : rows, n = w * r;
        for (int i = 0; i < n; i++) LCD_BUF[i] = c;
        flush(x, y, w, r);
        y += r; h -= r;
    }
}

/* 5x7 font, rows top->bottom, bit 4 = left column */
#ifdef DIGITS_ONLY   /* keeps small banks under 2 KB */
static const char glyph_chars[] = "0123456789 ";
static const unsigned char glyph_rows[][7] = {
#else
static const char glyph_chars[] = "ABCEGHIKLMNOPRSTUVWXY0123456789= ";
static const unsigned char glyph_rows[][7] = {
    {14, 17, 17, 31, 17, 17, 17}, {30, 17, 17, 30, 17, 17, 30}, {14, 17, 16, 16, 16, 17, 14},
    {31, 16, 16, 30, 16, 16, 31}, {14, 17, 16, 23, 17, 17, 15}, {17, 17, 17, 31, 17, 17, 17},
    {14, 4, 4, 4, 4, 4, 14}, {17, 18, 20, 24, 20, 18, 17}, {16, 16, 16, 16, 16, 16, 31},
    {17, 27, 21, 21, 17, 17, 17}, {17, 25, 21, 19, 17, 17, 17}, {14, 17, 17, 17, 17, 17, 14},
    {30, 17, 17, 30, 16, 16, 16}, {30, 17, 17, 30, 20, 18, 17}, {15, 16, 16, 14, 1, 1, 30},
    {31, 4, 4, 4, 4, 4, 4}, {17, 17, 17, 17, 17, 17, 14}, {17, 17, 17, 17, 17, 10, 4},
    {17, 17, 17, 21, 21, 21, 10}, {17, 17, 10, 4, 10, 17, 17}, {17, 17, 10, 4, 4, 4, 4},
#endif
    {14, 17, 19, 21, 25, 17, 14}, {4, 12, 4, 4, 4, 4, 14}, {14, 17, 1, 2, 4, 8, 31},
    {31, 2, 4, 2, 1, 17, 14}, {2, 6, 10, 18, 31, 2, 2}, {31, 16, 30, 1, 1, 17, 14},
    {6, 8, 16, 30, 17, 17, 14}, {31, 1, 2, 4, 8, 8, 8}, {14, 17, 17, 14, 17, 17, 14},
    {14, 17, 17, 15, 1, 2, 12}, {0, 0, 31, 0, 31, 0, 0}, {0, 0, 0, 0, 0, 0, 0}};

static int text_w(const char *s, int sc) { int n = 0; while (s[n]) n++; return n ? n * 6 * sc - sc : 0; }

/* draws text with a solid background box so it can overwrite older text */
static UNUSED void text(int x, int y, const char *s, int sc, u16 fg, u16 bg)
{
    int w = text_w(s, sc), h = 7 * sc;
    if (w <= 0 || w > MAXPX) return;
    for (int row = 0; row < h; row++) {     /* one screen row per flush keeps the buffer small */
        int gy = row / sc, i = 0;
        for (const char *p = s; *p; p++) {
            int g = 0; while (glyph_chars[g] && glyph_chars[g] != *p) g++;
            int bits = glyph_chars[g] ? glyph_rows[g][gy] : 0;
            for (int cx = 0; cx < 6 * sc && i < w; cx++, i++)
                LCD_BUF[i] = (cx < 5 * sc && (bits & (16 >> (cx / sc)))) ? fg : bg;
        }
        flush(x, y + row, w, 1);
    }
}

static UNUSED void text_c(int y, const char *s, int sc, u16 fg, u16 bg) { text((240 - text_w(s, sc)) / 2, y, s, sc, fg, bg); }

static UNUSED void number_str(char *b, int v)   /* writes decimal v into b (max 6 digits + 0) */
{
    char t[7]; int n = 0;
    do { t[n++] = '0' + v % 10; v /= 10; } while (v && n < 6);
    for (int i = 0; i < n; i++) b[i] = t[n - 1 - i];
    b[n] = 0;
}

/* next key event or 0; returns (key << 16) | event */
static UNUSED int key_event(void)
{
    u32 m;
    while (svc15(4, (int)&m, 0, 25) == 0)
        if ((m & 0xff) == 0) return (int)(((m >> 8) & 0xff) << 16 | (m >> 16));
    return 0;
}

static UNUSED void sleep_tick(void) { svc15(1, 0, 0, 49); }
static UNUSED u32 now(void) { return (u32)svc15(0, 0, 0, 28); }
