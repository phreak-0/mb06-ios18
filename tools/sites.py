#!/usr/bin/env python3
"""List every syscall site in one app: python3 sites.py APP.AP [svc]  -> region, address, svc, r3 selector."""
import struct, sys
from calls import bl_target, movw_imm
def sites(path):
    d = open(path, 'rb').read(); hdr = struct.unpack_from('<11I', d, 0); ro, rs, rv = hdr[2], hdr[3], hdr[4]
    stubs = {rv + o - ro: struct.unpack_from('<H', d, o)[0] & 0xff for o in range(ro, ro + rs, 2) if struct.unpack_from('<H', d, o)[0] >> 8 == 0xdf}
    regions = [('res', d[ro:ro + rs], rv)]
    for i in range(1, 64):
        fo, load, sz = struct.unpack_from('<3I', d, 0x800 + 12 * i)
        if fo and sz and fo + sz <= len(d): regions.append(('b%d' % i, d[fo:fo + sz], 0x100000 + (load & 0x1ffff)))
    out = []
    for name, code, vma in regions:
        H = struct.unpack('<%dH' % (len(code) // 2), code[:len(code) // 2 * 2]); ven = {}
        for i in range(len(H) - 4):
            if H[i] & 0xfbf0 == 0xf240 and H[i + 2] & 0xfbf0 == 0xf2c0 and H[i + 4] == 0x4760:
                t = movw_imm(H[i], H[i + 1]) | (movw_imm(H[i + 2], H[i + 3]) << 16)
                if t & ~1 in stubs: ven[vma + i * 2] = stubs[t & ~1]
        for i in range(len(H) - 1):
            t = bl_target(H, i, vma)
            n = None if t is None else ven.get(t, stubs.get(t))
            if n is None: continue
            r3 = next((H[b] & 0xff for b in range(i - 1, max(i - 12, -1), -1) if H[b] >> 11 == 4 and (H[b] >> 8) & 7 == 3), None)
            out.append((name, vma + i * 2, n, r3))
    return out
if __name__ == '__main__':
    want = int(sys.argv[2]) if len(sys.argv) > 2 else None
    for s in sites(sys.argv[1]):
        if want is None or s[2] == want: print('%-4s 0x%06x svc %2d sel %s' % s)
