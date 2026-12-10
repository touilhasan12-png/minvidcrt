"""64x64 pixel-art atlas and a dependency-free PNG encoder."""
import struct,zlib
from pathlib import Path
W=H=64
PALETTE={"skin":(190,132,82),"shirt":(37,119,142),"trouser":(43,48,66),"wood":(112,73,38),
 "leaf":(47,112,54),"grass":(74,145,62),"stone":(106,110,112),"gold":(220,170,42),"sky":(112,180,220)}

def shade(c,k): return tuple(max(0,min(255,int(v*k))) for v in c)
def chunk(t,d): return struct.pack(">I",len(d))+t+d+struct.pack(">I",zlib.crc32(t+d)&0xffffffff)
def write_png(path,pix,w=W,h=H):
 raw=b"".join(b"\0"+bytes(sum((list(pix[y*w+x])+[255] for x in range(w)),[])) for y in range(h))
 png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(raw,9))+chunk(b"IEND",b"")
 Path(path).parent.mkdir(parents=True,exist_ok=True); Path(path).write_bytes(png)
def atlas(path):
 p=[(38,42,54)]*(W*H); colors=list(PALETTE.values())
 for i,c in enumerate(colors):
  ox=(i%8)*8; oy=(i//8)*16
  for y in range(16):
   for x in range(8):
    edge=x in (0,7) or y in (0,15); k=.62 if edge else (1.18 if y<3 else .78 if y>12 else 1.0)
    p[(oy+y)*W+ox+x]=shade(c,k)
 # eyes and cloth pixels
 for x,y in ((2,4),(5,4),(10,5),(13,5)): p[y*W+x]=(20,20,24)
 write_png(path,p); return path
if __name__=="__main__": atlas("out/atlas.png")
