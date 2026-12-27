/* Games menu: bank 8 of the game app. prev/next = choose, play = start, back = leave.
 * Games live in other banks and are called through their tags; the kernel swaps banks in and out
 * (code runs at its tag address, so returning here reloads this bank). Menu state stays on the stack. */
#include "lib.h"

#ifndef CALL_BANK
#define CALL_BANK(tag) ((int (*)(void))(tag))()
#endif
#define TAG_BREAKOUT 0x18121001   /* type 48, bank 9, offset 0x1000, Thumb */
#define TAG_HIGHWAY  0x18141001   /* bank 10 */
#define CARD RGB(28, 28, 30)
#define SEL RGB(10, 132, 255)
#define GREY RGB(142, 142, 147)

static void icon_breakout(int x, int y)
{
    static const u16 col[3] = {RGB(255, 59, 48), RGB(255, 204, 0), RGB(52, 199, 89)};
    fill(x, y, 44, 44, BLACK);
    for (int r = 0; r < 3; r++)
        for (int k = 0; k < 4; k++) fill(x + 2 + k * 10, y + 4 + r * 7, 9, 5, col[r]);
    fill(x + 24, y + 28, 4, 4, WHITE);
    fill(x + 12, y + 37, 20, 3, WHITE);
}

static void icon_car(int x, int y)
{
    fill(x, y, 44, 44, RGB(58, 58, 60));
    fill(x + 21, y + 2, 2, 10, WHITE); fill(x + 21, y + 22, 2, 10, WHITE);
    fill(x + 8, y + 12, 12, 22, RGB(255, 59, 48)); fill(x + 10, y + 16, 8, 4, BLACK);
    fill(x + 26, y + 4, 12, 22, RGB(10, 132, 255)); fill(x + 28, y + 8, 8, 4, BLACK);
}

static void card(int i, int sel)
{
    int y = 96 + i * 86;
    u16 bg = sel ? SEL : CARD;
    fill(16, y, 208, 70, bg);
    if (i == 0) icon_breakout(28, y + 13); else icon_car(28, y + 13);
    text(86, y + 28, i == 0 ? "BREAKOUT" : "HIGHWAY", 2, WHITE, bg);
}

static void draw(int sel)
{
    fill(0, 0, 240, 320, BLACK);
    text(20, 40, "GAMES", 4, WHITE, BLACK);
    card(0, sel == 0); card(1, sel == 1);
    text_c(292, "PLAY = START", 1, GREY, BLACK);
}

__attribute__((section(".text.entry"))) int menu_main(void)
{
    int sel = 0;
    svc7(0, 0, 0, 2);
    draw(sel);
    for (;;) {
        int k;
        while ((k = key_event())) {
            int key = k >> 16, ev = k & 0xffff;
            if ((key == K_BACK || key == 10) && (ev & EV_UP)) return 0x8006;   /* Steps' own exit -> home */
            if ((key == K_PREV || key == K_NEXT) && (ev & EV_DOWN)) {
                card(sel, 0); sel ^= 1; card(sel, 1);
            }
            if (key == K_PLAY && (ev & EV_DOWN)) {
                CALL_BANK(sel == 0 ? TAG_BREAKOUT : TAG_HIGHWAY);
                while (key_event()) ;                  /* drop the back-key release that ended the game */
                draw(sel);
            }
        }
        sleep_tick();
    }
}
