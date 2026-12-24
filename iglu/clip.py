import os
BASE=os.path.dirname(os.path.abspath(__file__))

import bpy,math,random,time,os,numpy as np
from mathutils import Vector,Matrix
import dog
def ss(a,b,q):
    q=min(1,max(0,(q-a)/(b-a)));return q*q*(3-2*q)
def run(G):
    S=G['S'];FALL=G['FALL'];R,T=G['R'],G['T'];d=G['HUND'];N=int(os.environ.get('N','96'));rng=random.Random(5);S.render.fps=24
    only=[int(x) for x in os.environ.get('F','').split(',') if x]
    # --- Bruchstücke
    P=[];n0=set(S.objects)
    for row,p,dp,blk in FALL:
        rel={3:20,2:25,1:31,0:37}[row]+rng.randint(0,7)
        for a in range(3):
            for h in range(2):
                ang=p+dp*(a+.5)/3;rr=R+T/2;c=Vector((rr*math.cos(ang),rr*math.sin(ang),.21*row+.045+.095*h));before=set(S.objects)
                G['lump'](c,rng.uniform(.13,.19),len(P));o=[x for x in S.objects if x not in before][0];o.data.transform(Matrix.Scale(.92,4));P.append((o,rel,c,ang,blk))
    # --- Simulation
    bpy.ops.rigidbody.world_add();w=S.rigidbody_world;w.enabled=True;w.substeps_per_frame=12;w.solver_iterations=20;S.frame_start=1;S.frame_end=N+2;w.point_cache.frame_start=1;w.point_cache.frame_end=N+2
    def rb(o,t,shape,**k):
        bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.rigidbody.object_add(type=t);b=o.rigid_body;b.collision_shape=shape;b.friction=.85;b.restitution=.02
        for q,v in k.items():setattr(b,q,v)
        return b
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,-.965));bpy.context.object.scale=(30,30,2);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);fl=bpy.context.object;fl.hide_render=True;rb(fl,'PASSIVE','BOX')
    fb={id(x[3]) for x in FALL}
    for o in list(n0):
        if o.name.startswith('block') and id(o) not in fb and o not in [x[3] for x in FALL]:rb(o,'PASSIVE','CONVEX_HULL')
    for o,rel,c,ang,blk in P:
        b=rb(o,'ACTIVE','CONVEX_HULL',mass=2.0,linear_damping=.12,angular_damping=.35)
        inn=Vector((-math.cos(ang),-math.sin(ang),0));sg=1 if rng.random()<.62 else -.8
        o.scale=(.5,)*3;b.use_margin=True;b.collision_margin=.001
        o.location=c;o.keyframe_insert('location',frame=rel-5);o.location=c+inn*.045*sg+Vector((0,0,-.02));o.keyframe_insert('location',frame=rel)
        b.kinematic=True;b.keyframe_insert('kinematic',frame=1);b.kinematic=True;b.keyframe_insert('kinematic',frame=rel);b.kinematic=False;b.keyframe_insert('kinematic',frame=rel+1)
    t0=time.time();rec=[];SIM=BASE+'/sturz.npz';fertig=os.path.exists(SIM)   # Simulation liegt gebacken im Repo, damit alle Jobs dieselbe benutzen
    if fertig:rec=[[Matrix(m) for m in q] for q in np.load(SIM)['m'].tolist()]
    for f in ([] if fertig else range(1,N+2)):
        S.frame_set(f);dg=bpy.context.evaluated_depsgraph_get();rec.append([(lambda q:Matrix.LocRotScale(q.to_translation(),q.to_quaternion(),(1.08,)*3))(o.evaluated_get(dg).matrix_world) for o,*_ in P])
    if not fertig:np.savez_compressed(SIM,m=np.array([[[list(r) for r in m] for m in q] for q in rec],np.float32))
    print('max z',max(m.translation.z for q in rec for m in q),'Radius',max(math.hypot(m.translation.x,m.translation.y) for m in rec[-1]));print('SIM',len(P),round(time.time()-t0),'s; Ende z',round(sum(m.translation.z for m in rec[-1])/len(P),3),flush=True)
    bad=[i for i,(o,rel,c,*_) in enumerate(P) if max(q[i].translation.z for q in rec)>c.z+.10 or math.hypot(*rec[-1][i].translation.xy)>2.75 or min(q[i].translation.z for q in rec)<-.1]
    print('entfernt',len(bad),'von',len(P),flush=True)
    bpy.ops.rigidbody.world_remove()
    for o,*_ in P:
        o.animation_data_clear()
    # --- Pulverschnee
    me=bpy.data.meshes.new('pulver');bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(0,0,-50));tm=bpy.context.object.data;tm.materials.append(G['snow'])
    U=[]
    for o,rel,c,ang,blk in P:
        for k in range(7):
            x=bpy.data.objects.new('pul',tm);S.collection.objects.link(x);x.scale=(rng.uniform(.004,.013),)*3
            U.append((x,rel+rng.randint(0,5),c+Vector([rng.uniform(-.1,.1) for _ in range(3)]),Vector((-math.cos(ang)*rng.uniform(-.8,1.2)+rng.gauss(0,.35),-math.sin(ang)*rng.uniform(-.8,1.2)+rng.gauss(0,.35),rng.uniform(0,1.3)))))
    cam=S.camera;C0=cam.location.copy();tg0=Vector((.10,1.2,.86))
    S.render.use_persistent_data=True;S.cycles.adaptive_threshold=.05;os.makedirs(BASE+'/fr',exist_ok=True)
    sch=bpy.data.objects['schal'];smat=sch.data.materials[0];S.render.image_settings.file_format='PNG'
    for f in (only or range(1,N+1)):
        fn=BASE+f'/fr/s2_{f:04d}.png'
        if os.path.exists(fn) and not only:continue
        t0=time.time()
        for i,(o,rel,c,ang,blk) in enumerate(P):
            vis=f>rel-3;o.hide_render=not vis or i in bad;blk.hide_render=vis or blk.hide_render and vis
            o.matrix_world=rec[f-1][i]
        seen={}
        for o,rel,c,ang,blk in P:seen.setdefault(blk.name,rel)
        for bn,rel in seen.items():bpy.data.objects[bn].hide_render=f>rel-3
        for x,rel,c,v in U:
            t=(f-rel)/24;x.hide_render=t<0
            if t>=0:
                k=(1-math.exp(-2.2*t))/2.2;z=c.z+v.z*k-1.9*t*t;x.location=(c.x+v.x*k,c.y+v.y*k,max(.02,z))
        # --- Hund: ruhig, erschrickt, schaut in die Kamera
        shock=ss(27,32,f)*(1-ss(46,64,f));br=.03*math.sin(f*.33);tilt=ss(62,74,f);tremb=.03*math.sin(f*2.4)*shock
        d.mv('sacrum',(tremb,.18*shock,-.55*shock+br*.5));d.mv('back-IK',(tremb,.18*shock,-.75*shock+br))
        d.mv('Head-IK',(.15*math.sin(f*.09)+1.1*ss(28,33,f)*(1-ss(56,70,f))+.25*tilt,.55*shock,-1.05*shock+br+.10*tilt))
        d.rot('Head',(0,1,0),16*tilt)
        wag=(1-ss(24,29,f))+ss(74,84,f)
        d.rot('sacrum.001',(0,1,0),20*math.sin(f*.95)*wag);d.rot('sacrum.002',(0,1,0),14*math.sin(f*.95-.6)*wag)
        d.update()
        old=bpy.data.objects.get('schal')
        if old:bpy.data.objects.remove(old)
        dog.scarf(d,smat)
        k=f/N;cam.location=C0+Vector((-.10*k,.42*ss(0,1,k),-.03*k));tg=tg0+Vector((0,0,-.10*ss(0,1,k)));cam.rotation_euler=(tg-cam.location).to_track_quat('-Z','Y').to_euler()
        S.render.filepath=fn;bpy.ops.render.render(write_still=True);print('F',f,round(time.time()-t0,1),flush=True)
