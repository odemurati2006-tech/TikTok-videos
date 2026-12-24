import os
BASE=os.path.dirname(os.path.abspath(__file__))
import bpy,bmesh,math,random,numpy as np
from mathutils import Vector,Matrix,noise,kdtree
P=BASE+'/dl/jr/dog.blend'
def _mat(name,col,rough=.5,coat=0,sheen=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Coat Weight'].default_value=coat;return m
class Dog:
    """Kopf zeigt nach -x, Pfoten bei z=0 (nach Skalierung), Fell als Haarkurven, die der Verformung folgen"""
    def __init__(s,n=110000,scale=.118,length=.024,seed=3):
        with bpy.data.libraries.load(P) as(a,b):b.objects=['Dog','Dog RIG']
        s.o,s.r=b.objects;S=bpy.context.scene.collection
        for q in(s.o,s.r):S.objects.link(q)
        s.root=bpy.data.objects.new('hundroot',None);S.objects.link(s.root);s.r.parent=s.root;s.off=0;s.lift=None;s.scf=None
        s.scale=scale;s.len=length;me=s.o.data;names=[m.name for m in me.materials]
        bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table();seen=set()
        for v in list(bm.verts):
            if v.index in seen:continue
            st=[v];seen.add(v.index);c=[]
            while st:
                q=st.pop();c.append(q)
                for e in q.link_edges:
                    w=e.other_vert(q)
                    if w.index not in seen:seen.add(w.index);st.append(w)
            ms={names[f.material_index] for q in c for f in q.link_faces}
            if len(c)==74 or ms=={'Dog Eye White'}:
                for q in c:q.tag=True
            if ms=={'Dog Eye Black'}:
                m=sum((q.co for q in c),Vector())/len(c)
                for q in c:q.co=m+(q.co-m)*1.75+Vector((.045,0,-.02))
            if len(c)==36:
                sd=1 if c[0].co.y>0 else -1;top=max(q.co.z for q in c);m=sum((q.co for q in c),Vector())/len(c)
                for q in c:
                    f=(top-q.co.z);q.co=Vector((m.x+(q.co.x-m.x)*1.35-.10*f,q.co.y+sd*(.05+.10*f),top+.03-f*1.75))
        bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.tag],context='VERTS')
        for f in bm.faces:f.smooth=True
        bm.to_mesh(me);bm.free()
        sk=_mat('haut',(.62,.52,.44),.7);br=_mat('hautb',(.16,.06,.02),.7);eye=_mat('auge',(.006,.003,.002),.05,1)
        for i,k in enumerate(names):me.materials[i]={'Dog Eye White':eye,'Dog Eye Black':eye,'Dog White':sk,'Brown':br}[k]
        m=s.o.modifiers.new('sub','SUBSURF');m.levels=m.render_levels=2
        s.names=names
        # Lider: Formschluessel 'zu' macht aus den Augen einen Schlitz
        ei={i for p in me.polygons if names[p.material_index]=='Dog Eye Black' for i in p.vertices};s.o.shape_key_add(name='Basis',from_mix=False) if not me.shape_keys else 0;zk=s.o.shape_key_add(name='zu',from_mix=False)
        for sd in(1,-1):
            q=[i for i in ei if me.vertices[i].co.y*sd>0]
            if not q:continue
            m=sum((me.vertices[i].co for i in q),Vector())/len(q)
            for i in q:
                v=me.vertices[i].co-m;zk.data[i].co=m+Vector((v.x*1.02,v.y*1.15,v.z*.16-.045+.9*(abs(v.y)*1.15)**1.5))
        s.zu=zk;zk.value=0
        # Nase
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20);s.nose=bpy.context.object;s.nose.name='nase';s.nose.data.materials.append(_mat('nase',(.012,.010,.010),.28,.5))
        for p in s.nose.data.polygons:p.use_smooth=True
        for v in s.nose.data.vertices:
            v.co.y*=1.25+.25*v.co.z;v.co.z*=.85
        s.rng=np.random.default_rng(seed);s.n=n;s.world=Matrix();s.first=True
        s.hc=bpy.data.hair_curves.new('fell');s.ho=bpy.data.objects.new('fell',s.hc);S.objects.link(s.ho);s.ho.data.materials.append(s.hairmat());s.K=5
        s.hc.add_curves([s.K]*n)
    def hairmat(s):
        m=bpy.data.materials.new('haar');m.use_nodes=True;t=m.node_tree;nn=t.nodes;b=nn['Principled BSDF'];a=nn.new('ShaderNodeAttribute');a.attribute_name='farbe'
        t.links.new(a.outputs['Color'],b.inputs['Base Color']);b.inputs['Roughness'].default_value=.55;b.inputs['Specular IOR Level'].default_value=.35;return m
    def ev(s):
        dg=bpy.context.evaluated_depsgraph_get();o=s.o.evaluated_get(dg);me=o.to_mesh();me.calc_loop_triangles()
        nv=len(me.vertices);co=np.empty(nv*3,np.float32);me.vertices.foreach_get('co',co);co=co.reshape(-1,3)
        no=np.empty(nv*3,np.float32);me.vertices.foreach_get('normal',no);no=no.reshape(-1,3)
        nt=len(me.loop_triangles);tr=np.empty(nt*3,np.int32);me.loop_triangles.foreach_get('vertices',tr);tr=tr.reshape(-1,3)
        mi=np.empty(nt,np.int32);me.loop_triangles.foreach_get('material_index',mi);o.to_mesh_clear();return co,no,tr,mi
    def place(s,M):
        s.world=M;s.base=M@Matrix.Scale(s.scale,4);s.root.matrix_world=s.base@Matrix.Translation((0,0,s.off))@Matrix.Rotation(-math.pi/2,4,'Z')
    def update(s,wind=0,t=0):
        if s.first:
            s.r.data.pose_position='REST';bpy.context.view_layer.update();rest,no,tr,mi=s.ev();s.rest=rest
            W=np.array(s.base.inverted()@s.o.matrix_world);z=(rest@W[:3,:3].T+W[:3,3])[:,2].min();s.off=-float(z);s.place(s.world);s.r.data.pose_position='POSE'
            body=np.isin(mi,[i for i,k in enumerate(s.names) if k in('Dog White','Brown')])
            a=rest[tr];cen=a.mean(1);area=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)
            w=area*body*(1+2.2*(cen[:,0]<.1));nx=rest[:,0].min();nose=(cen[:,0]<nx+.22)&(cen[:,2]>.62);w[nose]=0
            s.ti=s.rng.choice(len(tr),s.n,p=w/w.sum());u=s.rng.random((s.n,2));f=u.sum(1)>1;u[f]=1-u[f];s.ba=np.c_[1-u.sum(1),u].astype(np.float32)
            p=(rest[tr[s.ti]]*s.ba[...,None]).sum(1);s.rp=p
            brown=mi[s.ti]==s.names.index('Brown')
            # weiche Fleckenränder: Farbe vom leicht verschobenen Nachbarn
            kd=kdtree.KDTree(len(cen));[kd.insert(c,i) for i,c in enumerate(cen)];kd.balance()
            jit=p+s.rng.normal(0,.045,(s.n,3));br=np.array([mi[kd.find(q)[1]]==s.names.index('Brown') for q in jit])
            saddle=np.array([noise.noise(Vector((q[0]*.75+4,q[1]*.9,q[2]*.8)))+.35*noise.noise(Vector(q*2.6)) for q in p]);br|=(saddle>.26)&(p[:,0]>.4)&(p[:,2]>-1.3)
            var=s.rng.normal(1,.13,(s.n,1));cb=np.array([[.135,.055,.020]]);cw=np.array([[.80,.74,.65]])
            s.col=np.clip(np.where(br[:,None],cb,cw)*var,0,1)
            x,z=p[:,0],p[:,2];L=np.ones(s.n);L[(x<-.35)]=.42;L[(x<-1.0)]=.25;L[z<-1.9]=.55;L[z<-2.8]=.35;L[(x>4.2)]=1.5
            L*=1+.45*((x>.1)&(x<1.4)&(z<.6)&(z>-1.6));s.L=L*s.rng.uniform(.65,1.15,s.n)
            s.rand=s.rng.normal(0,1,(s.n,3)).astype(np.float32)
            clump=s.rng.choice(s.n,s.n//26);kc=kdtree.KDTree(len(clump));[kc.insert(p[c],int(c)) for c in clump];kc.balance();s.cl=np.array([kc.find(q)[1] for q in p])
            s.ni=int(np.argmin(np.where((rest[:,2]>.55)&(np.abs(rest[:,1])<.2),rest[:,0],99)))
        bpy.context.view_layer.update();co,no,tr,mi=s.ev();s.root.matrix_world=s.base@Matrix.Translation((0,0,s.off))@Matrix.Rotation(-math.pi/2,4,'Z');bpy.context.view_layer.update();W=np.array(s.base.inverted()@s.o.matrix_world);co=co@W[:3,:3].T+W[:3,3];no=no@np.linalg.inv(W[:3,:3]);no/=np.linalg.norm(no,axis=1,keepdims=True)
        if s.first:s.first=False;print('Hund',co.min(0)*s.scale,co.max(0)*s.scale)
        s.co=co
        if s.lift is None:s.lift=-float(co[:,2].min())+.03
        co=co+np.array([0,0,s.lift]);s.co=co
        T=tr[s.ti];p=(co[T]*s.ba[...,None]).sum(1)
        if not hasattr(s,'L2'):
            zz=p[:,2]*s.scale;s.L2=np.where(zz<.05,.32,np.where(zz<.13,.55,np.where(zz<.2,.7,1.)))
            sn=s.rp[:,0]<-.62;zm=.985+.10*np.clip((s.rp[:,0]+1.35)/.7,0,1)-.05*np.abs(s.rp[:,1]);mu=sn&(np.abs(s.rp[:,2]-zm)<.022);s.col[mu]=[.02,.012,.01];s.L2=np.where(mu,s.L2*.4,s.L2)
            hd=(s.rp[:,0]<-.1);print('schnauze z',s.rp[s.rp[:,0]<-1.1][:,2].min(),s.rp[s.rp[:,0]<-1.1][:,2].max())
            pass
        n=(no[T]*s.ba[...,None]).sum(1);n/=np.linalg.norm(n,axis=1,keepdims=True)
        bw=np.array([1.0,0,-.55]);g=bw-(n@bw)[:,None]*n;d=g*1.0+n*.42+s.rand*.13;d/=np.linalg.norm(d,axis=1,keepdims=True)
        ln=(s.L*s.L2*s.len/s.scale)[:,None];K=s.K;pts=np.empty((s.n,K,3),np.float32)
        for k in range(K):
            f=k/(K-1);pts[:,k]=p-n*.01+(d*f+n*(.18*f*(1-f))+np.array([0,0,-.16])*f*f)*ln
        tip=pts[s.cl];
        for k in range(1,K):
            f=k/(K-1);pts[:,k]+=(tip[:,k]-pts[:,k])*.38*f
        s.hc.attributes['position'].data.foreach_set('vector',pts.ravel())
        if 'radius' not in s.hc.attributes:s.hc.attributes.new('radius','FLOAT','POINT')
        s.hc.attributes['radius'].data.foreach_set('value',np.tile(np.array([1,.95,.8,.55,.12])*.00042/s.scale,s.n).astype(np.float32))
        if 'farbe' not in s.hc.attributes:
            a=s.hc.attributes.new('farbe','FLOAT_COLOR','CURVE');a.data.foreach_set('color',np.c_[s.col,np.ones(s.n)].astype(np.float32).ravel())
        s.root.matrix_world=s.base@Matrix.Translation((0,0,s.off+s.lift))@Matrix.Rotation(-math.pi/2,4,'Z')
        s.hc.update_tag();s.ho.matrix_world=s.base
        c=co[s.ni];s.nose.matrix_world=s.base@Matrix.Translation(Vector(c)+Vector((.09,0,.04)))@Matrix.Scale(.145,4)
    def mv(s,name,d):
        b=s.r.pose.bones[name];b.location=b.bone.matrix_local.to_3x3().inverted()@Vector(d)
    def rot(s,name,ax,deg):
        """Drehung um Achse im Skelettraum (x=quer, y=längs, z=hoch)"""
        b=s.r.pose.bones[name];R=Matrix.Rotation(math.radians(deg),3,Vector(ax));L=b.bone.matrix_local.to_3x3();b.rotation_mode='QUATERNION';b.rotation_quaternion=(L.inverted()@R@L).to_quaternion()
    def lie(s,look=(0,0,0)):
        dz=-1.95;s.mv('sacrum',(0,0,dz-.25));s.mv('back-IK',(0,0,dz));s.mv('Head-IK',(look[0],-.1+look[1],dz-.55+look[2]))
        for k,q in(('L',1),('R',-1)):
            s.mv('front Leg IK.'+k,(.02*q,-1.5,-.02));s.mv('back IK.'+k,(.35*q,-1.2,0))
    def bone(s,name,rot=None,loc=None):
        b=s.r.pose.bones[name]
        if rot:b.rotation_mode='XYZ';b.rotation_euler=[math.radians(q) for q in rot]
        if loc:b.location=loc
def scarf(d,mat,drop=0,ex=0,kipp=0,hals=0):
    """roter Strickschal um den Hals"""
    bpy.context.view_layer.update();P_=d.r.pose.bones;RM=d.root.matrix_world@d.r.matrix_basis
    H=RM@P_['neck base'].head;T=RM@P_['neck Top'].tail;ax=(T-H).normalized()
    if d.scf is None:
        co=d.co*d.scale;w=np.array([list(d.base.to_quaternion()@Vector(x)+d.base.translation) for x in co]);t=(w-np.array(H))@np.array(ax);L=(T-H).length
        rp=d.rest;k=(np.abs(t-L*.52)<L*.10)&(rp[:,0]>-.35)&(np.linalg.norm(w-np.array(H.lerp(T,.52)),axis=1)<.13);m=w[k];c=Vector(m.mean(0));rad=np.percentile(np.linalg.norm((m-m.mean(0))-((m-m.mean(0))@np.array(ax))[:,None]*np.array(ax),axis=1),80);d.scf=(ax.to_track_quat('Z','X').inverted()@(c-H),float(rad));print('schal r',rad,k.sum())
    c=H+ax.to_track_quat('Z','X')@d.scf[0]
    d.ax0=.93
    lo=min(float(__import__("os").environ.get("LO",".55")),max(0,d.ax0-ax.z));c=c-ax*(.09*lo)-Vector((0,0,.10*lo));print('schal neig',round(lo,2))
    c=c+Vector((0,0,-drop));d.scf=(d.scf[0],d.scf[1]+ex) if ex else d.scf
    if kipp:   # liegender Hund: Schal rutscht auf die Schultern und liegt flacher
        c=c-ax*(T-H).length*hals;ax=(ax*(1-kipp)+Vector((0,0,1))*kipp).normalized()
    q=ax.to_track_quat('Z','X').to_matrix().to_4x4();v=[];f=[];NU,NV=160,24
    for i in range(NU):
        u=2*math.pi*i/NU;R0=d.scf[1]+.010+.004*math.sin(3*u)
        for j in range(NV):
            w=2*math.pi*j/NV;rr=.017*(1+.10*math.sin(w*6+u*20));zz=.030*math.sin(w)*(1+.12*math.sin(u*2+1))+.008*math.sin(u*2)
            v.append(c+(q@Vector(((R0+rr*math.cos(w))*math.cos(u)*1.12,(R0+rr*math.cos(w))*math.sin(u),zz))))
        for j in range(NV):f.append((i*NV+j,((i+1)%NU)*NV+j,((i+1)%NU)*NV+(j+1)%NV,i*NV+(j+1)%NV))
    me=bpy.data.meshes.new('schal');me.from_pydata([tuple(x) for x in v],[],f);o=bpy.data.objects.new('schal',me);bpy.context.scene.collection.objects.link(o);me.materials.append(mat)
    for p in me.polygons:p.use_smooth=True
    return o
if __name__=='__main__':
    import sys
    bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;d=Dog();(d.lie() if len(sys.argv)>1 else 0);d.place(Matrix());d.update();scarf(d,_mat('sch',(.42,.02,.015),.9))
    print('nase',d.rest[d.ni]);
    bpy.ops.mesh.primitive_plane_add(size=20);bpy.context.object.data.materials.append(_mat('b',(.8,.83,.87)))
    w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.5,.6,.8,1);w.node_tree.nodes['Background'].inputs[1].default_value=.6
    l=bpy.data.lights.new('s','SUN');l.energy=3.5;l.angle=.05;o=bpy.data.objects.new('s',l);S.collection.objects.link(o);o.rotation_euler=(.8,-.6,0)
    c=bpy.data.cameras.new('c');c.lens=50;co=bpy.data.objects.new('c',c);S.collection.objects.link(co);S.camera=co;S.render.engine='CYCLES';S.cycles.samples=40;S.cycles.use_denoising=True;S.render.resolution_x=640;S.render.resolution_y=560;S.view_settings.look='AgX - Medium High Contrast'
    for i,(cp,t) in enumerate([((-1.5,-1.3,.6),(.0,0,.3)),((-1.35,-.5,.62),(-.45,0,.5))]):
        co.location=cp;co.rotation_euler=(Vector(t)-Vector(cp)).to_track_quat('-Z','Y').to_euler();S.render.filepath=BASE+f'/d{i}.png';bpy.ops.render.render(write_still=True)
