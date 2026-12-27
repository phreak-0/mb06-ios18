#!/usr/bin/env python3
"""Install game.bin into a firmware image: python3 install_game.py in_fw out_fw [game.bin]
- WORKSTEP.AP: game -> free file hole 0x3200..0x37ff, bank table entry 8 (tag 0x18101000),
  Steps' main loop calls to its two screens (bank 3 @0x101214, bank 5 @0x101256) -> bank 8.
- setting.sty / mainmenu.sty: menu label "Step" -> "Game" (same length, every language).
- directory: RADIO.AP <-> WORKSTEP.AP names swapped, so the home Radio slot launches the game
  (the app list lives in saved settings; CONFIG edits do not apply). Icon + label come from ios18.py.
- fixes the LFI file checksums, directory sum and header sum (same as theme/pack.py)."""
import struct, sys

GAME_OFF, GAME_MAX = 0x3200, 0x600
BANK1_FILE, BANK1_VMA, BANK1_LINK = 0x3800, 0x101000, 0x18021000
GAME_TAG = 0x18101000   # type 48 (current app), bank 8, offset 0x1000 -> runs at 0x101000

def bl(src_link, dst_link):
    off = dst_link - (src_link + 4)
    assert -(1 << 24) <= off < (1 << 24) and off % 2 == 0
    s = (off >> 24) & 1; i1 = (off >> 23) & 1; i2 = (off >> 22) & 1
    j1, j2 = (1 - i1) ^ s, (1 - i2) ^ s
    h1 = 0xf000 | (s << 10) | ((off >> 12) & 0x3ff)
    h2 = 0xd000 | (j1 << 13) | (j2 << 11) | ((off >> 1) & 0x7ff)
    return struct.pack('<HH', h1, h2)

def patch_workstep(ap, game):
    ap = bytearray(ap)
    assert len(game) <= GAME_MAX and not any(ap[GAME_OFF:GAME_OFF + GAME_MAX]), 'hole not free'
    assert not any(ap[0x860:0x86c]), 'bank 8 already used'
    ap[GAME_OFF:GAME_OFF + len(game)] = game
    struct.pack_into('<3I', ap, 0x860, GAME_OFF, GAME_TAG, len(game))
    for vma, old_target in ((0x101214, 0x18061000), (0x101256, 0x180a1000)):
        fo = BANK1_FILE + vma - BANK1_VMA
        link = BANK1_LINK + vma - BANK1_VMA
        assert ap[fo:fo + 4] == bl(link, old_target), 'unexpected code at 0x%x' % vma
        ap[fo:fo + 4] = bl(link, GAME_TAG)
    return bytes(ap)

def rename(sty):
    old, new = '\0Step\0'.encode('utf-16-le'), '\0Game\0'.encode('utf-16-le')
    n = sty.count(old)
    return sty.replace(old, new), n

def main():
    fw = bytearray(open(sys.argv[1], 'rb').read())
    game = open(sys.argv[3] if len(sys.argv) > 3 else 'game.bin', 'rb').read()
    done = set()
    for i in range(240):
        eo = 0x200 + i * 32; e = fw[eo:eo + 32]
        if e[0] == 0: break
        name = (e[:8].decode().strip() + '.' + e[8:11].decode().strip()).upper()
        st, sz = struct.unpack_from('<II', e, 16); a = st * 512
        if name == 'WORKSTEP.AP':
            fw[a:a + sz] = patch_workstep(fw[a:a + sz], game)
        elif name in ('SETTING.STY', 'MAINMENU.STY'):
            d, n = rename(bytes(fw[a:a + sz])); fw[a:a + sz] = d; print(name, 'renamed', n)
        else:
            continue
        done.add(name)
        struct.pack_into('<I', fw, eo + 0x1c, sum(struct.unpack_from('<%dI' % (sz // 4), fw, a)) & 0xffffffff)
    assert 'WORKSTEP.AP' in done, done
    # The home menu keeps its app list in saved settings, so the Radio slot (app id 8) always opens
    # radio.ap. Swap the two directory names: radio.ap now loads the game, workstep.ap the radio.
    ents = {bytes(fw[0x200 + i * 32:0x200 + i * 32 + 11]): 0x200 + i * 32 for i in range(240)}
    r, w = ents[b'RADIO   AP '], ents[b'WORKSTEPAP ']
    fw[r:r + 11], fw[w:w + 11] = b'WORKSTEPAP ', b'RADIO   AP '
    struct.pack_into('<I', fw, 0x10, sum(struct.unpack_from('<1920I', fw, 0x200)) & 0xffffffff)
    struct.pack_into('<H', fw, 0x1fe, sum(struct.unpack_from('<255H', fw, 0)) & 0xffff)
    open(sys.argv[2], 'wb').write(fw)
    print('ok ->', sys.argv[2])

if __name__ == '__main__':
    main()
