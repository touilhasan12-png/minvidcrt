"""Full world + blocky hero with skeletal animation and a moving camera.
Units: 1 block = 16. Y is up. All built as data, no 3D libraries."""
from tools import bblib

NAME="village"
FPS=24
DURATION=10.0  # seconds >= 10

def _box(name,cx,cy,cz,sx,sy,sz,bone,uv=(0,0,8,8)):
    lo=(cx-sx/2,cy-sy/2,cz-sz/2); hi=(cx+sx/2,cy+sy/2,cz+sz/2)
    return bblib.element(name,lo,hi,bone,uv=uv,origin=(cx,cy-sy/2,cz))

def build():
    els=[]; roots=[]
    # ---- WORLD: ground grid, trees, a house, a gold block ----
    ground=bblib.bone("world",(0,0,0)); gi=[]
    for gx in range(-3,4):
        for gz in range(-3,4):
            e=_box(f"grass_{gx}_{gz}",gx*16,-8,gz*16,16,16,16,"world",uv=(32,0,8,8))
            els.append(e); gi.append({"uuid":e["uuid"]})
    # house (walls + roof)
    for n,(cx,cy,cz,sx,sy,sz,uv) in {
        "wall_back":(40,8,-24,32,32,4,(0,0,8,8)),
        "wall_l":(24,8,-8,4,32,36,(0,0,8,8)),
        "wall_r":(56,8,-8,4,32,36,(0,0,8,8)),
        "roof":(40,28,-8,40,6,44,(16,0,8,8)),
    }.items():
        e=_box(n,cx,cy,cz,sx,sy,sz,"world",uv=uv); els.append(e); gi.append({"uuid":e["uuid"]})
    # two trees
    for tx,tz in ((-40,20),(30,30)):
        t=_box(f"trunk_{tx}",tx,10,tz,6,36,6,"world",uv=(0,0,8,8))
        l=_box(f"leaf_{tx}",tx,34,tz,22,20,22,"world",uv=(40,0,8,8))
        els+=[t,l]; gi+=[{"uuid":t["uuid"]},{"uuid":l["uuid"]}]
    gold=_box("gold",-20,2,-30,14,14,14,"world",uv=(56,0,8,8)); els.append(gold); gi.append({"uuid":gold["uuid"]})
    ground["children"]=gi; roots.append(ground)

    # ---- HERO: Steve-like rig, bones at joints ----
    hx,hz=0,40
    def rig_box(name,cx,cy,cz,sx,sy,sz,bone,oy,uv):
        lo=(cx-sx/2,cy,cz-sz/2); hi=(cx+sx/2,cy+sy,cz+sz/2)
        return bblib.element(name,lo,hi,bone,uv=uv,origin=(cx,oy,cz))
    head=rig_box("head",hx,24,hz,8,8,8,"head",24,(0,0,8,8))
    body=rig_box("body",hx,12,hz,8,12,4,"body",24,(16,0,8,8))
    arm_l=rig_box("arm_l",hx+6,12,hz,4,12,4,"arm_l",24,(0,0,8,8))
    arm_r=rig_box("arm_r",hx-6,12,hz,4,12,4,"arm_r",24,(0,0,8,8))
    leg_l=rig_box("leg_l",hx+2,0,hz,4,12,4,"leg_l",12,(16,0,8,8))
    leg_r=rig_box("leg_r",hx-2,0,hz,4,12,4,"leg_r",12,(16,0,8,8))
    els+=[head,body,arm_l,arm_r,leg_l,leg_r]
    def jb(name,el,origin): return {"name":name,"origin":list(origin),"rotation":[0,0,0],"uuid":bblib.uid(),"children":[{"uuid":el["uuid"]}]}
    hero=bblib.bone("hero",(hx,0,hz),[
        jb("head",head,(hx,24,hz)),jb("body",body,(hx,24,hz)),
        jb("arm_l",arm_l,(hx+6,24,hz)),jb("arm_r",arm_r,(hx-6,24,hz)),
        jb("leg_l",leg_l,(hx+2,12,hz)),jb("leg_r",leg_r,(hx-2,12,hz))])
    roots.append(hero)

    # ---- ANIMATION: 10s walk cycle + head turn ----
    def kf(ch,bone,points): return (bone,ch,points)
    import math
    swing=[]; L=DURATION
    channels=[]
    for t in [i*0.25 for i in range(int(L/0.25)+1)]:
        a=math.sin(t*math.pi*2)*32
        swing.append((t,a))
    anim={"name":NAME,"loop":"loop","length":L,"animators":{}}
    def animator(bone,rot=None,pos=None):
        d={"name":bone,"keyframes":[]}
        for t,v in (rot or []):
            d["keyframes"].append({"channel":"rotation","time":t,"data_points":[{"x":v[0],"y":v[1],"z":v[2]}],"interpolation":"catmullrom"})
        for t,v in (pos or []):
            d["keyframes"].append({"channel":"position","time":t,"data_points":[{"x":v[0],"y":v[1],"z":v[2]}],"interpolation":"catmullrom"})
        anim["animators"][bone]=d
    animator("arm_l",rot=[(t,(a,0,0)) for t,a in swing])
    animator("arm_r",rot=[(t,(-a,0,0)) for t,a in swing])
    animator("leg_l",rot=[(t,(-a,0,0)) for t,a in swing])
    animator("leg_r",rot=[(t,(a,0,0)) for t,a in swing])
    animator("head",rot=[(0,(0,0,0)),(L/2,(0,30,0)),(L,(0,0,0))])
    # hero strides forward across the world over 10s
    animator("hero",pos=[(0,(0,0,0)),(L,(0,0,-96))])
    animations={NAME:anim}

    # ---- CAMERA keyframes (software renderer reads these) ----
    camera=[
      {"t":0.0,"pos":[70,40,120],"look":[0,16,0]},
      {"t":5.0,"pos":[0,46,110],"look":[0,16,-30]},
      {"t":10.0,"pos":[-70,40,90],"look":[0,16,-60]},
    ]
    return {"name":NAME,"elements":els,"outliner":roots,"animations":animations,
            "camera":camera,"fps":FPS,"duration":DURATION}
