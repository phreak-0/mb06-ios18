#!/usr/bin/env python3
"""Mockup of Now Playing from the BUILT out/music.sty: positions come from its layout table, images from its
resources. Firmware-drawn text is simulated (title centred in its box, time digits centred, 40% progress)."""
import struct, os, numpy as np
from PIL import Image, ImageDraw
import ios18
d = open(os.path.join(ios18.OUT, 'music.sty'), 'rb').read()
def img(k):
    off, sz, wf, h = struct.unpack_from('<4I', d, 0x400 + k * 16); w = wf >> 16
    px = np.frombuffer(d[off:off + w * h * 2], '<u2').reshape(h, w).astype(np.uint32)
    rgb = np.dstack([(px >> 11) * 255 // 31, ((px >> 5) & 63) * 255 // 63, (px & 31) * 255 // 31]).astype(np.uint8)
    return Image.fromarray(rgb), Image.fromarray(((px != 0) * 255).astype(np.uint8))
base = d.find(b'</ResDescriptor>')
def find(seq):
    o = d.find(struct.pack('<%dH' % len(seq), *seq), base); assert o > 0, seq
    return struct.unpack_from('<2H', d, o - 4)
scr = Image.new('RGB', (240, 320))
def paste(k, xy):
    im, m = img(k); scr.paste(im, xy, m)
paste(42, (0, 0))
ax, ay = find((257, 1))
paste(1, (ax, ay))
tx, ty = find((190, 24)); dr = ImageDraw.Draw(scr)
f = ios18.font('Bold', 17)
t = 'Espresso'; w = dr.textlength(t, font=f); dr.text((tx + (190 - w) / 2, ty + 2), t, font=f, fill=(255, 255, 255))
bx, by = find((50, 79, 80))[0], None
o = d.find(struct.pack('<4H', 81, 34, 250, 50), base); bx, by = struct.unpack_from('<2H', d, o + 2)
paste(81, (bx, by)); im, m = img(50); scr.paste(im.crop((0, 0, 69, 6)), (bx, by), m.crop((0, 0, 69, 6)))
o = d.find(struct.pack('<4H', 150, 12, 65, 9), base); qx, qy = struct.unpack_from('<2H', d, o - 4)
digits = {c: 65 + i for i, c in enumerate('0123456789:')}; digits['/'] = 92
s = '01:23/02:55'; x = qx + (150 - 9 * len(s)) // 2
for c in s: paste(digits[c], (x, qy)); x += 9
px_, py_ = find((1025, 76, 77)); paste(77, (px_, py_))
dr.rectangle([0, 0, 239, 20], fill=(0, 0, 0)); dr.text((8, 3), '9:41', font=ios18.font('Bold', 13), fill=(255, 255, 255))
dr.rounded_rectangle([206, 6, 228, 15], radius=3, outline=(255, 255, 255)); dr.rectangle([208, 8, 222, 13], fill=(255, 255, 255))
out = scr.resize((480, 640), Image.LANCZOS)
g = out.copy(); ImageDraw.Draw(g).line([(240, 0), (240, 640)], fill=(255, 0, 255))
pair = Image.new('RGB', (980, 640), (30, 30, 30)); pair.paste(out, (0, 0)); pair.paste(g, (500, 0))
pair.save(os.path.join(ios18.OUT, 'np_applemusic_mock.png'))
print('art', (ax, ay), 'title', (tx, ty), 'bar', (bx, by), 'time', (qx, qy), 'play', (px_, py_))
