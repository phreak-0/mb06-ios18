#!/usr/bin/env python3
"""iOS 18 dark-mode redesign of Music (Now Playing) and the shared list/Settings graphics.
Runs on top of theme/out/*.sty produced by retheme.py. Resource roles from agy's notes on the stock images."""
import os, struct, sys
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ios18
from ios18 import put, font, S

OUT = ios18.OUT
BLACK, CARD, CARD2, SEP, CHEV, GREY = (0, 0, 0), (28, 28, 30), (44, 44, 46), (56, 56, 58), (98, 98, 102), (142, 142, 147)
WHITE, BLUE = (255, 255, 255), (10, 132, 255)


def load_out(name):
    d = bytearray(open(os.path.join(OUT, name + '.sty'), 'rb').read())
    res = {}
    for k in range(struct.unpack_from('<I', d, 4)[0]):
        off, sz, wf, h = struct.unpack_from('<4I', d, 0x400 + k * 16)
        w = wf >> 16
        if wf & 0xffff == 2 and sz == w * h * 2: res[k] = (off, w, h)
    return d, res


def big(w, h, col=BLACK): return Image.new('RGB', (w * S, h * S), col)


def status_bar(d, res):
    """iOS status bar: bold white clock digits (both 8x13 sets + colons) and the rounded iOS battery."""
    OPAQUE = (4, 4, 4)                                   # near black; pure black is transparent
    f = font('Bold', 12 * S)
    for ids, colon in ((range(25, 35), 20), (range(107, 117), 79)):
        for ch, k in list(zip('0123456789', ids)) + [(':', colon)]:
            _, w, h = res[k]; im = big(w, h, OPAQUE); dr = ImageDraw.Draw(im)
            bb = dr.textbbox((0, 0), ch, font=f)
            dr.text(((w * S - (bb[2] - bb[0])) // 2 - bb[0], (h * S - (bb[3] - bb[1])) // 2 - bb[1]), ch, font=f, fill=WHITE)
            put(d, res, k, im.resize((w, h), Image.LANCZOS))
    for k in (142, 143, 146, 147, 148, 149, 150, 151, 152):   # app-mode icons at x=0: covered the hour digit
        off, w, h = res[k]; d[off:off + w * h * 2] = bytes(w * h * 2)   # 0x0000 = transparent, nothing drawn
    import numpy as np
    orig, ores = ios18.load('common')                    # read each battery's level/colour from the stock image
    for k in list(range(90, 101)) + list(range(157, 169)) + [429]:
        off, w, h = ores[k]
        px = np.frombuffer(bytes(orig[off:off + w * h * 2]), '<u2').reshape(h, w).astype(int)
        r, g, b = (px >> 11) * 255 // 31, ((px >> 5) & 63) * 255 // 63, (px & 31) * 255 // 31
        if ((r > 200) & (g > 150) & (b < 90)).sum() > 6: frac, col = 1.0, (52, 199, 89)     # yellow = charging
        elif ((r > 180) & (g < 90)).sum() > 6: frac, col = 0.15, (255, 59, 48)             # red = low
        else:
            inner = (r[3:h - 3, 3:w - 5] > 160)
            frac, col = max(0.08, inner.any(0).mean()), WHITE
        im = big(w, h, OPAQUE); dr = ImageDraw.Draw(im)
        bw = w - 3                                       # body; 2 px nub on the right
        dr.rounded_rectangle([0, 1 * S, bw * S - 1, (h - 1) * S - 1], radius=3 * S, outline=(120, 120, 124), width=S)
        dr.rounded_rectangle([2 * S, 3 * S, int((2 + (bw - 4) * frac) * S) - 1, (h - 3) * S - 1], radius=int(1.5 * S), fill=col)
        dr.rounded_rectangle([(bw + 1) * S, (h // 2 - 2) * S, (bw + 2) * S - 1, (h // 2 + 2) * S - 1], radius=S // 2, fill=(120, 120, 124))
        put(d, res, k, im.resize((w, h), Image.LANCZOS))


def chevron(dr, x, cy, col=CHEV):
    dr.line([(x * S, (cy - 5) * S), ((x + 5) * S, cy * S), (x * S, (cy + 5) * S)], fill=col, width=int(1.8 * S), joint='curve')


# ---------------- shared lists / Settings ----------------
ROW_H, ROWS, THUMB = 56, 5, 44          # Apple Music rows: 5 per page (35 + 5*56 = 315)
TITLE = 510                            # free common.sty slot: song-list title image
BROWSER_STYLE = 0x938cda               # first list style (icon from list data, icon x 3): the Music song list
SONG_ICONS = (80, 383)                   # row icons that become the album-art tile (383 = music-file list)
TILE = 80


def bigger_lists(d):
    """Listbox header word 0x062b = row height 43 | 6 rows per page (DRV_UI reads bytes +0x16/+0x17).
    Taller rows need bigger images: 434/435 and the song icons are re-pointed into the unused XML
    <ResDescriptor> text (shortcut: assumes the firmware never reads that XML)."""
    s = d.find(b'<ResDescriptor'); xml = [(s + 3) & ~3, d.find(b'</ResDescriptor>')]
    o434 = struct.unpack_from('<I', d, 0x400 + 434 * 16)[0]
    old = [o434, o434 + 3 * 20640]   # original 434 + 435 + 435's scroll copy (240x43 each), contiguous
    assert struct.unpack_from('<I', d, 0x400 + 435 * 16)[0] == o434 + 20640
    def place(k, im, dup=False, free=xml):
        w, h = im.size; px = bytearray()
        for r, g, b in im.convert('RGB').getdata():
            v = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
            px += struct.pack('<H', 0x0841 if v == 0 and (r or g or b) else v)
        o = free[0]; n = len(px) * (2 if dup else 1); assert o + n <= free[1], ('space full', k)
        d[o:o + n] = px * (n // len(px)); free[0] = (o + n + 3) & ~3
        struct.pack_into('<4I', d, 0x400 + k * 16, o, len(px), w << 16 | 2, h)
    for k, col, free in ((434, BLACK, xml), (435, (44, 44, 46), old)):
        im = Image.new('RGB', (240, ROW_H), col)
        ImageDraw.Draw(im).line([(THUMB + 14, ROW_H - 1), (240, ROW_H - 1)], fill=(56, 56, 58))
        place(k, im, dup=k == 435, free=free)   # DRV_UI scrolls the selected name over a copy stored right after 435
    place(TILE, art_placeholder(THUMB, THUMB))
    assert struct.unpack_from('<4I', d, 0x400 + TITLE * 16) == (0, 0, 0, 0)    # unused table slot
    t = Image.new('RGB', (120, 17), BLACK)                                    # "Songs" header, drawn by covers/cover.c
    ImageDraw.Draw(t).text((0, 13), 'Songs', font=font('Bold', 16), fill=WHITE, anchor='ls')
    place(TITLE, t)
    dy = (ROW_H - 43) // 2; hdr = rows = 0
    L, R = 0x937ef4, 0x93aa00
    for i in range(L, R - 10, 2):
        if struct.unpack_from('<H', d, i)[0] == 0x062b and struct.unpack_from('<H', d, i + 8)[0] == 0x93:
            struct.pack_into('<H', d, i, ROWS << 8 | ROW_H); hdr += 1
            p = struct.unpack_from('<I', d, i - 0x16)[0]          # this style's 28-byte entry starts 0x16 before its header word
            assert p >> 16 == 0x93, hex(i)
            for r in range(8):                                   # row records, 22 halfwords each
                j = p + 12 + r * 44
                if struct.unpack_from('<H', d, j)[0] != 0x80E9: break
                f = list(struct.unpack_from('<22H', d, j))
                thumb = f[1] & 0x7fff in SONG_ICONS or i + 0 == BROWSER_STYLE   # music file browser: data-icon style
                if thumb: f[3], f[4] = 6, f[8] + (ROW_H - THUMB) // 2       # art tile at the left
                else: f[4] += dy
                f[14] += dy                                                  # text y (f[11..12] meaning unknown: untouched)
                if thumb: f[13] = THUMB + 14; f[1] = f[2] = 0x8000 | TILE; f[19] |= 0x50   # icon mode: fixed
                struct.pack_into('<22H', d, j, *f); rows += 1
    assert hdr >= 12 and rows >= 60, (hdr, rows)


def build_common():
    d, res = load_out('common')
    for k, col in ((434, BLACK), (435, (44, 44, 46))):         # list rows: Apple Music plain list
        _, w, h = res[k]
        im = Image.new('RGB', (w, h), col); dr = ImageDraw.Draw(im)
        dr.line([(45, h - 1), (w, h - 1)], fill=(56, 56, 58))   # hairline separator under the text column
        put(d, res, k, im)
    # selected-row text colour 0xFE00 (orange) -> white, in every list style record
    old, new = struct.pack('<4H', 0xFFFF, 0xFE00, 0, 0)[:4], struct.pack('<H', 0xFFFF)
    n = 0
    for i in range(0x937ef4, 0x93aa00, 2):
        if d[i:i + 4] == old and struct.unpack_from('<H', d, i + 4)[0] in (1280, 1360):
            d[i + 2:i + 4] = new; n += 1
    assert n > 50, n
    bigger_lists(d)
    for k in (211, 212, 213, 214, 215, 216, 218, 248, 249, 350, 351, 352, 353, 354, 355):
        if k in res:
            _, w, h = res[k]; put(d, res, k, Image.new('RGB', (w, h), BLACK))
    if 233 in res:
        _, w, h = res[233]; put(d, res, 233, Image.new('RGB', (w, h), BLACK))
    # "Welcome" card shown at power-on -> "iPod" on black
    _, w, h = res[195]; im = big(w, h); dr = ImageDraw.Draw(im); f = font('Bold', 34 * S)
    bb = dr.textbbox((0, 0), 'iPod', font=f)
    dr.text(((w * S - bb[2] - bb[0]) // 2, (h * S - bb[3] - bb[1]) // 2), 'iPod', font=f, fill=(245, 245, 247))
    put(d, res, 195, im.resize((w, h), Image.LANCZOS))
    # Always-on clock (seven-segment set 34x58): iOS lock-screen numerals, white on black
    glyphs = {336 + i: str(i) for i in range(10)}; glyphs.update({348: ':', 346: 'AM', 349: 'PM'})
    glyphs.update({48 + i: str(i) for i in range(10)}); glyphs.update({58: ' ', 59: '/'})   # date digits 11x19
    glyphs.update({129 + i: str(i) for i in range(10)}); glyphs[139] = ':'   # idle clock 22x35 (time only)
    glyphs.update({118 + i: str(i) for i in range(10)}); glyphs[128] = '/'   # screensaver date 14x20
    for k, ch in glyphs.items():
        _, w, h = res[k]
        im = big(w, h); dr = ImageDraw.Draw(im)
        if ch == ' ': put(d, res, k, im.resize((w, h))); continue
        px = (h - 4) * S if len(ch) == 1 else (h - 3) * S
        while True:   # largest bold size that fits the cell
            f = font('Bold', px); bb = dr.textbbox((0, 0), ch, font=f)
            if bb[2] - bb[0] <= (w - 2) * S and bb[3] - bb[1] <= (h - 4) * S: break
            px -= S
        dr.text(((w * S - bb[2] - bb[0]) // 2, (h * S - bb[3] - bb[1]) // 2), ch, font=f, fill=(255, 255, 255))
        put(d, res, k, im.resize((w, h), Image.LANCZOS))
    # Screensaver (common layout group 4): iOS lock-screen order, date on top, big time under it
    for old, new in (((65, 204, 110, 20), (65, 46, 110, 20)),           # date
                     ((32, 103, 170, 58), (35, 68, 170, 58)),           # time 24h
                     ((32, 103, 33115), (35, 68, 33115)),               # its strip (image 347)
                     ((10, 103, 210, 58), (15, 68, 210, 58)),           # time 12h
                     ((23, 103, 33115), (28, 68, 33115))):
        a, b = struct.pack('<%dH' % len(old), *old), struct.pack('<%dH' % len(new), *new)
        i = d.find(a, 0x937ef4, 0x93aa00); assert i > 0 and d.find(a, i + 2, 0x93aa00) < 0, old
        d[i:i + len(a)] = b
    open(os.path.join(OUT, 'common.sty'), 'wb').write(d)


# ---------------- Music / Now Playing ----------------
def glyph_prev(dr, cx, cy, s):
    dr.polygon([(cx, cy - s), (cx, cy + s), (cx - 1.4 * s, cy)], fill=WHITE)
    dr.polygon([(cx + 1.4 * s, cy - s), (cx + 1.4 * s, cy + s), (cx, cy)], fill=WHITE)


def glyph_next(dr, cx, cy, s):
    dr.polygon([(cx, cy - s), (cx, cy + s), (cx + 1.4 * s, cy)], fill=WHITE)
    dr.polygon([(cx - 1.4 * s, cy - s), (cx - 1.4 * s, cy + s), (cx, cy)], fill=WHITE)


def glyph_pause(dr, cx, cy, s):
    dr.rounded_rectangle([cx - 0.9 * s, cy - 1.2 * s, cx - 0.25 * s, cy + 1.2 * s], radius=0.15 * s, fill=WHITE)
    dr.rounded_rectangle([cx + 0.25 * s, cy - 1.2 * s, cx + 0.9 * s, cy + 1.2 * s], radius=0.15 * s, fill=WHITE)


def speaker(dr, x, cy, s, waves):
    dr.rectangle([x, cy - 0.35 * s, x + 0.4 * s, cy + 0.35 * s], fill=GREY)
    dr.polygon([(x + 0.4 * s, cy - 0.35 * s), (x + 0.9 * s, cy - 0.8 * s), (x + 0.9 * s, cy + 0.8 * s), (x + 0.4 * s, cy + 0.35 * s)], fill=GREY)
    for i in range(waves):
        r = (0.5 + 0.35 * i) * s
        dr.arc([x + 0.9 * s - r, cy - r, x + 0.9 * s + r, cy + r], -45, 45, fill=GREY, width=max(2, int(0.12 * s)))


# Apple Music (iOS 18) Now Playing geometry, 240x320. Firmware-drawn pieces are placed via the layout table.
ART_Y, TITLE_Y, BAR_Y, TIME_Y, CTRL_CY = 48, 222, 250, 258, 293
BAR_X = (240 - 172) // 2                 # progress track #81 is 172 px wide


def now_playing_bg():
    W, H = 240 * S, 320 * S
    im = Image.new('RGBA', (W, H), (0, 0, 0))
    dr = ImageDraw.Draw(im)
    glyph_prev(dr, 64 * S, CTRL_CY * S, 7 * S)       # big white transport glyphs, no circles (Apple Music)
    glyph_next(dr, 176 * S, CTRL_CY * S, 7 * S)
    dr.rounded_rectangle([BAR_X * S, (BAR_Y + 1) * S, (BAR_X + 172) * S, (BAR_Y + 5) * S], radius=2 * S, fill=(72, 72, 76))  # slider track
    return im.convert('RGB').resize((240, 320), Image.LANCZOS)


def art_placeholder(w, h):
    """Apple Music 'no artwork' tile: grey gradient square, rounded corners, grey music note."""
    W, H = w * S, h * S
    im = Image.new('RGB', (W, H), (0, 0, 0)); dr = ImageDraw.Draw(im)
    n = min(w, h) * S
    ox, oy = (W - n) // 2, (H - n) // 2
    grad = Image.new('RGB', (1, n))
    for y in range(n):
        t = y / n; c = int(74 - 30 * t); grad.putpixel((0, y), (c, c, c + 3))
    mask = Image.new('L', (n, n), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, n - 1, n - 1], radius=10 * S, fill=255)
    im.paste(grad.resize((n, n)), (ox, oy), mask)
    u = n / 100; x0, y0, col = ox + 20 * u, oy + 28 * u, (140, 140, 146)
    dr.rectangle([x0 + 22 * u, y0, x0 + 27 * u, y0 + 42 * u], fill=col)
    dr.rectangle([x0 + 50 * u, y0 - 6 * u, x0 + 55 * u, y0 + 36 * u], fill=col)
    dr.polygon([(x0 + 22 * u, y0), (x0 + 55 * u, y0 - 8 * u), (x0 + 55 * u, y0 + 2 * u), (x0 + 22 * u, y0 + 10 * u)], fill=col)
    dr.ellipse([x0 + 6 * u, y0 + 34 * u, x0 + 27 * u, y0 + 50 * u], fill=col)
    dr.ellipse([x0 + 34 * u, y0 + 28 * u, x0 + 55 * u, y0 + 44 * u], fill=col)
    return im.resize((w, h), Image.LANCZOS)


def play_icon(w, h, pause):
    """Live play/pause: big white glyph on the background colour (Apple Music has no circle)."""
    im = big(w, h, (0, 0, 0)); dr = ImageDraw.Draw(im)
    cx, cy, s = w * S / 2, h * S / 2, 10 * S
    if pause: glyph_pause(dr, cx, cy, s)
    else: dr.polygon([(cx - 0.75 * s, cy - 1.15 * s), (cx - 0.75 * s, cy + 1.15 * s), (cx + 1.15 * s, cy)], fill=WHITE)
    return im.resize((w, h), Image.LANCZOS)


def digit_sets(d, res):
    """Agy wiped the time-digit sprites (all 0x0000). Redraw them: white glyph on transparent black."""
    import numpy as np
    from collections import defaultdict
    groups = defaultdict(list)
    for k, (off, w, h) in res.items():
        if (w, h) in ((9, 18), (9, 12), (6, 8)):
            px = np.frombuffer(bytes(d[off:off + w * h * 2]), '<u2')
            if not px.any(): groups[(w, h)].append(k)
    order = {}
    for (w, h), ks in groups.items():
        ks = sorted(ks)
        if (w, h) == (9, 12):
            for i, k in enumerate(range(53, 64)): order[k] = '0123456789:'[i]
            for i, k in enumerate(range(65, 76)): order[k] = '0123456789:'[i]
            order[9] = '/'; order[92] = '/'
        else:
            for i, k in enumerate(ks): order[k] = '0123456789:/-'[i % 13]
    for (w, h), ks in groups.items():
        f = font('Medium', int(h * 1.25) * S)
        for k in ks:
            ch = order.get(k, ' ')
            im = Image.new('L', (w * S, h * S), 0); dr = ImageDraw.Draw(im)
            bb = dr.textbbox((0, 0), ch, font=f)
            dr.text(((w * S - (bb[2] - bb[0])) // 2 - bb[0], (h * S - (bb[3] - bb[1])) // 2 - bb[1]), ch, font=f, fill=255)
            a = np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.uint16)
            v = ((a >> 3) << 11) | ((a >> 2) << 5) | (a >> 3)
            off = res[k][0]
            d[off:off + w * h * 2] = v.astype('<u2').tobytes()
    return {s: sorted(v) for s, v in groups.items()}


def patch_music_layout(d):
    """Move Now Playing elements (records found after the XML descriptor in MUSIC.STY)."""
    base = d.find(b'</ResDescriptor>')
    def sub(old, new, count=None):
        o, oldb, newb, n = base, struct.pack('<%dH' % len(old), *old), struct.pack('<%dH' % len(new), *new), 0
        while True:
            o = d.find(oldb, o)
            if o < 0 or (count and n >= count): break
            if o % 2 == 0:
                d[o:o + len(newb)] = newb; n += 1
            o += 2
        return n
    n = sub((40, 75, 257, 1), (38, ART_Y, 257, 1))                     # album art picture records
    n += sub((40, 75, 164, 172, 40, 75), (38, ART_Y, 164, 172, 38, ART_Y)) # art area
    n += sub((40, 135, 164, 112, 40, 75), (38, ART_Y + 60, 164, 112, 38, ART_Y))
    n += sub((46, 258, 190, 24, 46, 258), (25, TITLE_Y, 190, 24, 25, TITLE_Y))  # title, centred box
    n += sub((25, 258, 1025, 27, 94), (25, TITLE_Y, 1025, 27, 94))     # (blank) symbol record of the title
    n += sub((63, 295, 150, 12), (45, TIME_Y, 150, 12))                # elapsed/total time, centred box
    n += sub((63, 295, 6, 0), (45, TIME_Y, 6, 0))
    n += sub((81, 67, 279, 50), (81, BAR_X, BAR_Y, 50))                # progress track, centred under the title
    n += sub((0, 438, 279, 67, 457, 172), (0, 438, BAR_Y, BAR_X, 457, 172))
    n += sub((25, 288, 1025, 76, 77), (108, CTRL_CY - 13, 1025, 76, 77))  # live play/pause, centre
    n += sub((25, 288, 769, 36, 37), (108, CTRL_CY - 13, 769, 36, 37))  # (blank) alt state of that button
    n += sub((90, 53, 1025, 34, 33), (60, ART_Y + 60, 1025, 34, 33))   # mode icons: hidden under the artwork
    n += sub((186, 53, 513, 90, 91), (100, ART_Y + 60, 513, 90, 91))
    n += sub((40, 53, 512, 25, 26), (4, 300, 512, 25, 26))            # drawn after art -> bottom corners
    n += sub((140, 53, 2049, 15, 17), (208, 300, 2049, 15, 17))
    # colour fields 18854/18918/26899 stay stock: zeroing them made the time digits disappear on the device
    print('layout records moved:', n)


def build_music():
    d, res = load_out('music')
    bg = now_playing_bg()
    for k in (42, 43, 44):
        if k in res: put(d, res, k, bg)
    for k in (0, 1, 89):
        if k in res:
            _, w, h = res[k]; put(d, res, k, art_placeholder(w, h))
    for k in (2, 6, 28, 29, 95):                          # text strips behind title/artist/album -> transparent
        if k in res:
            off, w, h = res[k]; d[off:off + w * h * 2] = bytes(w * h * 2)
    track, fill = (88, 88, 92), (245, 245, 247)
    for k, col in ((79, fill), (80, track), (50, fill), (81, track), (83, track), (84, fill), (52, track), (113, fill), (114, fill), (115, track), (116, fill)):
        if k in res:
            _, w, h = res[k]
            im = big(w, h); ImageDraw.Draw(im).rounded_rectangle([0, 0, w * S - 1, h * S - 1], radius=min(w, h) * S // 2, fill=col)
            put(d, res, k, im.resize((w, h), Image.LANCZOS))
    if 82 in res:
        _, w, h = res[82]
        im = big(w, h); ImageDraw.Draw(im).ellipse([0, 0, w * S - 1, h * S - 1], fill=WHITE)
        put(d, res, 82, im.resize((w, h), Image.LANCZOS))
    for k, pause in ((76, False), (77, True)):
        if k in res:
            _, w, h = res[k]; put(d, res, k, play_icon(w, h, pause))
    print('digits redrawn', digit_sets(d, res))
    for k, (off, w, h) in res.items():
        if (w, h) in ((12, 16), (14, 16), (15, 16)): d[off:off + w * h * 2] = bytes(w * h * 2)
    import numpy as np                                  # status/mode icons: old coloured background -> black
    skip = {50, 52, 79, 80, 81, 82, 83, 84, 113, 114, 115, 116, 76, 77}
    for k, (off, w, h) in res.items():
        if k in skip or w > 34 or h > 27 or (w, h) in ((9, 18), (9, 12), (6, 8)): continue
        px = np.frombuffer(bytes(d[off:off + w * h * 2]), '<u2').copy()
        if not px.any(): continue
        r = ((px >> 11) & 31) * 255 // 31; g = ((px >> 5) & 63) * 255 // 63; b = (px & 31) * 255 // 31
        mx = np.maximum(np.maximum(r, g), b); mn = np.minimum(np.minimum(r, g), b)
        dark = (mx < 110) & ((mx - mn) < 40) & (px != 0)     # dark, colourless shading -> black
        px[dark] = 0x0000
        d[off:off + w * h * 2] = px.astype('<u2').tobytes()
    patch_music_layout(d)
    open(os.path.join(OUT, 'music.sty'), 'wb').write(d)
    td, tres = load_out('tools')                     # clock / screensaver backdrops -> always-on black
    cd, cres = load_out('common')
    for k in (153, 154, 155, 156, 436):
        if k in cres:
            _, w, h = cres[k]; put(cd, cres, k, Image.new('RGB', (w, h), (1, 1, 1)))
    for k in [78, 79] + list(range(95, 118)) + [145, 152]:   # status bar icons: grey 0x4a49 box -> black
        off, w, h = cres[k]
        px = np.frombuffer(bytes(cd[off:off + w * h * 2]), '<u2')
        v = ((px.astype(int) >> 5) & 63) * 255 // 63                    # grey/white icons: green channel = brightness
        a = np.clip((v - 74) * 255 // (255 - 74), 0, 255)    # unblend the grey background
        new = ((a * 31 // 255) << 11) | ((a * 63 // 255) << 5) | (a * 31 // 255)
        new[new == 0] = 0x0020                               # opaque black (0x0000 is transparent)
        cd[off:off + w * h * 2] = new.astype('<u2').tobytes()
    status_bar(cd, cres)
    open(os.path.join(OUT, 'common.sty'), 'wb').write(cd)
    for k in (71, 100):
        if k in tres:
            _, w, h = tres[k]; put(td, tres, k, Image.new('RGB', (w, h), BLACK))
    open(os.path.join(OUT, 'tools.sty'), 'wb').write(td)
    bg.save(os.path.join(OUT, 'preview_nowplaying.png'))


def fix_home_highlight():
    d = bytearray(open(os.path.join(OUT, 'mainmenu.sty'), 'rb').read())
    _, res = ios18.load('mainmenu')
    for key, base in ios18.TRIPLE.items():
        im = ios18.icon(key, 57).resize((57 * S, 57 * S), Image.LANCZOS)
        ImageDraw.Draw(im).rounded_rectangle([1, 1, 57 * S - 2, 57 * S - 2], radius=13 * S, outline=WHITE, width=int(2.2 * S))
        put(d, res, base + 1, im.resize((57, 57), Image.LANCZOS))
    open(os.path.join(OUT, 'mainmenu.sty'), 'wb').write(d)


def unify_black():
    """Backgrounds recoloured to 0x0841 sit next to firmware fills of 0x0000 -> visible black boxes.
    Make every image that is mostly 0x0841 pure black (icon detail with a little 0x0841 is left alone)."""
    import glob, numpy as np
    for p in glob.glob(os.path.join(OUT, '*.sty')):
        d = bytearray(open(p, 'rb').read()); n = 0
        for k in range(struct.unpack_from('<I', d, 4)[0]):
            off, sz, wf, h = struct.unpack_from('<4I', d, 0x400 + k * 16)
            if wf & 0xffff != 2 or sz != (wf >> 16) * h * 2 or sz == 0: continue
            a = np.frombuffer(bytes(d[off:off + sz]), '<u2').copy()
            if (a == 0x0841).mean() > 0.3:
                a[a == 0x0841] = 0; d[off:off + sz] = a.tobytes(); n += 1
        if n: open(p, 'wb').write(d); print('black', os.path.basename(p), n)


if __name__ == '__main__':
    build_common(); build_music(); unify_black(); print('apps ok')
