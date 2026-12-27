#!/usr/bin/env python3
"""python3 install_games.py in_fw out_fw  (in_fw = theme build from pack.py, names NOT swapped)
Builds the games app into RADIO.AP's file space (Radio is replaced; home 'Radio' slot = Games):
RADIO.AP := WORKSTEP.AP (Steps wrapper) + bank 8 menu.bin, bank 9 game.bin (Breakout), bank 10 car.bin;
Steps' two screen calls (bank1 0x101214 / 0x101256) -> bank 8 (menu). Fixes all checksums."""
import struct, sys
from install_game import bl, BANK1_FILE, BANK1_VMA, BANK1_LINK

fw = bytearray(open(sys.argv[1], 'rb').read())
ents = {bytes(fw[0x200 + i * 32:0x200 + i * 32 + 11]): 0x200 + i * 32 for i in range(240) if fw[0x200 + i * 32]}

def ent(n):
    eo = ents[n]; st, sz = struct.unpack_from('<II', fw, eo + 16); return eo, st * 512, sz

_, wa, wsz = ent(b'WORKSTEPAP ')
reo, ra, rsz = ent(b'RADIO   AP ')
ap = bytearray(fw[wa:wa + wsz]) + bytes(rsz - wsz)
for bank, name, off in ((8, 'menu.bin', 0x11000), (9, 'game.bin', 0x11800), (10, 'car.bin', 0x12000)):
    b = open(name, 'rb').read()
    assert len(b) <= 0x800 and off + 0x800 <= rsz and not any(ap[0x800 + 12 * bank:0x80c + 12 * bank])
    ap[off:off + len(b)] = b
    struct.pack_into('<3I', ap, 0x800 + 12 * bank, off, 0x18001000 | (bank << 17), len(b))
for vma, old in ((0x101214, 0x18061000), (0x101256, 0x180a1000)):
    fo, link = BANK1_FILE + vma - BANK1_VMA, BANK1_LINK + vma - BANK1_VMA
    assert ap[fo:fo + 4] == bl(link, old)
    ap[fo:fo + 4] = bl(link, 0x18101000)
fw[ra:ra + rsz] = ap
struct.pack_into('<I', fw, reo + 0x1c, sum(struct.unpack_from('<%dI' % (rsz // 4), fw, ra)) & 0xffffffff)
struct.pack_into('<I', fw, 0x10, sum(struct.unpack_from('<1920I', fw, 0x200)) & 0xffffffff)
struct.pack_into('<H', fw, 0x1fe, sum(struct.unpack_from('<255H', fw, 0)) & 0xffff)
open(sys.argv[2], 'wb').write(fw)
print('ok ->', sys.argv[2])
