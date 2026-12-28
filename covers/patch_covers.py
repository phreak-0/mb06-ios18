"""Album covers in the song list.  usage: patch_covers.py fw_in fw_out   (run after patch_aod.py)
Puts cover.bin (hook, linked at 0x110578) into MUSIC.AP's resident code and points the song-list bank's
svc6 veneer (link 0x186616c8, bank tag 0x18661200) at it. See cover.c."""
import struct, sys, os

HOOK = 0x110578
def movw(rd, v): return struct.pack('<HH', 0xF240 | ((v >> 11) & 1) << 10 | v >> 12, ((v >> 8) & 7) << 12 | rd << 8 | (v & 0xff))
VENEER_OLD = movw(12, 0x02b9) + bytes.fromhex('c0f2110c6047')      # movw ip,#0x2b9; movt ip,#0x11; bx ip
assert VENEER_OLD.hex() == '40f2b92cc0f2110c6047'
VENEER_NEW = movw(12, (HOOK | 1) & 0xffff) + VENEER_OLD[4:]

code = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), sys.argv[3] if len(sys.argv) > 3 else 'cover.bin'), 'rb').read()   # argv[3]: diag.bin
fw = bytearray(open(sys.argv[1], 'rb').read())
for i in range(240):
    eo = 0x200 + i * 32
    if fw[eo:eo + 11] == b'MUSIC   AP ': break
else: sys.exit('MUSIC.AP not found')
st, sz = struct.unpack_from('<II', fw, eo + 16); a = st * 512
f = fw[a:a + sz]
roff, rsize, rvma = struct.unpack_from('<3I', f, 8)
assert (roff, rsize, rvma) == (0x2800, 0x574, 0x110000), (hex(roff), hex(rsize), hex(rvma))
o = roff + HOOK - rvma
assert o + len(code) <= 0x3000 and HOOK + len(code) <= 0x110800, 'hook too big'   # 0x110800 = MENGINE
assert f[o:o + len(code)] == bytes(len(code)), 'resident tail not free'
f[o:o + len(code)] = code
struct.pack_into('<I', f, 12, HOOK - rvma + len(code))
# the song-list bank: find it in the bank table, then its veneer
bank = next(struct.unpack_from('<3I', f, 0x800 + k * 12) for k in range(64)
            if struct.unpack_from('<I', f, 0x800 + k * 12 + 4)[0] == 0x18661200)
vo = bank[0] + 0x186616c8 - 0x18661200
assert f[vo:vo + 10] == VENEER_OLD, f[vo:vo + 10].hex()
f[vo:vo + 10] = VENEER_NEW
fw[a:a + sz] = f
struct.pack_into('<I', fw, eo + 0x1c, sum(struct.unpack_from('<%dI' % (sz // 4), fw, a)) & 0xffffffff)
# DRV_UI row draw: no name scrolling (its timer redraw garbles the covers). bl scroll_start @0x13180340 -> nop.w
for i in range(240):
    eo2 = 0x200 + i * 32
    if fw[eo2:eo2 + 11] == b'DRV_UI  DRV': break
st2, sz2 = struct.unpack_from('<II', fw, eo2 + 16); po = st2 * 512 + 0x6000 + 0x340
assert fw[po:po + 4] in (bytes.fromhex('00f02af8'), bytes.fromhex('aff30080')), fw[po:po + 4].hex()
fw[po:po + 4] = bytes.fromhex('aff30080')
struct.pack_into('<I', fw, eo2 + 0x1c, sum(struct.unpack_from('<%dI' % (sz2 // 4), fw, st2 * 512)) & 0xffffffff)
struct.pack_into('<I', fw, 0x10, sum(struct.unpack_from('<1920I', fw, 0x200)) & 0xffffffff)
struct.pack_into('<H', fw, 0x1fe, sum(struct.unpack_from('<255H', fw, 0)) & 0xffff)
open(sys.argv[2], 'wb').write(fw); print('covers hook', len(code), 'bytes ->', sys.argv[2])
