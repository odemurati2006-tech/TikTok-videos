import os
BASE=os.path.dirname(os.path.abspath(__file__))
import bpy,bmesh,math,random,sys,time
from mathutils import Vector,noise,Matrix
sys.path.insert(0,BASE)
import dog
W=sys.argv[1]; SC=float(sys.argv[2]) if len(sys.argv)>2 else .35; SPP=int(sys.argv[3]) if len(sys.argv)>3 else 24
A=BASE+'/assets/'
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; random.seed(4)
R,T,DT=1.65,.27,math.radians(16.5)
def link(o):S.collection.objects.link(o);return o
def img(n,cs='sRGB'):
    i=bpy.data.images.load(A+n,check_existing=True);i.colorspace_settings.name=cs;return i
def mat(name,col=(.8,.8,.8),rough=.6,tex=None,scale=1,bump=.4,sss=0,emit=None,es=0,tint=None,metal=0,norm=None,noisebump=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;b=n['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    if tex:
        tc=n.new('ShaderNodeTexCoord');mp=n.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(scale,)*3;l.new(tc.outputs['Object'],mp.inputs[0])
        def im(f,cs):
            t=n.new('ShaderNodeTexImage');t.image=img(f,cs);t.projection='BOX';t.projection_blend=.25;l.new(mp.outputs[0],t.inputs[0]);return t
        t=im(tex,'sRGB')
        if tint:
            x=n.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1;x.inputs[7].default_value=(*tint,1);l.new(t.outputs[0],x.inputs[6]);l.new(x.outputs[2],b.inputs['Base Color'])
        else:l.new(t.outputs[0],b.inputs['Base Color'])
        bp=n.new('ShaderNodeBump');bp.inputs['Strength'].default_value=bump;bp.inputs['Distance'].default_value=.03;l.new(t.outputs[0],bp.inputs['Height']);l.new(bp.outputs[0],b.inputs['Normal'])
    if noisebump:
        tc=n.new('ShaderNodeTexCoord');t=n.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=28;t.inputs['Detail'].default_value=9;t.inputs['Roughness'].default_value=.7;l.new(tc.outputs['Object'],t.inputs['Vector'])
        bp=n.new('ShaderNodeBump');bp.inputs['Strength'].default_value=noisebump;bp.inputs['Distance'].default_value=.02;l.new(t.outputs[0],bp.inputs['Height']);l.new(bp.outputs[0],b.inputs['Normal'])
    if sss:
        b.inputs['Subsurface Weight'].default_value=sss;b.inputs['Subsurface Radius'].default_value=(.5,.7,1);b.inputs['Subsurface Scale'].default_value=.08
    if emit:b.inputs['Emission Color'].default_value=(*emit,1);b.inputs['Emission Strength'].default_value=es
    return m
FILM=W[0]=='s' and W[1:].isdigit();NR=int(W[1:]) if FILM else 0
CLIP=W in('clip','s1','s2')
night=W not in('hook','clip') and not(FILM and NR<=6)
snow=mat('snow',(.84,.88,.93),.7,noisebump=.9,sss=.2)
block=mat('block',(.82,.88,.95),.6,noisebump=1.3,sss=.5)
warm=mat('warm',(.9,.75,.55),.7,emit=(1,.42,.12),es=2.6 if night else 0)
brick=mat('brick',tex='red_brick_03_Diffuse.jpg',scale=.55,bump=.8)
plank=mat('plank',tex='weathered_planks_Diffuse.jpg',scale=.6,bump=.6)
earth=mat('earth',tex='brown_mud_03_Diffuse.jpg',scale=.7,bump=1.2,tint=(2.6,1.9,1.35))
white=mat('white',(.8,.8,.78),.5)
glass=mat('glass',(.05,.06,.08),.1,emit=(1,.36,.09),es=1.15 if night else 0)
def mesh(name,v,f,m,smooth=False):
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update();o=link(bpy.data.objects.new(name,me));me.materials.append(m)
    if smooth:
        for p in me.polygons:p.use_smooth=True
    return o
def box(c,s,m,rot=(0,0,0),bev=0):
    x,y,z=[q/2 for q in s];v=[(i*x,j*y,k*z) for i in(-1,1) for j in(-1,1) for k in(-1,1)]
    o=mesh('box',v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m);o.location=c;o.rotation_euler=rot
    if bev:b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=3
    return o
# --- ground heightfield
cut=(W=='schnitt') or NR in(7,9,10,11,12,13,16)
TR=[0. if NR in(7,9,10) else 1.]   # Fortschritt des Eingangsgrabens (0..1)
FERTIG=W=='fertig' or NR in(14,15)
STEPS=[(-.35-.12*i+(.15 if i%2 else -.15),-3.7-.5*i) for i in range(8)]
def ground(x,y):
    r=math.hypot(x,y);h=.10*noise.noise(Vector((x*.35,y*.35,3)))+.03*noise.noise(Vector((x*1.6,y*1.6,1)))
    h*=min(1,max(0,(r-1.5)/2));h+=.12*math.exp(-((r-2.05)/.22)**2)
    h+=.012*noise.noise(Vector((x*5,y*5,2)))+.006*noise.noise(Vector((x*13,y*13,4)))
    if FERTIG:
        for fx,fy in []:
            q=((x-fx)/.075)**2+((y-fy)/.155)**2
            if q<4:h+=-.10*math.exp(-q*q)+.025*math.exp(-(q-2)**2*2)
    if cut:
        if r<1.75:h=.06+.012*noise.noise(Vector((x*4,y*4,0)))
        w=.42
        def ss(a,b,q):q=min(1,max(0,(q-a)/(b-a)));return q*q*(3-2*q)
        d=ss(.50,.60,x)*(1-ss(2.9,3.9,x))*(1-ss(w,w+.08,abs(y)))
        d*=ss(0,1,(TR[0]*4.4-(x-.5))/1.0);h=h*(1-d)-.70*d
    elif FERTIG:
        # Eingangsgraben Richtung Kamera (-y)
        q=min(1,max(0,(-y-1.1)/.4))*min(1,max(0,(4.0+y)/1.3))*min(1,max(0,(.55-abs(x))/.15));h-=.38*q
    return h
def grid(x0,x1,y0,y1,st):
    nx=int((x1-x0)/st)+1;ny=int((y1-y0)/st)+1
    v=[(x0+i*st,y0+j*st,ground(x0+i*st,y0+j*st)) for j in range(ny) for i in range(nx)]
    f=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)]
    return v,f,nx
if cut:
    v,f,nx=grid(-8,9,0,14,.045);GRD=mesh('ground',v,f,snow,True)
    top=[p for p in v[:nx]]
    # Schnittfläche: Schnee, darunter Erde
    lv=lambda x:-.86+.05*noise.noise(Vector((x*1.3,0,7)))
    vs=[];
    for p in top:vs+=[(p[0],-.001,p[2]),(p[0],-.001,min(p[2]-.01,lv(p[0]))),(p[0],-.001,-5.5)]
    n=len(top);CSN=mesh('cutsnow',vs,[(3*i,3*i+1,3*i+4,3*i+3) for i in range(n-1)],mat('cutsnow',(.66,.78,.9),.7,noisebump=1));mesh('cutearth',vs,[(3*i+1,3*i+2,3*i+5,3*i+4) for i in range(n-1)],earth)
    for _ in range(75):
        x=random.uniform(-3.5,5);z=random.uniform(-3.6,-.95);s=random.uniform(.03,.12)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=s,location=(x,.01,z));o=bpy.context.object;o.scale=(1.3,.5,.8);o.rotation_euler[1]=random.random()*3;o.data.materials.append(mat('st',(.22,.2,.18),.9,noisebump=1))
        for q in o.data.vertices:q.co*=1+.25*noise.noise(q.co*14+Vector((x*9,z,0)))
else:
    v,f,nx=grid(-9,9,-8,16,.04);mesh('ground',v,f,snow,True)
mesh('far',[(-80,-60,-.25),(80,-60,-.25),(80,120,-.25),(-80,120,-.25)] if not cut else [(-80,1,-.25),(80,1,-.25),(80,120,-.25),(-80,120,-.25)],[(0,1,2,3)],snow)
# --- igloo blocks
def patch(p0,p1,a0,a1,r0,r1,lean=1,n=6,m=block,seed=0,off=None,cy=0.0,Pf=None):
    """abgeschlossener Schneeblock als Kugelstück"""
    bm=bmesh.new();N=n
    def P(u,q,r):
        p=p0+(p1-p0)*u;t=a0(u)+(a1(u)-a0(u))*q
        if lean:return Vector((r*math.cos(t)*math.cos(p),r*math.cos(t)*math.sin(p),r*math.sin(t)))
        return Vector((r*math.cos(p),r*math.sin(p),R*t))
    P=Pf or P;c={}
    for i in range(N+1):
        for j in range(N+1):
            for k in(0,1):c[i,j,k]=bm.verts.new(P(i/N,j/N,(r0,r1)[k]))
    F=lambda *q:bm.faces.new([c[w] for w in q])
    for i in range(N):
        for j in range(N):F((i,j,1),(i+1,j,1),(i+1,j+1,1),(i,j+1,1));F((i,j,0),(i,j+1,0),(i+1,j+1,0),(i+1,j,0))
        F((i,0,0),(i+1,0,0),(i+1,0,1),(i,0,1));F((i,N,0),(i,N,1),(i+1,N,1),(i+1,N,0));F((0,i,0),(0,i,1),(0,i+1,1),(0,i+1,0));F((N,i,0),(N,i+1,0),(N,i+1,1),(N,i,1))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    if off:off(bm)
    if cut:
        g=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,cy,0),plane_no=(0,-1,0),clear_outer=True)
        e=[x for x in g['geom_cut'] if isinstance(x,bmesh.types.BMEdge)]
        if e:
            try:bmesh.ops.holes_fill(bm,edges=e)
            except Exception:pass
    if not bm.verts:bm.free();return
    me=bpy.data.meshes.new('b');bm.to_mesh(me);bm.free();o=link(bpy.data.objects.new('block',me));me.materials.append(m)
    b=o.modifiers.new('b','BEVEL');b.width=.022;b.segments=2;b.limit_method='ANGLE';b.angle_limit=math.radians(50)
    s=o.modifiers.new('s','SUBSURF');s.subdivision_type='SIMPLE';s.levels=s.render_levels=2
    t=bpy.data.textures.new('n','CLOUDS');t.noise_scale=.085;d=o.modifiers.new('d','DISPLACE');d.texture=t;d.strength=.055;d.texture_coords='LOCAL'
    for p in me.polygons:p.use_smooth=False
    return o
IGL=[]
def igloo(schale=True,schluss=True,luecke=True):
    ph=0;end=math.radians(80);ent=-math.pi/2
    while True:
        th=ph/(2*math.pi)*DT-DT*.55
        if th>end:break
        dph=min(.95,.62/(R*max(.12,math.cos(th+DT/2))));
        jit=random.uniform(.92,1.08);dph*=jit;g=.016/(R*max(.15,math.cos(th)))
        mid=ph+dph/2;lo=lambda u,ph=ph,d=dph:(ph+d*u)/(2*math.pi)*DT-DT*.55+.007;hi=lambda u,ph=ph,d=dph:min(math.radians(87),(ph+d*u)/(2*math.pi)*DT+DT*.45-.007)
        a=(mid-(0 if cut else ent)+math.pi)%(2*math.pi)-math.pi
        skip=False
        if luecke and not cut and abs(a)<.30 and R*math.sin(th)<.42:skip=True
        if cut and abs(a)<.27 and th+DT*.9<.12:skip=True
        if not skip:
            o_=patch(ph+g,ph+dph-g,lo,hi,R+random.uniform(-.012,.012),R+T+random.uniform(-.015,.015))
            if o_:IGL.append((o_,ph,dph,th))
        ph+=dph
    # Fugen-Schale: Licht scheint warm durch die Ritzen
    if not cut and schale:patch(0,2*math.pi if not cut else math.pi,lambda u:.24,lambda u:math.radians(89),R+.05,R+T-.07,n=40,m=warm if not cut else block,cy=.05)
    # Schlussstein mit Luftloch daneben
    if schluss:return patch(0,2*math.pi,lambda u:math.radians(80),lambda u:math.radians(89.5),R-.01,R+T+.03,n=14,cy=.004)
def tunnel(ax):
    # Bogen aus Blöcken; ax='x' Schnitt, '-y' fertig
    L0=R+.12;K=3 if ax=='-y' else 3
    for k in range(K):
        x0=L0+k*.42;x1=x0+.40
        for s in range(5):
            a=math.pi*s/5+.012;b=math.pi*(s+1)/5-.012;ri,ro=.52,.75
            bm=bmesh.new();c={}
            for i in range(5):
                q=a+(b-a)*i/4
                for j,r in enumerate((ri,ro)):
                    for l,x in enumerate((x0,x1)):
                        yy,zz=r*math.cos(q),r*math.sin(q)-(.04 if ax=='x' else .12)
                        co=(x,yy,zz) if ax=='x' else (yy,-x,zz);c[i,j,l]=bm.verts.new(co)
            F=lambda *w:bm.faces.new([c[z] for z in w])
            for i in range(4):F((i,0,0),(i+1,0,0),(i+1,0,1),(i,0,1));F((i,1,0),(i,1,1),(i+1,1,1),(i+1,1,0));F((i,0,0),(i,1,0),(i+1,1,0),(i+1,0,0));F((i,0,1),(i+1,0,1),(i+1,1,1),(i,1,1))
            F((0,0,0),(0,0,1),(0,1,1),(0,1,0));F((4,0,0),(4,1,0),(4,1,1),(4,0,1));bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
            if ax=='x':
                g=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,0),plane_no=(0,-1,0),clear_outer=True)
                e=[z for z in g['geom_cut'] if isinstance(z,bmesh.types.BMEdge)]
                if e:bmesh.ops.holes_fill(bm,edges=e)
            if not bm.verts:bm.free();continue
            me=bpy.data.meshes.new('t');bm.to_mesh(me);bm.free();o=link(bpy.data.objects.new('t',me));me.materials.append(block)
            m=o.modifiers.new('b','BEVEL');m.width=.02;m.segments=2;m.limit_method='ANGLE'
            m=o.modifiers.new('s','SUBSURF');m.subdivision_type='SIMPLE';m.levels=m.render_levels=3
            t=bpy.data.textures.new('n','CLOUDS');t.noise_scale=.12;m=o.modifiers.new('d','DISPLACE');m.texture=t;m.strength=.03;m.texture_coords='GLOBAL'
def lump(c,s,seed):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5 if s>.12 else 3,radius=s*.62,location=c);o=bpy.context.object;o.data.materials.append(snow)
    R3=Matrix.Rotation(random.random()*6,3,'Z')@Matrix.Rotation(random.uniform(-.6,.6),3,'X');ex=Vector((random.uniform(.9,1.35),random.uniform(.75,1.1),random.uniform(.6,.85)));sd=Vector((seed*3.1,seed*1.7,0))
    for v in o.data.vertices:
        n=v.co.normalized();k=max(abs(n.x),abs(n.y),abs(n.z))**-.55   # zwischen Kugel und Würfel
        q=n*s*.62*k;q*=1+.22*noise.noise(n*1.7+sd)+.12*noise.noise(n*4.5+sd)+.05*noise.noise(n*12+sd)
        v.co=R3@Vector((q.x*ex.x,q.y*ex.y,q.z*ex.z))
    for p in o.data.polygons:p.use_smooth=True
def imp(name,loc,scale=1,rot=0):
    if not os.path.exists(f'{A}{name}/{name}.gltf'):   # Platzhalter ohne Download
        o=box((0,0,.15),(.12,.12,.3),mat('ph',(.2,.1,.05)));e=link(bpy.data.objects.new('E',None));o.parent=e;e.location=loc;e.rotation_euler[2]=rot;return e,[o]
    old=set(S.objects);bpy.ops.import_scene.gltf(filepath=f'{A}{name}/{name}.gltf');new=[o for o in S.objects if o not in old]
    e=link(bpy.data.objects.new('E',None))
    for o in new:
        if o.parent is None:o.parent=e
    e.location=loc;e.scale=(scale,)*3;e.rotation_euler[2]=rot;return e,new
def house(ox,oy):
    box((ox,oy+3,1.5),(9,6,3.4),brick);
    for s in(-1,1):
        r=box((ox,oy+3+s*1.75,4.05),(9.9,4.3,.16),mat('roof',(.12,.1,.1),.8),rot=(-s*math.radians(33),0,0));r=box((ox,oy+3+s*1.78,4.2),(9.8,4.2,.2),snow,rot=(-s*math.radians(33),0,0),bev=.08)
    for sx in(-1,1):mesh('g',[(ox+sx*4.5,oy,3.2),(ox+sx*4.5,oy+6,3.2),(ox+sx*4.5,oy+3,5.15)],[(0,1,2)],brick)
    for x,w,h,z in((-2.9,1.3,1.3,1.6),(0.2,1.7,2.1,1.15),(2.9,1.3,1.3,1.6)):
        box((ox+x,oy-.02,z),(w,.1,h),glass);
        for dx in(-w/2,0,w/2):box((ox+x+dx,oy-.06,z),(.08,.12,h+.08),white)
        for dz in(-h/2,h/2):box((ox+x,oy-.06,z+dz),(w+.08,.14,.08),white)
        box((ox+x,oy-.14,z-h/2-.05),(w+.3,.3,.1),snow,bev=.03)
        if night:
            l=bpy.data.lights.new('w','AREA');l.energy=30;l.color=(1,.6,.3);l.size=w;l.shape='RECTANGLE';l.size_y=h;o=link(bpy.data.objects.new('w',l));o.location=(ox+x,oy-.32,z-h/2-.12);o.rotation_euler=(math.radians(55),0,0);l.size_y=.3
def fence(y,x0,x1):
    x=x0
    while x<x1:
        h=1.5+random.uniform(-.03,.03);box((x,y,h/2-.1),(.17,.03,h),plank);x+=.2
    box((( x0+x1)/2,y,1.47),(x1-x0,.09,.08),snow,bev=.03)
house(-1.5 if W!='schnitt' else -.5,8.5);fence(9.5,3.2,9);fence(9.5,-9,-6.2)
e,new=imp('fir_sapling_medium',(6.2,7.2,-.1),1);
print('fir',[ (o.name,[round(d,2) for d in o.dimensions],[round(q,1) for q in o.location]) for o in new if o.type=='MESH'][:8],flush=True)
ms=[o for o in new if o.type=='MESH']
trees=ms[:]
spots=[(5.6,6.6,.85),(-7.0,7.6,.9),(7.8,9.0,1.1),(-8.2,11,1.2)]
for i,o in enumerate(trees):
    o.parent=None
    if i<len(spots):o.location=(spots[i][0],spots[i][1],-.1);o.scale=(spots[i][2]*.62,)*3
    else:bpy.data.objects.remove(o)
def light(kind,loc,e,col,size=.1):
    l=bpy.data.lights.new('l',kind);l.energy=e;l.color=col
    if kind!='SUN':l.shadow_soft_size=size
    else:l.angle=size
    o=link(bpy.data.objects.new('l',l));o.location=loc;return o
def bag(loc,rot):
    red=mat('bag',(.012,.055,.075),.75,noisebump=.7);v=[];f=[];NU,NV=90,40
    for i in range(NU+1):
        u=i/NU;w=.36*min(1,(1-(1-min(1,u/.14))**2)**.5+.05)*(1-.35*u)*min(1,((1-u)/.05)**.5+.02 if u>.95 else 1);h=.17*(w/.40)**.6*(1.25-.35*u)*((.86+.16*abs(math.sin(u*math.pi*9))**.45))
        for j in range(NV):
            H=h*(1+.16*noise.noise(Vector((u*7,math.cos(2*math.pi*j/NV)*2.2,math.sin(2*math.pi*j/NV)*2.2))));a=2*math.pi*j/NV;z=math.sin(a);v.append((u*1.72,w*math.cos(a),H*(z if z>0 else .45*z)+.09))
    for i in range(NU):
        for j in range(NV):f.append((i*NV+j,i*NV+(j+1)%NV,(i+1)*NV+(j+1)%NV,(i+1)*NV+j))
    o=mesh('bag',v,f,red,True);o.location=loc;o.rotation_euler[2]=rot
    fur=mat('fur',tex='curly_teddy_natural_Diffuse.jpg',scale=2);return o
def haze(x0,x1,z0,z1,col,a0,a1,name,arc=False):
    """dezenter Farbverlauf in der Schnittebene: kalte / warme Luft"""
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;n.clear();o=n.new('ShaderNodeOutputMaterial');mx=n.new('ShaderNodeMixShader');t=n.new('ShaderNodeBsdfTransparent');e=n.new('ShaderNodeEmission');e.inputs[0].default_value=(*col,1);e.inputs[1].default_value=.9
    at=n.new('ShaderNodeAttribute');at.attribute_name='al';l.new(at.outputs['Fac'],mx.inputs[0]);l.new(t.outputs[0],mx.inputs[1]);l.new(e.outputs[0],mx.inputs[2]);l.new(mx.outputs[0],o.inputs[0])
    NX,NZ=60,24;v=[];al=[]
    for j in range(NZ+1):
        for i in range(NX+1):
            x=x0+(x1-x0)*i/NX;z=z0+(z1-z0)*j/NZ
            if arc:
                q=math.hypot(x,z);k=(R-.02)/q if q>R-.02 else 1;x*=k;z*=k
            else:z=max(z,ground(x,0)+.004)
            v.append((x,-.012,z));al.append(a0+(a1-a0)*(j/NZ)**.8)
    ob=mesh(name,v,[(j*(NX+1)+i,j*(NX+1)+i+1,(j+1)*(NX+1)+i+1,(j+1)*(NX+1)+i) for j in range(NZ) for i in range(NX)],m);a=ob.data.attributes.new('al','FLOAT','POINT');a.data.foreach_set('value',al);ob.visible_shadow=False
def cylwire(a,b):
    box(((a[0]+b[0])/2,a[1],(a[2]+b[2])/2),(.008,.008,b[2]-a[2]),mat('w',(.1,.1,.1),.5))
def figure(x,y,z):
    hood=mat('hood',(.010,.045,.062),.8,noisebump=.7)
    skin=mat('skin',(.72,.43,.30),.5,sss=.2);wool=mat('wool',(.45,.20,.03),.95,noisebump=1)
    def sp(l,s,m):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=32,location=l);o=bpy.context.object;o.scale=s;o.data.materials.append(m);bpy.ops.object.shade_smooth();return o
    sp((x+.02,y+.02,z-.05),(.21,.23,.15),hood);sp((x,y,z),(.115,.10,.12),skin);sp((x-.045,y,z+.012),(.115,.118,.128),wool);sp((x-.17,y,z+.03),(.05,.05,.05),wool);sp((x+.06,y-.015,z+.105),(.03,.02,.025),skin)
    box((x-.05,y,z-.13),(.42,.4,.13),mat('pil',(.75,.72,.65),.9,noisebump=.5),bev=.05)
def hund(x,y,rot,lie=False,z=None,n=170000,**k):
    d=dog.Dog(n=n,scale=.142,length=.027)
    if lie:d.lie(**k)
    d.place(Matrix.Translation((x,y,ground(x,y)-.012 if z is None else z))@Matrix.Rotation(math.radians(rot),4,'Z'));d.update()
    dog.scarf(d,mat('schal',(.33,.012,.010),.95,noisebump=1.2),*( (.0,float(__import__("os").environ.get("EX",".022"))) if lie else (0,0)));return d
if FILM and not CLIP:
    import film;cam,tg,lens,world,sun=film.setup(globals())
elif W in('hook','clip','s1','s2'):
    FALL=[];WALL=[]
    # naive Version: senkrecht gestapelt, Pulverschnee, bricht zusammen
    for row in range(4):
        n=17
        for i in range(n):
            p=2*math.pi*(i+.5*(row%2))/n
            front=math.cos(p+math.pi/2-.25)
            if front>.35 or(row==1 and front>.0)or(row==2 and front>-.4)or(row==3 and(front>-.72)):
                if CLIP:FALL.append((row,p,2*math.pi/n))
                else:continue
            patch(p+.012,p+2*math.pi/n-.012,lambda u,row=row:.21*row-.02,lambda u,row=row:.21*row+.18,R+random.uniform(-.05,.05),R+T+random.uniform(-.05,.05),lean=0,m=snow);WALL.append((row,p,S.collection.objects[-1]))
            if CLIP and FALL and FALL[-1][1]==p and len(FALL[-1])==3:FALL[-1]=FALL[-1]+(S.collection.objects[-1],)
    for i in range(0 if CLIP else 330):
        a=random.gauss(-math.pi/2+.25,1.0);r=abs(random.gauss(R-.15,.45));r=min(r,2.45);s=random.choice([.03,.04,.05,.06,.08,.1,.14,.2,.27]);lump((r*math.cos(a),r*math.sin(a),ground(r*math.cos(a),r*math.sin(a))+s*.25),s,i)
    e,_=imp('rusted_spade_01',(1.9,-1.75,.52),1);e.rotation_euler=(math.radians(8),math.radians(-14),.6)
    HUND=hund(.08,-3.35,68,n=120000 if CLIP else 170000)
    cam=(.95,-6.3,1.25);tg=(.10,1.2,.86);lens=33
    world=('snowy_field.hdr',1.0);sun=light('SUN',(0,0,5),2.6,(1,.93,.82),.03);sun.rotation_euler=(math.radians(58),0,math.radians(-55))
elif W=='schnitt':
    igloo();tunnel('x');bag((-.98,.86,.075),.0);figure(-1.0,.86,.255);hund(-.02,.30,4,True,z=.045);b=light('AREA',(-.6,-1.6,1.0),5,(1,.74,.5));b.data.size=.8;b.rotation_euler=(math.radians(68),0,0)
    e,_=imp('Lantern_01',(-.25,.62,.92),.8);cylwire((-.25,.62,1.2),(-.25,.62,1.52));light('POINT',(-.25,.50,1.05),15,(1,.5,.2),.06);light('POINT',(-.2,.2,.8),5,(1,.55,.27),.4)
    light('POINT',(1.2,.2,-.1),4,(.12,.38,1),.35);light('POINT',(2.5,.2,-.1),4,(.12,.38,1),.35)
    a=light('AREA',(0,-6,4),90,(.55,.7,1));a.data.size=6;a.rotation_euler=(math.radians(62),0,0);a=light('AREA',(1,-5,-2.2),90,(1,.86,.7));a.data.size=5;a.rotation_euler=(math.radians(90),0,0)
    haze(.52,3.5,-.70,.02,(.03,.22,.85),.62,0,'kalt');haze(-1.55,1.55,.75,1.62,(1,.38,.08),0,.22,'warmluft',True)
    cam=(.2,-8.4,1.25);tg=(.80,0,.98);lens=41
    world=(None,.0);sun=light('SUN',(0,0,5),.35,(.55,.7,1),.02);sun.rotation_euler=(math.radians(50),0,math.radians(30))
else:
    igloo();tunnel('-y');light('POINT',(0,0,.7),110,(1,.5,.2),.25);light('POINT',(0,-1.9,.1),10,(1,.5,.2),.1)
    e,_=imp('Lantern_01',(-1.85,-3.0,ground(-1.85,-3.0)-.01),1.0);light('POINT',(-1.85,-3.0,.36),8,(1,.5,.18),.05)
    hund(-1.10,-2.95,96);a=light('AREA',(-2.8,-5.2,1.6),14,(1,.72,.45));a.data.size=1.2;a.rotation_euler=(Vector((-1.15,-2.8,.4))-Vector((-2.8,-5.2,1.6))).to_track_quat('-Z','Y').to_euler()
    cam=(-2.0,-6.4,1.15);tg=(.12,.6,.98);lens=32
    world=(None,.0);sun=light('SUN',(0,0,5),.55,(.55,.7,1),.02);sun.rotation_euler=(math.radians(52),0,math.radians(-60))
FLK=[]
if night:
    m=mat('flake',(1,1,1),.6,emit=(.8,.88,1),es=.25);bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(0,0,-50));bpy.ops.object.shade_smooth();fl=bpy.context.object;fl.data.materials.append(m)
    for i in range(1100):
        y=random.uniform(-3.5,8)
        if cut and y<0 and random.random()<.75:continue
        x,z=random.uniform(-6,6),random.uniform(.2,7)
        if cut and math.hypot(x,z)<1.95:continue
        o=link(bpy.data.objects.new('f',fl.data));o.location=(x,y,z);o.scale=(random.uniform(.005,.011),)*3;FLK.append((o,x,y,z))
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;n=w.node_tree.nodes;l=w.node_tree.links;bg=n['Background']
if world[0]:
    t=n.new('ShaderNodeTexEnvironment');t.image=bpy.data.images.load(A+world[0]);l.new(t.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=world[1]
else:
    tc=n.new('ShaderNodeTexCoord');sp=n.new('ShaderNodeSeparateXYZ');cr=n.new('ShaderNodeValToRGB');l.new(tc.outputs['Generated'],sp.inputs[0]);l.new(sp.outputs[2],cr.inputs[0]);l.new(cr.outputs[0],bg.inputs[0])
    cr.color_ramp.elements[0].color=(.10,.20,.42,1);cr.color_ramp.elements[1].color=(.008,.02,.07,1);cr.color_ramp.elements[1].position=.55;bg.inputs[1].default_value=.75
c=bpy.data.cameras.new('c');c.lens=lens;c.sensor_fit='HORIZONTAL';c.sensor_width=36*9/16*1.25;co=link(bpy.data.objects.new('c',c));co.location=cam;co.rotation_euler=(Vector(tg)-Vector(cam)).to_track_quat('-Z','Y').to_euler();S.camera=co
S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=SPP;S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.03;S.cycles.use_denoising=True;S.cycles.max_bounces=6;S.cycles.sample_clamp_indirect=6
S.render.resolution_x=1080;S.render.resolution_y=1920;S.render.resolution_percentage=int(SC*100);S.view_settings.look='AgX - Medium High Contrast' ;S.view_settings.exposure=.35 if night else 0
if FILM and NR!=2:
    import film;film.run(globals());sys.exit()
if CLIP:
    import clip;clip.run(globals())
    sys.exit()
S.render.filepath=BASE+f'/{W}.png';t0=time.time();bpy.ops.render.render(write_still=True);print('RENDER',W,round(time.time()-t0),'s',flush=True)
