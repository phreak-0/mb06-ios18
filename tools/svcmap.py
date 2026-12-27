import struct, sys, glob
from collections import Counter, defaultdict
def analyse(path):
    d=open(path,'rb').read()
    hdr=struct.unpack_from('<11I',d,0); res_off,res_sz,res_vma=hdr[2],hdr[3],hdr[4]
    H=struct.unpack('<%dH'%(len(d)//2),d)
    # stub table: svc instructions in resident code
    stubs={}
    for o in range(res_off,res_off+res_sz,2):
        h=H[o//2]
        if h>>8==0xdf: stubs[res_vma+o-res_off]=h&0xff
    pairs=Counter()
    # scan whole file as thumb; bl targets computed relative to resident vma for resident part,
    # for banks assume same base trick: compute target via file offset delta (bank code is position-relative)
    for o in range(0,len(d)-4,2):
        h1,h2=H[o//2],H[o//2+1]
        if h1>>11==0b11110 and h2>>11 in (0b11111,0b11101):
            s=(h1>>10)&1; imm10=h1&0x3ff; j1=(h2>>13)&1; j2=(h2>>11)&1; imm11=h2&0x7ff
            i1=1-(j1^s); i2=1-(j2^s)
            off=(s<<24)|(i1<<23)|(i2<<22)|(imm10<<12)|(imm11<<1)
            if s: off-=1<<25
            # resident-relative target
            tgt=res_vma+(o-res_off)+4+off
            if tgt in stubs:
                # find nearest preceding movs r3,#imm within 8 instrs
                sel=None
                for b in range(o-2,max(o-20,0),-2):
                    hh=H[b//2]
                    if hh>>8==0x23: sel=hh&0xff; break
                pairs[(stubs[tgt],sel)]+=1
    return stubs,pairs
tot=Counter()
for p in sorted(glob.glob('*.AP')):
    st,pr=analyse(p); tot.update(pr)
for (n,sel),c in tot.most_common(40): print('svc %3d sel %4s : %d calls'%(n,sel,c))
