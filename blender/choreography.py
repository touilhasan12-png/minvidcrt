"""Readable, energetic root animation for VoxeLibre actors.
Motion is deliberately exaggerated because imported B3D skeletal clips are unreliable.
"""
import math

def key(o,f,loc=None,rot=None,scale=None,interp='BEZIER'):
    if loc is not None:o.location=loc;o.keyframe_insert('location',frame=f)
    if rot is not None:o.rotation_euler=rot;o.keyframe_insert('rotation_euler',frame=f)
    if scale is not None:o.scale=scale;o.keyframe_insert('scale',frame=f)
    ad=o.animation_data
    if ad and ad.action and hasattr(ad.action,'fcurves'):
        for fc in ad.action.fcurves:
            for p in fc.keyframe_points:p.interpolation=interp

def walk(o,start,end,a,b,fps,bob=.09,steps=6):
    ax,ay,az=a; bx,by,bz=b
    yaw=math.atan2(by-ay,bx-ax)-math.pi/2
    key(o,start,a,(0,0,yaw),'BEZIER')
    for i in range(1,steps*2):
        t=i/(steps*2); f=round(start+(end-start)*t); z=az+(bob if i%2 else 0)
        sway=math.radians(4 if i%2 else -4)
        key(o,f,(ax+(bx-ax)*t,ay+(by-ay)*t,z),(0,0,yaw+sway),'BEZIER')
    key(o,end,b,(0,0,yaw),'BEZIER')

def look(o,f,yaw,tilt=0):key(o,f,tuple(o.location),(tilt,0,yaw))

def animate_story(actors,timeline,fps,end):
    v=next((x for k,x in actors.items() if 'villager' in k.lower()),None)
    c=next((x for k,x in actors.items() if 'chicken' in k.lower()),None)
    t=next((x for k,x in actors.items() if 'tnt' in k.lower()),None)
    events=timeline.get('events',[])
    expl=next((int(e['frame']) for e in events if e.get('type')=='tnt_explosion'),round(8.2*fps))
    land=next((int(e['frame']) for e in events if e.get('type')=='chicken_fall_on_head'),round(9.2*fps))
    # Villager enters from the left, notices the chicken, rushes to TNT, then recoils.
    if v:
        walk(v,1,round(2.6*fps),(-4.4,1.0,1.02),(-1.6,.25,1.02),fps,.08,7)
        key(v,round(3.0*fps),(-1.6,.25,1.02),(0,0,math.radians(-12)))
        key(v,round(3.35*fps),(-1.6,.25,1.08),(0,0,math.radians(12)))
        walk(v,round(5.0*fps),round(6.8*fps),(-1.6,.25,1.02),(-.75,-.05,1.02),fps,.07,5)
        key(v,expl,(-.75,-.05,1.02),(0,0,0))
        key(v,expl+2,(-1.35,.35,1.18),(math.radians(18),0,math.radians(-18)))
        key(v,expl+12,(-1.15,.25,1.02),(math.radians(5),0,math.radians(-6)))
    # Chicken walks across the square, pecks, then accidentally lights TNT and is launched.
    if c:
        walk(c,1,round(3.2*fps),(4.5,.55,1.02),(1.55,.05,1.02),fps,.14,9)
        for n in range(4):
            f=round((3.35+n*.38)*fps); key(c,f,(1.55,.05,1.02),(math.radians(25),0,0)); key(c,f+4,(1.55,.05,1.13),(0,0,0))
        walk(c,round(5.0*fps),round(6.3*fps),(1.55,.05,1.02),(.35,-.05,1.02),fps,.12,5)
        key(c,expl,(.35,-.05,1.02),(0,0,0),(1,1,1))
        mid=expl+max(5,(land-expl)//2); top=float(v.get('asset_height',2.35))+1.02 if v else 3.37
        key(c,mid,(-.3,.05,top+2.3),(math.radians(210),0,math.radians(150)))
        key(c,land,(-1.15,.25,top),(0,0,math.radians(360)),(1.15,1.15,.75))
        key(c,land+6,(-1.15,.25,top+.05),(0,0,math.radians(360)),(1,1,1))
    # TNT pulses increasingly fast and disappears on impact.
    if t:
        key(t,1,(.15,-.2,1.02),(0,0,0),(1,1,1))
        for f in range(max(1,expl-round(1.5*fps)),expl,4): key(t,f,tuple(t.location),(0,0,0),(1.12,1.12,1.12) if (f//4)%2 else (1,1,1),'CONSTANT')
        t.hide_render=False;t.keyframe_insert('hide_render',frame=expl-1);t.hide_render=True;t.keyframe_insert('hide_render',frame=expl)
    print(f'[voxelstory] cinematic choreography expl={expl} land={land} moving_villager={bool(v)} moving_chicken={bool(c)}')
