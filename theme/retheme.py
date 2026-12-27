#!/usr/bin/env python3
"""Recolour every bitmap in the app theme files to an iOS 18 dark scheme.
Greys -> iOS dark greys/white, saturated colours -> iOS blue family. Colour keys 0x0000/0xF81F kept exact."""
import os, struct, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, OUT = os.path.join(HERE, 'sty'), os.path.join(HERE, 'out')
SKIP = {'mainmenu', 'logo', 'end'}
KEYS = (0x0000, 0xF81F)

# iOS dark-mode luminance ramp: black -> #1C1C1E -> #2C2C2E -> #8E8E93 -> white
RAMP_X = np.array([0, 40, 80, 150, 255], float)
RAMP_Y = np.array([0, 28, 44, 142, 255], float)
BLUE = np.array([10, 132, 255], float)


def recolour(px, accent=BLUE):
    """px: uint16 array of RGB565 -> uint16 array."""
    keep = np.isin(px, KEYS)
    r = ((px >> 11) & 31).astype(float) * 255 / 31
    g = ((px >> 5) & 63).astype(float) * 255 / 63
    b = (px & 31).astype(float) * 255 / 31
    mx, mn = np.maximum(np.maximum(r, g), b), np.minimum(np.minimum(r, g), b)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    grey = np.interp(lum, RAMP_X, RAMP_Y)
    # saturated pixels become iOS blue scaled by their brightness (keeps highlights/shading)
    t = np.clip((sat - 0.25) / 0.35, 0, 1)
    k = np.clip(mx / 255 * 1.1, 0, 1)
    nr = grey * (1 - t) + accent[0] * k * t
    ng = grey * (1 - t) + accent[1] * k * t
    nb = grey * (1 - t) + accent[2] * k * t
    out = ((np.clip(nr, 0, 255).astype(np.uint16) >> 3) << 11) | ((np.clip(ng, 0, 255).astype(np.uint16) >> 2) << 5) | (np.clip(nb, 0, 255).astype(np.uint16) >> 3)
    out = np.where((out == 0) & ~keep, 0x0841, out)          # never create a new key colour
    out = np.where(out == 0xF81F, 0xF01F, out)
    return np.where(keep, px, out).astype(np.uint16)


def process(name):
    d = bytearray(open(os.path.join(SRC, name + '.sty'), 'rb').read())
    n = struct.unpack_from('<I', d, 4)[0]
    protect = []                                   # byte ranges of non-image resources (text tables etc.)
    imgs = []; dims = {}
    for k in range(n):
        off, sz, wf, h = struct.unpack_from('<4I', d, 0x400 + k * 16)
        w = wf >> 16
        if wf & 0xffff == 2 and sz == w * h * 2 and off + sz <= len(d): imgs.append((off, sz)); dims[(off, sz)] = (w, h)
        elif sz and off + sz <= len(d): protect.append((off, off + sz))
    done = set()
    for off, sz in imgs:
        if (off, sz) in done: continue
        done.add((off, sz))
        if any(a < off + sz and off < b for a, b in protect): continue
        px = np.frombuffer(bytes(d[off:off + sz]), dtype='<u2')
        w, h = dims[(off, sz)]
        acc = np.array([255, 255, 255], float) if h <= 32 and w <= 64 else BLUE   # small icons/digits: iOS white
        d[off:off + sz] = recolour(px, acc).astype('<u2').tobytes()
    open(os.path.join(OUT, name + '.sty'), 'wb').write(d)
    return len(done)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for f in sorted(os.listdir(SRC)):
        name = f[:-4]
        if name in SKIP: continue
        print(name, process(name))
