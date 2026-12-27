/* Breakout for the AiWorth MB06 (Actions ATJ2157), runs as code bank 8 of WORKSTEP.AP.
 * Self-contained: talks to the OS only through syscall stubs (start.S). See notes/RE_apps.md.
 *   svc7  sel2(mode)          LCD rotation, 0 = portrait (what the UI uses)
 *   svc7  sel0(&rect)         set LCD window {u16 x,y,w,h}
 *   svc7  sel10(n, w)         set DMA size for n pixels from the LCD buffer
 *   svc7  sel11(0)            DMA LCD buffer 0x306700 -> window, waits for completion
 *   svc15 sel25(4, &msg)      non-blocking receive from key queue; 0 = got one
 *   svc15 sel49(ticks)        sleep (uC/OS OSTimeDly)
 *   svc15 sel28()             time counter (only used as random seed)
 * Key msg u32: byte0 type (0 = key), byte1 key code, bits16.. event
 * (0x2000 down, 0x1000 long, 0x800 hold repeat, 0x400 up). Codes from the stock key maps:
 * 3 = back, 4 = prev, 5 = play, 6 = next (10 = back too). */
typedef unsigned short u16;
typedef unsigned int u32;

int svc7(int a, int b, int c, int sel);
int svc15(int a, int b, int c, int sel);

#ifndef LCD_BUF
#define LCD_BUF ((volatile u16 *)0x306700)
#endif   /* 0x800 bytes; AUD_DEV data starts at 0x306f00 */
#define MAXPX 960
#define RGB(r, g, b) (u16)((((r) >> 3) << 11) | (((g) >> 2) << 5) | ((b) >> 3))
#define BLACK 0
#define WHITE RGB(255, 255, 255)
#define GREY RGB(58, 58, 60)

#define COLS 8
#define ROWS 6
#define BW 27
#define BH 10
#define BX0 5
#define BY0 44
#define BPX 29   /* brick pitch x */
#define BPY 13   /* brick pitch y */
#define PW 44
#define PH 6
#define PY 298
#define BS 6     /* ball size */
#define TOP 30

static const u16 row_col[ROWS] = {   /* iOS system colours */
    RGB(255, 59, 48), RGB(255, 149, 0), RGB(255, 204, 0),
    RGB(52, 199, 89), RGB(10, 132, 255), RGB(191, 90, 242)};
static const u16 font[10] = {        /* 3x5 digits, bit 14 = top-left */
    0x7B6F, 0x2C97, 0x73E7, 0x73CF, 0x5BC9, 0x79CF, 0x79EF, 0x7249, 0x7BEF, 0x7BCF};

static struct {
    unsigned char brick[ROWS][COLS];
    int px, bx, by, vx, vy, left, right, held, lives, score, bricks, level, run;
    u32 seed;
} g;

static void fill(int x, int y, int w, int h, u16 c)
{
    if (x < 0) { w += x; x = 0; }
    if (y < 0) { h += y; y = 0; }
    if (x + w > 240) w = 240 - x;
    if (y + h > 320) h = 320 - y;
    if (w <= 0 || h <= 0) return;
    int rows = MAXPX / w;
    while (h > 0) {
        int r = h < rows ? h : rows, n = w * r;
        u16 rect[4] = {(u16)x, (u16)y, (u16)w, (u16)r};
        for (int i = 0; i < n; i++) LCD_BUF[i] = c;
        svc7((int)rect, 0, 0, 0);
        svc7(n, w, 0, 10);
        svc7(0, 0, 0, 11);
        y += r; h -= r;
    }
}

static void number(int x, int y, int v)
{
    char d[6]; int n = 0;
    do { d[n++] = v % 10; v /= 10; } while (v && n < 6);
    fill(x, y, 6 * 16, 15, BLACK);
    for (int k = n - 1; k >= 0; k--, x += 16)
        for (int i = 0; i < 15; i++)
            if (font[(int)d[k]] & (0x4000 >> i)) fill(x + (i % 3) * 4, y + (i / 3) * 3, 4, 3, WHITE);
}

static void hud(void)
{
    number(10, 8, g.score);
    for (int i = 0; i < 5; i++) fill(226 - i * 12, 11, 8, 8, i < g.lives ? RGB(255, 59, 48) : BLACK);
}

static void brick(int r, int c)
{
    fill(BX0 + c * BPX, BY0 + r * BPY, BW, BH, g.brick[r][c] ? row_col[r] : BLACK);
}

static void bricks_in(int x, int y)   /* repaint bricks under an erased ball */
{
    for (int r = 0; r < ROWS; r++)
        for (int c = 0; c < COLS; c++) {
            int bx = BX0 + c * BPX, by = BY0 + r * BPY;
            if (g.brick[r][c] && x < bx + BW && x + BS > bx && y < by + BH && y + BS > by) brick(r, c);
        }
}

static void new_level(void)
{
    fill(0, TOP, 240, 320 - TOP, BLACK);
    for (int r = 0; r < ROWS; r++)
        for (int c = 0; c < COLS; c++) { g.brick[r][c] = 1; brick(r, c); }
    g.bricks = ROWS * COLS;
}

static void serve(void)
{
    g.run = 0;
    g.bx = g.px + PW / 2 - BS / 2; g.by = PY - BS;
    fill(g.bx, g.by, BS, BS, WHITE);
}

static void new_game(void)
{
    fill(0, 0, 240, 320, BLACK);
    fill(0, TOP - 2, 240, 1, GREY);
    g.lives = 3; g.score = 0; g.level = 0; g.px = 98;
    new_level();
    fill(g.px, PY, PW, PH, WHITE);
    hud();
    serve();
}

static int keys(void)   /* returns 1 when the player wants to leave */
{
    u32 m;
    while (svc15(4, (int)&m, 0, 25) == 0) {
        int key = (m >> 8) & 0xff, ev = m >> 16, down = ev & 0x3800;
        if (m & 0xff) continue;
        if (key == 4) g.left = down != 0;
        else if (key == 6) g.right = down != 0;
        else if ((key == 3 || key == 10) && (ev & 0x400)) return 1;
        else if (key == 5 && (ev & 0x2000)) {
            if (g.lives == 0) new_game();
            else if (!g.run) {
                g.vx = (g.seed & 1) ? 2 : -2; g.vy = -3 - (g.level > 2 ? 1 : g.level / 2); g.run = 1;
            } else g.run = 2;   /* pause */
        }
        if (key == 5 && g.run == 2 && (ev & 0x400)) { /* released after pausing: keep paused */ }
    }
    return 0;
}

static void step(void)
{
    int npx = g.px + (g.right - g.left) * 5;
    if (npx < 0) npx = 0;
    if (npx > 240 - PW) npx = 240 - PW;
    if (npx != g.px) {
        if (npx > g.px) fill(g.px, PY, npx - g.px, PH, BLACK), fill(g.px + PW, PY, npx - g.px, PH, WHITE);
        else fill(npx + PW, PY, g.px - npx, PH, BLACK), fill(npx, PY, g.px - npx, PH, WHITE);
        if (!g.run) { fill(g.bx, g.by, BS, BS, BLACK); g.px = npx; serve(); return; }
        g.px = npx;
    }
    if (g.run != 1) return;
    int ox = g.bx, oy = g.by;
    g.bx += g.vx; g.by += g.vy;
    if (g.bx < 0) { g.bx = 0; g.vx = -g.vx; }
    if (g.bx > 240 - BS) { g.bx = 240 - BS; g.vx = -g.vx; }
    if (g.by < TOP) { g.by = TOP; g.vy = -g.vy; }
    if (g.vy > 0 && g.by + BS >= PY && g.by + BS <= PY + PH + 3 && g.bx + BS > g.px && g.bx < g.px + PW) {
        int d = (g.bx + BS / 2) - (g.px + PW / 2);
        g.vy = -g.vy; g.by = PY - BS;
        g.vx = d / 5; if (g.vx == 0) g.vx = d < 0 ? -1 : 1;
        if (g.vx > 4) g.vx = 4;
        if (g.vx < -4) g.vx = -4;
    }
    int cx = g.bx + BS / 2, cy = g.by + BS / 2;
    if (cy >= BY0 && cx >= BX0) {
        int c = (cx - BX0) / BPX, r = (cy - BY0) / BPY;
        if (r < ROWS && c < COLS && g.brick[r][c] && (cx - BX0) % BPX < BW && (cy - BY0) % BPY < BH) {
            g.brick[r][c] = 0; brick(r, c);
            g.vy = -g.vy; g.score += (ROWS - r) * (g.level + 1);
            hud();
            if (--g.bricks == 0) { g.level++; new_level(); fill(g.px, PY, PW, PH, WHITE); serve(); return; }
        }
    }
    fill(ox, oy, BS, BS, BLACK);
    bricks_in(ox, oy);
    if (g.by >= 320) {
        g.lives--; hud();
        if (g.lives) serve();
        else g.run = 3;   /* game over: play restarts, back leaves */
        return;
    }
    fill(g.bx, g.by, BS, BS, WHITE);
}

__attribute__((section(".text.entry"))) int game_main(void)
{
    g.seed = svc15(0, 0, 0, 28);
    g.left = g.right = 0;
    svc7(0, 0, 0, 2);   /* portrait */
    new_game();
    for (;;) {
        if (keys()) break;
        g.seed = g.seed * 1103515245u + 12345u;
        step();
        svc15(2, 0, 0, 49); // 2 ticks: 1 was too fast on device
    }
    return 0x8006;   /* same result Steps' own screen exits with -> back to the menu */
}
