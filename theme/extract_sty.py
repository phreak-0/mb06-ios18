#!/usr/bin/env python3
"""Copy every .STY theme file out of the base firmware into theme/sty/.  usage: extract_sty.py base_fw"""
import os, struct, sys
fw = open(sys.argv[1], 'rb').read()
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sty'); os.makedirs(out, exist_ok=True)
for i in range(240):
    e = fw[0x200 + i * 32:0x220 + i * 32]
    if e[0] == 0: break
    if e[8:11] == b'STY':
        st, sz = struct.unpack_from('<II', e, 16)
        open(os.path.join(out, e[:8].decode().strip().lower() + '.sty'), 'wb').write(fw[st * 512:st * 512 + sz])
print('extracted to', out)
