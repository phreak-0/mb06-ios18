#!/usr/bin/env python3
"""Dump the binary screen-layout table that follows the XML descriptor in every .STY file.
Picture records are 32 bytes: x, y, type, image ids... (type 256/257 = 1 image, 512/513 = 2-state,
768/769/1025/2049 = multi-state). After them come text/area/digit records (x, y, w, h, ...)."""
import os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'sty')
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'layouts')
os.makedirs(OUT, exist_ok=True)
for f in sorted(os.listdir(SRC)):
    d = open(os.path.join(SRC, f), 'rb').read()
    e = d.find(b'</ResDescriptor>')
    if e < 0: continue
    start = e + 16 + ((e + 16) & 1)
    lines = ['# %s  layout bytes 0x%x..0x%x' % (f, start, len(d))]
    for o in range(start, len(d) - 10, 2):
        x, y, t, a, b = struct.unpack_from('<5H', d, o)
        if t in (256, 257, 512, 513, 768, 769, 1025, 2049) and x <= 480 and y <= 320 and a < 600:
            ids = [v for v in struct.unpack_from('<8H', d, o + 6) if v != 0xffff]
            lines.append('pic  @0x%06x  x=%3d y=%3d type=%4d images=%s' % (o, x, y, t, ids))
    words = struct.unpack_from('<%dH' % ((len(d) - start) // 2), d, start)
    lines.append('\n# raw u16 words of the whole layout area (0xffff shown as .):')
    for i in range(0, len(words), 16):
        lines.append('0x%06x  ' % (start + i * 2) + ' '.join('%5d' % v if v != 0xffff else '    .' for v in words[i:i + 16]))
    open(os.path.join(OUT, f.replace('.sty', '.txt')), 'w').write('\n'.join(lines) + '\n')
    print(f, sum(1 for l in lines if l.startswith('pic')), 'picture records')
