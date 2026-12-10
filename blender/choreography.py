"""Readable full-body choreography for imported VoxeLibre actors.
Root motion always works; when B3D armature bones are available, limbs also swing.
"""
from __future__ import annotations
import math
import bpy
from mathutils import Vector

def _key(obj, frame, loc=None, rot=None, scale=None, interp='BEZIER'):
    if loc is not None: obj.location=loc; obj.keyframe_insert('location',frame=frame)
    if rot is not None: obj.rotation_euler=rot; obj.keyframe_insert('rotation_euler',frame=frame)
    if scale is not None: obj.scale=scale; obj.keyframe_insert('scale',frame=frame)

def _root_base(obj): return Vector(obj.location)

def _armatures(root):
    return [o for o in root.children_recursive if o.type=='ARMATURE']

def _bone_groups(root):
    groups={'left_leg':[],'right_leg':[],'left_arm':[],'right_arm':[],'head':[]}
    for arm in _armatures(root):
        arm.animation_data_clear()
        for b in arm.pose.bones:
            n=b.name.lower().replace('.','_').replace('-','_')
            if any(k in n for k in ('head','neck')): groups['head'].append(b)
            elif any(k in n for k in ('leg','foot')):
                groups['left_leg' if any(k in n for k in ('left','_l',' l')) else 'right_leg'].append(b)
            elif any(k in n for k in ('arm','hand')):
                groups['left_arm' if any(k in n for k in ('left','_l',' l')) else 'right_arm'].append(b)
    return groups

def _pose(bones, frame, angle):
    for b in bones:
        b.rotation_mode='XYZ'; b.rotation_euler[0]=angle; b.keyframe_insert('rotation_euler',frame=frame)

def _walk_cycle(root,start,end,start_pos,end_pos,fps,steps=4):
    """Large visible translation, footstep bob, body lean and opposite limb swing."""
    bones=_bone_groups(root); span=max(1,end-start)
    for i in range(steps*2+1):
        t=i/(steps*2); fr=round(start+span*t); phase=-1 if i%2 else 1
        p=Vector(start_pos).lerp(Vector(end_pos),t); p.z += .055 if i%2 else 0
        _key(root,fr,loc=p,rot=(math.radians(2*phase),0,0))
        swing=math.radians(27)*phase
        _pose(bones['left_leg'],fr,swing); _pose(bones['right_leg'],fr,-swing)
        _pose(bones['left_arm'],fr,-swing*.8); _pose(bones['right_arm'],fr,swing*.8)
    _key(root,end,loc=end_pos,rot=(0,0,0))
    return sum(len(v) for v in bones.values())

def _gesture(root,start,fps):
    bones=_bone_groups(root)
    for off,ang in [(0,0),(5,-48),(13,-18),(21,-52),(30,0)]:
        _pose(bones['right_arm'],start+off,math.radians(ang))
    for off,ang in [(0,0),(10,8),(20,-8),(30,0)]:
        for b in bones['head']:
            b.rotation_mode='XYZ'; b.rotation_euler[2]=math.radians(ang); b.keyframe_insert('rotation_euler',frame=start+off)

def _chicken_peck(root,start,end):
    bones=_bone_groups(root); base=_root_base(root); step=8
    for i,fr in enumerate(range(start,end+1,step)):
        _key(root,fr,loc=(base.x+(.10 if i%2 else 0),base.y,base.z+(.10 if i%2 else 0)),rot=(math.radians(15 if i%2 else 0),0,math.radians(-8 if i%2 else 8)))
        for b in bones['head']:
            b.rotation_mode='XYZ'; b.rotation_euler[0]=math.radians(28 if i%2 else -6); b.keyframe_insert('rotation_euler',frame=fr)

def animate_story(actors,timeline,fps,end,story=None):
    villager=next((v for k,v in actors.items() if 'villager' in k.lower()),None)
    chicken=next((v for k,v in actors.items() if 'chicken' in k.lower()),None)
    tnt=next((v for k,v in actors.items() if 'tnt' in k.lower()),None)
    events=timeline.get('events',[])
    expl=next((int(e['frame']) for e in events if e.get('type')=='tnt_explosion'),int(fps*7.2))
    land=next((int(e['frame']) for e in events if e.get('type')=='chicken_fall_on_head'),expl+int(fps*1.25))
    bones=0
    if villager:
        final=Vector((-1.15,.15,2.02)); start=Vector((-4.7,1.0,2.02)); villager.location=start
        bones += _walk_cycle(villager,1,min(int(fps*2.4),expl-35),start,final,fps,5)
        _gesture(villager,int(fps*2.6),fps)
        _key(villager,expl,loc=final,rot=(0,0,0)); _key(villager,expl+3,loc=(final.x-.38,final.y+.18,final.z),rot=(math.radians(13),0,math.radians(-9)))
        _key(villager,expl+14,loc=(final.x-.12,final.y,final.z),rot=(math.radians(3),0,0))
        _key(villager,land+10,loc=(final.x-.12,final.y,final.z-.09),rot=(0,0,0)); _key(villager,end,loc=(final.x-.12,final.y,final.z),rot=(0,0,0))
    else: final=Vector((-1.15,.15,2.02))
    if chicken:
        c0=Vector((3.7,.65,2.02)); c1=Vector((1.15,.05,2.02)); chicken.location=c0
        bones += _walk_cycle(chicken,int(fps*.7),int(fps*3.0),c0,c1,fps,6)
        _chicken_peck(chicken,int(fps*3.1),expl-1)
        top=final.z+float(villager.get('asset_height',2.35)) if villager else 4.35
        mid=expl+max(5,(land-expl)//2)
        _key(chicken,expl,loc=c1,rot=(0,0,0),scale=(1,1,1))
        _key(chicken,mid,loc=(.25,.10,top+2.1),rot=(math.radians(210),math.radians(20),math.radians(130)))
        _key(chicken,land-1,loc=(final.x-.12,final.y,top+.28),rot=(math.radians(350),0,math.radians(350)))
        _key(chicken,land,loc=(final.x-.12,final.y,top),rot=(0,0,0),scale=(1.12,1.12,.75))
        _key(chicken,land+6,loc=(final.x-.12,final.y,top+.05),scale=(.96,.96,1.08)); _key(chicken,land+12,loc=(final.x-.12,final.y,top),scale=(1,1,1))
        # proud head turns after landing
        _key(chicken,end,loc=(final.x-.12,final.y,top),rot=(0,0,math.radians(12)))
    if tnt:
        base=Vector((.15,-.15,2.02)); tnt.location=base
        pulse=max(2,int(fps*.11))
        for i,fr in enumerate(range(max(1,expl-int(fps*1.4)),expl,pulse)):
            s=1.14 if i%2 else 1.0; _key(tnt,fr,loc=base,scale=(s,s,s))
        tnt.hide_render=False; tnt.keyframe_insert('hide_render',frame=max(1,expl-1)); tnt.hide_render=True; tnt.keyframe_insert('hide_render',frame=expl)
    print(f'[voxelstory] PROFESSIONAL CHOREOGRAPHY walk+gesture+peck+launch+landing expl={expl} land={land} animated_bones={bones}')
