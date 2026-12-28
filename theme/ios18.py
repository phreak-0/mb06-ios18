#!/usr/bin/env python3
"""iOS 18-style theme generator for the MB06 (ATJ2157) player. Writes theme/out/*.sty and previews."""
import math, os, struct
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, OUT = os.path.join(HERE, 'sty'), os.path.join(HERE, 'out')
os.makedirs(OUT, exist_ok=True)
FONT = '/usr/share/fonts/noto/NotoSans-%s.ttf'
BG = (0, 0, 0)            # iOS dark-mode black; one flat colour so overlays never mismatch
S = 4                     # supersampling


def font(w, px): return ImageFont.truetype(FONT % w, px)


def load(name):
    d = bytearray(open(os.path.join(SRC, name + '.sty'), 'rb').read())
    res = {}
    for k in range(struct.unpack_from('<I', d, 4)[0]):
        off, sz, wf, h = struct.unpack_from('<4I', d, 0x400 + k * 16)
        w = wf >> 16
        if wf & 0xffff == 2 and sz == w * h * 2: res[k] = (off, w, h)
    return d, res


def put(d, res, k, im):
    off, w, h = res[k]
    im = im.convert('RGB').resize((w, h), Image.LANCZOS) if im.size != (w, h) else im.convert('RGB')
    px = bytearray()
    for r, g, b in im.getdata():
        v = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
        if v == 0 and (r or g or b): v = 0x0841   # keep pure black reserved for "true black"
        px += struct.pack('<H', v)
    d[off:off + w * h * 2] = px


def grad(w, h, top, bot):
    im = Image.new('RGB', (w, h))
    dr = ImageDraw.Draw(im)
    for y in range(h):
        t = y / max(1, h - 1)
        dr.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bot)))
    return im


def squircle_mask(n):
    m = Image.new('L', (n, n), 0)
    pts, r = [], n / 2
    for i in range(720):
        a = 2 * math.pi * i / 720
        c, s = math.cos(a), math.sin(a)
        pts.append((r + r * math.copysign(abs(c) ** (2 / 5), c), r + r * math.copysign(abs(s) ** (2 / 5), s)))
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m


# ---------- glyphs (drawn on a 4x canvas, white unless noted) ----------
def g_music(d, n):
    w = n // 18
    d.rectangle([n*.40, n*.24, n*.40+w*1.3, n*.66], fill='white')
    d.rectangle([n*.66, n*.18, n*.66+w*1.3, n*.60], fill='white')
    d.polygon([(n*.40, n*.24), (n*.66+w*1.3, n*.18), (n*.66+w*1.3, n*.29), (n*.40, n*.35)], fill='white')
    d.ellipse([n*.25, n*.58, n*.44, n*.74], fill='white')
    d.ellipse([n*.51, n*.52, n*.70, n*.68], fill='white')

def g_memos(d, n):
    hs = [.10, .22, .38, .26, .48, .30, .18, .40, .24, .12, .06]
    bw = n * .045
    for i, h in enumerate(hs):
        x = n*.22 + i * n*.053
        d.rounded_rectangle([x, n/2 - n*h/2, x + bw, n/2 + n*h/2], radius=bw/2, fill=(255, 59, 48) if i == 5 else 'white')

def g_photos(d, n):
    cols = [(255,204,0),(255,149,0),(255,59,48),(255,45,85),(175,82,222),(88,86,214),(0,122,255),(52,199,89)]
    c = n / 2
    for i, col in enumerate(cols):
        a = math.radians(i * 45)
        ex, ey = c + math.cos(a) * n*.15, c + math.sin(a) * n*.15
        petal = Image.new('RGBA', (n, n), (0, 0, 0, 0))
        ImageDraw.Draw(petal).ellipse([ex - n*.13, ey - n*.20, ex + n*.13, ey + n*.20], fill=col + (190,))
        petal = petal.rotate(-i * 45 + 90, center=(ex, ey))
        d._image.alpha_composite(petal) if d._image.mode == 'RGBA' else d._image.paste(petal, (0, 0), petal)

def g_tv(d, n):
    d.rounded_rectangle([n*.20, n*.28, n*.80, n*.66], radius=n*.05, outline='white', width=int(n*.045))
    d.rectangle([n*.40, n*.70, n*.60, n*.73], fill='white')
    d.polygon([(n*.45, n*.38), (n*.45, n*.56), (n*.60, n*.47)], fill='white')

def g_books(d, n):
    d.polygon([(n*.50, n*.32), (n*.22, n*.26), (n*.22, n*.70), (n*.50, n*.76)], fill='white')
    d.polygon([(n*.50, n*.32), (n*.78, n*.26), (n*.78, n*.70), (n*.50, n*.76)], fill=(255, 238, 220))
    d.line([(n*.50, n*.32), (n*.50, n*.76)], fill=(255, 149, 0), width=int(n*.02))

def g_radio(d, n):
    c = n / 2
    for r, wdt in ((n*.33, .045), (n*.22, .045)):
        d.arc([c-r, c-r*1.0-n*.04, c+r, c+r-n*.04], 200, 340, fill='white', width=int(n*wdt))
    d.ellipse([c-n*.07, c-n*.11, c+n*.07, c+n*.03], fill='white')
    d.polygon([(c-n*.05, c), (c+n*.05, c), (c+n*.09, n*.78), (c-n*.09, n*.78)], fill='white')

def g_bt(d, n):
    w = int(n * .055)
    p = [(n*.36, n*.34), (n*.64, n*.62), (n*.50, n*.76), (n*.50, n*.24), (n*.64, n*.38), (n*.36, n*.66)]
    d.line(p, fill='white', width=w, joint='curve')

def g_files(d, n):
    d.rounded_rectangle([n*.20, n*.30, n*.48, n*.42], radius=n*.04, fill=(10, 132, 255))
    d.rounded_rectangle([n*.20, n*.36, n*.80, n*.74], radius=n*.06, fill=(10, 132, 255))
    d.rounded_rectangle([n*.20, n*.42, n*.80, n*.74], radius=n*.06, fill=(64, 160, 255))

def g_settings(d, n):
    c, R, r = n / 2, n * .33, n * .25
    pts = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        rr = R if (i // 2) % 2 == 0 else r
        pts.append((c + rr * math.cos(a), c + rr * math.sin(a)))
    d.polygon(pts, fill=(235, 235, 240))
    d.ellipse([c - n*.17, c - n*.17, c + n*.17, c + n*.17], fill=(90, 90, 96))
    d.ellipse([c - n*.08, c - n*.08, c + n*.08, c + n*.08], fill=(235, 235, 240))

def g_game(d, n):
    """Breakout: three rows of bricks, ball, paddle."""
    cols = [(255, 59, 48), (255, 204, 0), (255, 255, 255)]
    bw, bh, gap = n * .13, n * .07, n * .025
    x0 = (n - (4 * bw + 3 * gap)) / 2
    for r, col in enumerate(cols):
        for c in range(4):
            x, y = x0 + c * (bw + gap), n * .22 + r * (bh + gap)
            d.rounded_rectangle([x, y, x + bw, y + bh], radius=n * .015, fill=col)
    d.ellipse([n * .55, n * .52, n * .63, n * .60], fill='white')
    d.rounded_rectangle([n * .33, n * .70, n * .67, n * .76], radius=n * .03, fill='white')

APPS = {  # key: (top colour, bottom colour, glyph, label)
    'music':    ((252, 92, 125), (250, 35, 59), g_music, 'Music'),
    'memos':    ((40, 40, 44), (12, 12, 14), g_memos, 'Voice Memos'),
    'photos':   ((255, 255, 255), (236, 236, 240), g_photos, 'Photos'),
    'tv':       ((44, 44, 48), (10, 10, 12), g_tv, 'TV'),
    'books':    ((255, 159, 10), (255, 120, 0), g_books, 'Books'),
    'radio':    ((191, 90, 242), (135, 50, 200), g_radio, 'Radio'),
    'bt':       ((10, 132, 255), (0, 90, 220), g_bt, 'Bluetooth'),
    'files':    ((255, 255, 255), (230, 236, 245), g_files, 'Files'),
    'settings': ((142, 142, 147), (99, 99, 104), g_settings, 'Settings'),
    'game':     ((48, 209, 88), (20, 150, 60), g_game, 'Game'),
}


def icon(key, size, dim=False):
    top, bot, glyph, _ = APPS[key]
    n = size * S
    tile = grad(n, n, top, bot).convert('RGBA')
    glyph(ImageDraw.Draw(tile), n)
    if dim:
        tile = Image.blend(tile, Image.new('RGBA', tile.size, (0, 0, 0, 255)), 0.18)
    canvas = Image.new('RGBA', (n, n), BG + (255,))
    canvas.paste(tile, (0, 0), squircle_mask(n))
    return canvas.resize((size, size), Image.LANCZOS).convert('RGB')


def launch(key):
    im = Image.new('RGB', (240 * S, 288 * S), BG)
    im.paste(icon(key, 88).resize((88 * S, 88 * S), Image.LANCZOS), (76 * S, 82 * S))
    f = font('Medium', 15 * S); dr = ImageDraw.Draw(im); t = APPS[key][3]
    bb = dr.textbbox((0, 0), t, font=f)
    dr.text(((240 * S - (bb[2] - bb[0])) // 2 - bb[0], 184 * S), t, font=f, fill=(245, 245, 247))
    return im.resize((240, 288), Image.LANCZOS)


def small(key):
    """45px icon centred in a 57px black tile: the 57px highlight always covers it even if offset."""
    im = Image.new('RGB', (57, 57), BG)
    im.paste(icon(key, 51), (3, 3))
    return im


def selected(key):
    im = Image.new('RGB', (57 * S, 57 * S), BG)
    im.paste(icon(key, 51).resize((51 * S, 51 * S), Image.LANCZOS), (3 * S, 3 * S))
    ImageDraw.Draw(im).rounded_rectangle([S, S, 56 * S, 56 * S], radius=14 * S, outline=(255, 255, 255), width=int(2 * S))
    return im.resize((57, 57), Image.LANCZOS)

def build_logo():
    for name in ('logo', 'end'):
        d, res = load(name)
        f = font('Bold', 44 * S)
        im = Image.new('RGB', (240 * S, 320 * S), BG)
        dr = ImageDraw.Draw(im)
        t = 'iPod' if name == 'logo' else ''
        if t:
            bb = dr.textbbox((0, 0), t, font=f)
            dr.text(((240 * S - (bb[2] - bb[0])) // 2 - bb[0], (320 * S - (bb[3] - bb[1])) // 2 - bb[1]), t, font=f, fill=(245, 245, 247))
        frame = im.resize((240, 320), Image.LANCZOS)
        for k in res: put(d, res, k, frame)          # identical frames: no animation
        open(os.path.join(OUT, name + '.sty'), 'wb').write(d)


def label(text, w, h, colour=(245, 245, 247), dx=0):
    im = Image.new('RGB', (w * S, h * S), BG)
    f = font('Medium', 11 * S)
    dr = ImageDraw.Draw(im)
    bb = dr.textbbox((0, 0), text, font=f)
    dr.text(((w * S - (bb[2] - bb[0])) // 2 - bb[0] + int(dx * S), (h * S - (bb[3] - bb[1])) // 2 - bb[1]), text, font=f, fill=colour)
    return im.resize((w, h), Image.LANCZOS)


# grid cell order verified on device: labels 27,39,33 / 46,8,36 / 5,2,42
GRID = ['music', 'memos', 'photos', 'tv', 'books', 'game', 'bt', 'files', 'settings']   # Radio slot -> Game (install_game.py swaps RADIO.AP/WORKSTEP.AP names)
TRIPLE = {'files': 0, 'bt': 3, 'books': 6, 'music': 25, 'photos': 31, 'radio': 34, 'memos': 37, 'settings': 40, 'tv': 44, 'game': 34}   # game uses Radio's images: radio.ap now loads the game
LABEL_DX = [-1.5, 0.5, -2.5]   # firmware label boxes (x 4/82/163, 76 wide) vs icon centres
ICON_X, ICON_Y = [12, 92, 170], [14, 109, 206]   # where the firmware redraws (measured from hover ghosts)   # measured on device


# Mainmenu string table (32 entries; meanings from the intact Czech table). App names are a
# blank space so the firmware's own text doesn't draw over the iOS-font label images.
MAINMENU_STRINGS = [
    'Blue', '[%s]', ' ', 'Date:', 'Dict', ' ', ' ', ' ', 'Game', 'Gray', 'Green',
    'Recent', '[%s]', ' ', 'Now Playing', ' ', '[%s]', 'Pink', '[%s]', ' ', 'Line In',
    ' ', 'Red', 'Quit radio?', ' ', ' ', 'Theme', 'Alarm',
    'Total:', 'Track:', '[%s]', ' ']


def write_string_tables(d, strings):
    """Rewrite every type-1 string-table entry (all languages) with the given strings."""
    for k in range(struct.unpack_from('<I', d, 4)[0]):
        off, sz, wf, h = struct.unpack_from('<4I', d, 0x400 + k * 16)
        if wf & 0xffff != 1 or (wf >> 16) != len(strings): continue
        blob, hdr = bytearray(), bytearray()
        base = off + 8 * len(strings)
        for s in strings:
            enc = (s + '\x00').encode('utf-16le')
            hdr += struct.pack('<II', base + len(blob), len(enc))
            blob += enc
        data = hdr + blob
        assert len(data) <= sz, (k, len(data), sz)
        d[off:off + sz] = data + bytes(sz - len(data))


def build_mainmenu():
    d, res = load('mainmenu')
    write_string_tables(d, MAINMENU_STRINGS)
    for k, (off, w, h) in res.items():          # everything defaults to flat black
        put(d, res, k, Image.new('RGB', (w, h), BG))
    home = Image.new('RGB', (240, 296), BG)
    for i, key in enumerate(GRID):
        r, c = divmod(i, 3)
        home.paste(small(key), (ICON_X[c], ICON_Y[r]))
        base = TRIPLE[key]
        put(d, res, base, small(key))                   # normal state == painted background
        put(d, res, base + 1, selected(key))            # highlighted state
        put(d, res, base + 2, label(APPS[key][3], 76, 24, dx=LABEL_DX[c]))
    put(d, res, 28, home)
    for k, key in {12: 'books', 13: 'files', 15: 'music', 17: 'photos', 18: 'radio', 19: 'memos',
                   20: 'settings', 21: 'files', 23: 'tv', 43: 'settings'}.items():   # app-launch screens
        put(d, res, k, Image.new('RGB', (240, 288), BG))   # plain black: clean app-open transition
    open(os.path.join(OUT, 'mainmenu.sty'), 'wb').write(d)
    prev = Image.new('RGB', (240, 320), BG)
    prev.paste(home, (0, 24))
    for i, key in enumerate(GRID):
        r, c = divmod(i, 3)
        prev.paste(label(APPS[key][3], 76, 24, dx=LABEL_DX[c]), ([4, 82, 163][c], 24 + [78, 168, 264][r]))
    prev.save(os.path.join(OUT, 'preview_home.png'))


if __name__ == '__main__':
    build_mainmenu()
    build_logo()
    print('ok')
