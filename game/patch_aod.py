"""Always-on clock (screensaver) -> iOS lock-screen layout.  usage: patch_aod.py fw_in fw_out
The screensaver is common code linked into every .AP (WORKSTEP 0xd40c). It draws bg 153, a date
(digits 118.. at x=r5+k*r4, y=[sp]) and the time (digits 129.., colon 139 at x=r7+k*r6, y=[sp+4]).
Patch: time uses the big 34x58 set (336.., colon 348), centred; date moves above it."""
import struct, sys

OLD = bytes.fromhex('4a27 7420 0190 1426 4025 a420 0090 0c24'.replace(' ', ''))
#                    r7=x  y    str  r6=dx r5=x  y    str  r4=dx
TIME_X, TIME_Y, TIME_DX, DATE_X, DATE_Y, DATE_DX = 35, 84, 34, 59, 58, 12
NEW = struct.pack('<8H', 0x2700 | TIME_X, 0x2000 | TIME_Y, 0x9001, 0x2600 | TIME_DX,
                  0x2500 | DATE_X, 0x2000 | DATE_Y, 0x9000, 0x2400 | DATE_DX)

def movw(rd, v): return struct.pack('<HH', 0xF240 | ((v >> 11) & 1) << 10 | v >> 12, ((v >> 8) & 7) << 12 | rd << 8 | (v & 0xff))
assert movw(1, 0x8081) == bytes.fromhex('48f28101')         # matches the original instruction
SWAP = [(movw(1, 0x8000 | 129), movw(1, 0x8000 | 336)),      # time digits
        (movw(0, 0x8000 | 139), movw(0, 0x8000 | 348))]      # colon

fw = bytearray(open(sys.argv[1], 'rb').read()); done = 0
for i in range(240):
    eo = 0x200 + i * 32; e = fw[eo:eo + 32]
    if e[0] == 0: break
    if e[8:10] != b'AP': continue
    st, sz = struct.unpack_from('<II', fw, eo + 16); a = st * 512
    f = fw[a:a + sz]; p = f.find(OLD)
    if p < 0: continue
    assert f.find(OLD, p + 2) < 0
    f[p:p + 16] = NEW
    body = f[p:p + 0x380]
    assert body.count(SWAP[0][0]) == 4 and body.count(SWAP[1][0]) == 1, e[:11]
    for o, n in SWAP: body = body.replace(o, n)
    f[p:p + 0x380] = body
    fw[a:a + sz] = f
    struct.pack_into('<I', fw, eo + 0x1c, sum(struct.unpack_from('<%dI' % (sz // 4), fw, a)) & 0xffffffff)
    done += 1; print('patched', e[:11].decode())
struct.pack_into('<I', fw, 0x10, sum(struct.unpack_from('<1920I', fw, 0x200)) & 0xffffffff)
struct.pack_into('<H', fw, 0x1fe, sum(struct.unpack_from('<255H', fw, 0)) & 0xffff)
assert done >= 10, done
open(sys.argv[2], 'wb').write(fw); print(done, 'apps ->', sys.argv[2])
