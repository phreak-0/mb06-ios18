#!/usr/bin/env python3
"""Binary patch for the MB06 firmware (Python 3 standard library only).
  make:  mb06patch.py make  base.bin new.bin out.patch
  apply: mb06patch.py apply base.bin out.patch new.bin
The patch stores only the changed byte ranges plus SHA-256 of the input and output, so it
refuses a wrong base file and checks the result."""
import hashlib, struct, sys, zlib
MAGIC = b'MB06PAT1'

def make(base, new):
    assert len(base) == len(new), 'files must have the same size'
    recs, i, n = [], 0, len(new)
    while i < n:
        if base[i] == new[i]: i += 1; continue
        j = i
        while j < n and (base[j] != new[j] or new[j:j + 32] != base[j:j + 32]): j += 1   # merge gaps < 32 bytes
        recs.append(struct.pack('<II', i, j - i) + new[i:j]); i = j
    body = zlib.compress(b''.join(recs), 9)
    return MAGIC + hashlib.sha256(base).digest() + hashlib.sha256(new).digest() + struct.pack('<I', n) + body

def apply(base, patch):
    if patch[:8] != MAGIC: sys.exit('not an MB06 patch file')
    if hashlib.sha256(base).digest() != patch[8:40]:
        sys.exit('wrong base firmware: SHA-256 does not match ' + patch[8:40].hex())
    out = bytearray(base); n, = struct.unpack_from('<I', patch, 72); assert n == len(out)
    body, p = zlib.decompress(patch[76:]), 0
    while p < len(body):
        off, ln = struct.unpack_from('<II', body, p); out[off:off + ln] = body[p + 8:p + 8 + ln]; p += 8 + ln
    if hashlib.sha256(out).digest() != patch[40:72]: sys.exit('result SHA-256 mismatch, not written')
    return bytes(out)

if __name__ == '__main__':
    if len(sys.argv) != 5 or sys.argv[1] not in ('make', 'apply'): sys.exit(__doc__)
    a, b = (open(f, 'rb').read() for f in sys.argv[2:4])
    res = make(a, b) if sys.argv[1] == 'make' else apply(a, b)
    if sys.argv[1] == 'make': assert apply(a, res) == b      # self-check
    open(sys.argv[4], 'wb').write(res); print('wrote', sys.argv[4], len(res), 'bytes')
