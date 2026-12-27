import struct, sys
# usage: pack.py in_fw out_fw NAME=path.sty ...  -> replaces STY files (same size), fixes all checksums
fw=bytearray(open(sys.argv[1],'rb').read())
rep={a.split('=')[0].upper():open(a.split('=')[1],'rb').read() for a in sys.argv[3:]}
for i in range(240):
    eo=0x200+i*32; e=fw[eo:eo+32]
    if e[0]==0: break
    name=e[:8].decode().strip()
    if e[8:11]==b'STY' and name in rep:
        st,sz=struct.unpack_from('<II',e,16); d=rep[name]; assert len(d)==sz,name
        fw[st*512:st*512+sz]=d
        struct.pack_into('<I',fw,eo+0x1c,sum(struct.unpack_from('<%dI'%(sz//4),fw,st*512))&0xffffffff)
        print('packed',name,'blocks',st*512//0x200000,(st*512+sz-1)//0x200000)
struct.pack_into('<I',fw,0x10,sum(struct.unpack_from('<1920I',fw,0x200))&0xffffffff)
struct.pack_into('<H',fw,0x1fe,sum(struct.unpack_from('<255H',fw,0))&0xffff)
open(sys.argv[2],'wb').write(fw)
