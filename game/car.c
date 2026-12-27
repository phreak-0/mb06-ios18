/* Highway: classic top-down lane-dodging car game. Bank 10 of the game app.
 * prev/next = change lane, play = start/restart, back = return to the games menu. */
#define DIGITS_ONLY
#include "lib.h"

#define ROAD RGB(58, 58, 60)
#define GRASS RGB(28, 92, 44)
#define LINE RGB(235, 235, 240)
#define TOP 24              /* HUD above */
#define RX 40               /* road 40..199 */
#define RW 160
#define CW 26
#define CH 42
#define PY 266
#define NE 3

static const int lane_x[3] = {53, 107, 160};   /* car x per lane (lane centres 66/120/173) */
static const u16 car_col[4] = {RGB(10, 132, 255), RGB(255, 204, 0), RGB(191, 90, 242), RGB(255, 255, 255)};

static struct {
    int lane, score, speed, frames, off, over, best;
    int ey[NE], el[NE], ec[NE];   /* enemy y (top), lane, colour; ey < -100 = inactive */
    u32 seed;
} c;

static u32 rnd(void) { c.seed = c.seed * 1103515245u + 12345u; return c.seed >> 16; }

static void car(int x, int y, u16 body)
{
    fill(x, y, CW, CH, body);
    fill(x + 4, y + 9, CW - 8, 8, RGB(20, 20, 24));      /* windscreen */
    fill(x + 4, y + 29, CW - 8, 6, RGB(20, 20, 24));     /* rear window */
    fill(x, y + 5, 3, 9, BLACK); fill(x + CW - 3, y + 5, 3, 9, BLACK);       /* wheels */
    fill(x, y + 28, 3, 9, BLACK); fill(x + CW - 3, y + 28, 3, 9, BLACK);
}

static void divider(int x)   /* scrolling dashed lane line, drawn in one pass (no flicker) */
{
    int y = TOP, h = 320 - TOP, rows = MAXPX / 4;
    while (h > 0) {
        int r = h < rows ? h : rows;
        for (int i = 0; i < r; i++) {
            u16 col = ((y + i - c.off + 400) % 40) < 22 ? LINE : ROAD;
            for (int k = 0; k < 4; k++) LCD_BUF[i * 4 + k] = col;
        }
        flush(x, y, 4, r);
        y += r; h -= r;
    }
}

static void hud(void)
{
    char b[8];
    number_str(b, c.score);
    fill(0, 0, 240, TOP, BLACK);
    text(8, 6, b, 2, WHITE, BLACK);
    if (c.best) { number_str(b, c.best); text(232 - text_w(b, 2), 6, b, 2, RGB(142, 142, 147), BLACK); }
}

static void start(void)
{
    c.lane = 1; c.score = 0; c.speed = 2; c.frames = 0; c.over = 0;
    for (int i = 0; i < NE; i++) c.ey[i] = -1000;
    fill(0, TOP, RX, 320 - TOP, GRASS);
    fill(RX + RW, TOP, 240 - RX - RW, 320 - TOP, GRASS);
    fill(RX, TOP, RW, 320 - TOP, ROAD);
    fill(RX - 3, TOP, 3, 320 - TOP, LINE); fill(RX + RW, TOP, 3, 320 - TOP, LINE);
    hud();
    car(lane_x[c.lane], PY, RGB(255, 59, 48));
}

static void spawn(void)
{
    int lowest = 1000;
    for (int i = 0; i < NE; i++) if (c.ey[i] > -100 && c.ey[i] < lowest) lowest = c.ey[i];
    if (lowest < TOP + 70) return;                 /* keep a gap so there is always a way through */
    for (int i = 0; i < NE; i++)
        if (c.ey[i] <= -100) {
            c.ey[i] = TOP - CH; c.el[i] = rnd() % 3; c.ec[i] = rnd() % 4;
            for (int j = 0; j < NE; j++)               /* never block all three lanes at once */
                if (j != i && c.ey[j] > -100 && c.ey[j] < TOP + 10 && c.el[j] == c.el[i]) c.el[i] = (c.el[i] + 1) % 3;
            return;
        }
}

static void step(void)
{
    c.frames++;
    c.off = (c.off + c.speed) % 40;
    divider(RX + 51); divider(RX + 105);
    if (c.frames % 300 == 0 && c.speed < 6) c.speed++;
    if (rnd() % 100 < 4 + c.speed) spawn();
    for (int i = 0; i < NE; i++) {
        if (c.ey[i] <= -100) continue;
        int x = lane_x[c.el[i]], oy = c.ey[i];
        c.ey[i] += c.speed;
        int top = oy < TOP ? TOP : oy;                 /* erase the strip the car left */
        if (c.ey[i] > top) fill(x, top, CW, c.ey[i] - top, ROAD);
        if (c.ey[i] >= 320) { c.ey[i] = -1000; c.score += 10; hud(); continue; }
        int y = c.ey[i], cy = y < TOP ? TOP : y;     /* clip at the HUD */
        if (cy < y + CH) {
            if (y >= TOP) car(x, y, car_col[c.ec[i]]);
            else fill(x, cy, CW, y + CH - cy, car_col[c.ec[i]]);
        }
        if (c.el[i] == c.lane && y + CH > PY + 4 && y < PY + CH - 4) c.over = 1;
    }
    if (c.over) {
        car(lane_x[c.lane], PY, RGB(120, 20, 16));
        if (c.score > c.best) c.best = c.score;
        hud();
    }
}

__attribute__((section(".text.entry"))) int car_main(void)
{
    c.seed = now() | 1; c.off = 0; c.best = 0;
    svc7(0, 0, 0, 2);
    start();
    int running = 0;
    for (;;) {
        int k;
        while ((k = key_event())) {
            int key = k >> 16, ev = k & 0xffff;
            if ((key == K_BACK || key == 10) && (ev & EV_UP)) return 0;
            if (key == K_PLAY && (ev & EV_DOWN)) { if (c.over) { start(); running = 0; } else running = 1; }
            if (running && !c.over && (ev & EV_DOWN) && (key == K_PREV || key == K_NEXT)) {
                int nl = c.lane + (key == K_NEXT ? 1 : -1);
                if (nl >= 0 && nl < 3) {
                    fill(lane_x[c.lane], PY, CW, CH, ROAD);
                    c.lane = nl;
                    car(lane_x[c.lane], PY, RGB(255, 59, 48));
                }
            }
        }
        if (running && !c.over) {
            step();
            if (!c.over) car(lane_x[c.lane], PY, RGB(255, 59, 48));   /* enemies may have drawn over us */
        }
        svc15(2, 0, 0, 49);
    }
}
