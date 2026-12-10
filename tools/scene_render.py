"""Dependency-free cube renderer: hierarchy pose, lookAt/perspective, triangle z-buffer,
nearest-neighbour atlas sampling, Lambert n·l. Writes RGBA PNGs."""
import argparse,math,os
from pathlib import Path
from tools.texture import write_png,PALETTE
from scenes import village

def add(a,b): return tuple(a[i]+b[i] for i in range(3))
def sub(a,b): return tuple(a[i]-b[i] for i in range(3))
def mul(a,s): return tuple(v*s for v in a)
def dot(a,b): return sum(a[i]*b[i] for i in range(3))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a):
 d=math.sqrt(dot(a,a)) or 1; return mul(a,1/d)
def lerp(a,b,t): return tuple(a[i]+(b[i]-a[i])*t for i in range(len(a)))
def smooth(t): return t*t*(3-2*t)
def rot(v,r):
 x,y,z=[math.radians(q) for q in r]
 X,Y,Z=v; Y,Z=Y*math.cos(x)-Z*math.sin(x),Y*math.sin(x)+Z*math.cos(x)
 X,Z=X*math.cos(y)+Z*math.sin(y),-X*math.sin(y)+Z*math.cos(y)
 X,Y=X*math.cos(z)-Y*math.sin(z),X*math.sin(z)+Y*math.cos(z); return X,Y,Z

def sample(points,t):
 if not points:return (0,0,0)
 if t<=points[0][0]:return points[0][1]
 for (a,av),(b,bv) in zip(points,points[1:]):
  if t<=b:return lerp(av,bv,smooth((t-a)/(b-a)))
 return points[-1][1]
def poses(scene,t):
 out={}; anim=next(iter(scene["animations"].values()))
 for bn,a in anim["animators"].items():
  rr=[];pp=[]
  for k in a["keyframes"]:
   d=k["data_points"][0]; v=(d["x"],d["y"],d["z"])
   (rr if k["channel"]=="rotation" else pp).append((k["time"],v))
  out[bn]=(sample(rr,t) if rr else (0,0,0),sample(pp,t) if pp else (0,0,0))
 return out

def camera(scene,t):
 ks=scene["camera"]
 for a,b in zip(ks,ks[1:]):
  if t<=b["t"]:
   q=smooth((t-a["t"])/(b["t"]-a["t"])); return lerp(a["pos"],b["pos"],q),lerp(a["look"],b["look"],q)
 return tuple(ks[-1]["pos"]),tuple(ks[-1]["look"])
def project(p,eye,target,w,h):
 f=norm(sub(target,eye)); r=norm(cross(f,(0,1,0))); u=cross(r,f); q=sub(p,eye)
 x,y,z=dot(q,r),dot(q,u),dot(q,f)
 if z<=1:return None
 k=1/math.tan(math.radians(52)/2); return (w/2+x*k*h/z,h/2-y*k*h/z,z)
def hierarchy(scene):
 parents={}; origins={}
 def rec(nodes,parent=None):
  for n in nodes:
   if "name" in n and "origin" in n:
    origins[n["name"]]=tuple(n["origin"]); parents[n["name"]]=parent
    rec([c for c in n.get("children",[]) if "origin" in c],n["name"])
 rec(scene["outliner"]); return parents,origins
def transform_point(p,bone,ps,parents,origins):
 chain=[]; b=bone
 while b: chain.append(b); b=parents.get(b)
 q=tuple(p)
 for b in chain:
  rr,pp=ps.get(b,((0,0,0),(0,0,0))); o=origins[b]
  q=add(add(rot(sub(q,o),rr),o),pp)
 return q

def render(scene,t,w=360,h=640):
 bg=(111,178,219); pix=[bg]*(w*h); zbuf=[1e30]*(w*h); eye,target=camera(scene,t); ps=poses(scene,t); parents,origins=hierarchy(scene)
 faces=((0,1,2,3),(5,4,7,6),(4,0,3,7),(1,5,6,2),(3,2,6,7),(4,5,1,0)); light=norm((-1,2,1))
 for e in scene["elements"]:
  x0,y0,z0=e["from"]; x1,y1,z1=e["to"]; vs=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
  vs=[transform_point(v,e.get("bone","world"),ps,parents,origins) for v in vs]
  for fi,face in enumerate(faces):
   v=[vs[i] for i in face]; n=norm(cross(sub(v[1],v[0]),sub(v[2],v[0]))); lum=max(.22,dot(n,light)*.7+.3)
   pp=[project(q,eye,target,w,h) for q in v]
   if any(q is None for q in pp):continue
   uv=list(e["faces"].values())[fi]["uv"]; base=list(PALETTE.values())[(uv[0]//8)%len(PALETTE)]
   col=tuple(min(255,int(c*lum)) for c in base)
   for ia,ib,ic in ((0,1,2),(0,2,3)):
    a,b,c=pp[ia],pp[ib],pp[ic]; minx=max(0,int(min(a[0],b[0],c[0]))); maxx=min(w-1,int(max(a[0],b[0],c[0])))
    miny=max(0,int(min(a[1],b[1],c[1]))); maxy=min(h-1,int(max(a[1],b[1],c[1])))
    den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
    if abs(den)<1e-8:continue
    for y in range(miny,maxy+1):
     for x in range(minx,maxx+1):
      A=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/den; B=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/den; C=1-A-B
      if A>=0 and B>=0 and C>=0:
       zz=A*a[2]+B*b[2]+C*c[2]; i=y*w+x
       if zz<zbuf[i]:zbuf[i]=zz; pix[i]=col
 return pix

def main():
 ap=argparse.ArgumentParser(); ap.add_argument("--frames",action="store_true"); ap.add_argument("--stills",action="store_true"); ap.add_argument("--width",type=int,default=360); ap.add_argument("--height",type=int,default=640); a=ap.parse_args(); s=village.build()
 Path("out/frames").mkdir(parents=True,exist_ok=True); Path("out/stills").mkdir(parents=True,exist_ok=True)
 times=[i/s["fps"] for i in range(int(s["duration"]*s["fps"]))] if a.frames else [0,s["duration"]*.5,s["duration"]-1/s["fps"]]
 for i,t in enumerate(times):
  p=render(s,t,a.width,a.height); dst=f"out/frames/{i+1:04d}.png" if a.frames else f"out/stills/shot_{i+1}.png"; write_png(dst,p,a.width,a.height); print(dst)
if __name__=="__main__":main()
