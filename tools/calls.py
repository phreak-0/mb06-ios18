#!/usr/bin/env python3
"""For every app: resolve bank veneers -> svc stubs, list (svc, selector) usage with constant args."""
import struct, glob, sys
from collections import Counter, defaultdict

def bl_target(H, i, vma):
    h1, h2 = H[i], H[i + 1]
    if h1 >> 11 != 0b11110 or h2 >> 11 not in (0b11111, 0b11101): return None
    s = (h1 >> 10) & 1; j1 = (h2 >> 13) & 1; j2 = (h2 >> 11) & 1
    off = (s << 24) | ((1 - (j1 ^ s)) << 23) | ((1 - (j2 ^ s)) << 22) | ((h1 & 0x3ff) << 12) | ((h2 & 0x7ff) << 1)
    if s: off -= 1 << 25
    return vma + i * 2 + 4 + off

def movw_imm(h1, h2):
    return ((h1 & 0xf) << 12) | (((h1 >> 10) & 1) << 11) | (((h2 >> 12) & 7) << 8) | (h2 & 0xff)

def analyse(path):
    d = open(path, 'rb').read()
    hdr = struct.unpack_from('<11I', d, 0)
    ro, rs, rv = hdr[2], hdr[3], hdr[4]
    stubs = {}
    for o in range(ro, ro + rs, 2):
        h = struct.unpack_from('<H', d, o)[0]
        if h >> 8 == 0xdf: stubs[rv + o - ro] = h & 0xff
    regions = [(d[ro:ro + rs], rv)]
    for i in range(1, 64):
        fo, load, sz = struct.unpack_from('<3I', d, 0x800 + 12 * i)
        if fo and sz and fo + sz <= len(d): regions.append((d[fo:fo + sz], 0x100000 + (load & 0x1ffff)))
    calls = []
    for code, vma in regions:
        H = struct.unpack('<%dH' % (len(code) // 2), code[:len(code) // 2 * 2])
        ven = {}
        for i in range(len(H) - 4):     # movw ip,#lo ; movt ip,#hi ; bx ip
            if H[i] & 0xfbf0 == 0xf240 and H[i + 2] & 0xfbf0 == 0xf2c0 and H[i + 4] == 0x4760 and (H[i + 1] >> 8) & 0xf == 12:
                tgt = movw_imm(H[i], H[i + 1]) | (movw_imm(H[i + 2], H[i + 3]) << 16)
                if (tgt & ~1) in stubs: ven[vma + i * 2] = stubs[tgt & ~1]
        for i in range(len(H) - 1):
            t = bl_target(H, i, vma)
            if t is None: continue
            n = ven.get(t, stubs.get(t))
            if n is None: continue
            regs = {}
            for b in range(i - 1, max(i - 12, -1), -1):          # constant args set just before the call
                h = H[b]
                if h >> 11 == 0b00100:
                    r = (h >> 8) & 7
                    if r <= 3 and r not in regs: regs[r] = h & 0xff
            calls.append((n, regs.get(3), regs.get(0), regs.get(1), regs.get(2)))
    return calls

if __name__ == '__main__':
    want = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    agg = defaultdict(Counter)
    for p in sorted(glob.glob('*.AP')):
        for n, sel, a0, a1, a2 in analyse(p):
            if n == want: agg[sel][(a0, a1, a2)] += 1; agg[sel]['_apps_' + p] += 1
    for sel in sorted(agg, key=lambda x: (x is None, x)):
        c = agg[sel]; tot = sum(v for k, v in c.items() if not str(k).startswith('_apps_'))
        apps = sorted(k[6:-3] for k in c if str(k).startswith('_apps_'))
        args = [k for k, _ in c.most_common() if not str(k).startswith('_apps_')][:4]
        print('svc%d sel %-4s calls %4d  apps %-60s args(r0,r1,r2) %s' % (want, sel, tot, ','.join(apps)[:60], args))
