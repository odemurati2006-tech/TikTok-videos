"""Alle Szenen des Iglu-Films ausser dem Einsturz (clip.py). Aufruf ueber scene.py s1..s16"""
import os
BASE=os.path.dirname(os.path.abspath(__file__))
import bpy,bmesh,math,random,time
from mathutils import Vector,Matrix,noise
import dog
FPS=24
# Szene -> Bilder; Laengen folgen dem Sprechertext (rund 2,4 Woerter je Sekunde)
PLAN=[(1,149),(2,96),(3,139),(4,120),(5,168),(6,77),(7,110),(8,77),(9,139),(10,91),(11,115),(12,101),(13,120),(14,82),(15,67),(16,106)]
D=dict(PLAN);G={};X={}
def ss(a,b,q):
    q=min(1,max(0,(q-a)/(b-a)));return q*q*(3-2*q)
def lerp(a,b,k):return Vector(a).lerp(Vector(b),k)
def ob(name,me,m=None):
    o=bpy.data.objects.new(name,me);G['S'].collection.objects.link(o)
    if m:me.materials.append(m)
    return o
def piv(c,off=(0,0,0),rot=(0,0,0),s=1):
    """Block bewegen, dessen Netz schon in Weltkoordinaten liegt"""
    from mathutils import Euler
    c=Vector(c);return Matrix.Translation(c+Vector(off))@Euler(rot).to_matrix().to_4x4()@Matrix.Scale(s,4)@Matrix.Translation(-c)
def mitte(o):
    v=[x.co for x in o.data.vertices];return sum(v,Vector())/len(v)
def show(o,on):o.hide_render=not on
def klotz(c,s,m=None):
    c=Vector(c);return G['patch'](0,1,None,None,0,1,m=m or G['block'],Pf=lambda u,q,r:c+Vector(((u-.5)*s[0],(r-.5)*s[1],(q-.5)*s[2])))
# --- Schneestaub
class Staub:
    def __init__(s,seed=1):
        s.r=random.Random(seed);bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(0,0,-50));s.me=bpy.context.object.data;s.me.materials.append(G['snow']);s.p=[]
    def wolke(s,t,c,n=10,v=.8,up=1.,gr=(.004,.014),spread=.12,dir=(0,0,0),boden=.02):
        r=s.r
        for _ in range(n):
            o=ob('st',s.me);o.scale=(r.uniform(*gr),)*3
            a=r.uniform(0,6.283);q=r.uniform(.2,1)*v
            s.p.append((o,t+r.uniform(0,3),Vector(c)+Vector([r.uniform(-spread,spread) for _ in range(3)]),Vector((q*math.cos(a),q*math.sin(a),r.uniform(.1,1)*up))+Vector(dir),boden))
    def bild(s,f):
        for o,t0,c,v,b in s.p:
            t=(f-t0)/FPS;show(o,0<=t<2.2)
            if t>=0:
                k=(1-math.exp(-2.2*t))/2.2;z=max(b,c.z+v.z*k-2.4*t*t);o.location=(c.x+v.x*k,c.y+v.y*k,z)
# --- Hund
def pose(d,f,shock=0,zitter=0,tilt=0,wag=1,look=(0,0,0),liegt=False,zu=0,atem=1,kopf=None):
    """look: Kopf quer / laengs / hoch in Skelett-Einheiten"""
    br=.03*math.sin(f*.33)*atem;tr=.035*math.sin(f*2.4)*max(shock,zitter)
    d.zu.value=zu;b=bpy.data.materials['auge'].node_tree.nodes['Principled BSDF'].inputs;b['Coat Weight'].default_value=1-zu;b['Roughness'].default_value=.05+.9*zu;b['Specular IOR Level'].default_value=.5*(1-zu)
    if liegt:
        br=.05*math.sin(f*.13)*atem
        d.lie();dz=-1.95
        d.mv('sacrum',(tr,0,dz-.25+br));d.mv('back-IK',(tr,0,dz+br*1.2));d.mv('Head-IK',(look[0]+tr*1.3,-.1+look[1],dz-.55+look[2]+br*.7))
    else:
        d.mv('sacrum',(tr,.18*shock,-.55*shock+br*.5));d.mv('back-IK',(tr,.18*shock,-.75*shock+br));d.mv('Head-IK',(look[0]+tr+.25*tilt,.55*shock+look[1],-1.05*shock+br+look[2]+.1*tilt))
    d.rot('Head',(0,1,0),16*tilt)
    if kopf:                       # zusaetzlich nicken (x) / drehen (z)
        b=d.r.pose.bones['Head'];L=b.bone.matrix_local.to_3x3();R=(Matrix.Rotation(math.radians(kopf[2]),3,'Z')@Matrix.Rotation(math.radians(kopf[0]),3,'X')@Matrix.Rotation(math.radians(16*tilt+kopf[1]),3,'Y'));b.rotation_mode='QUATERNION';b.rotation_quaternion=(L.inverted()@R@L).to_quaternion()
    d.rot('sacrum.001',(0,1,0),20*math.sin(f*.95)*wag);d.rot('sacrum.002',(0,1,0),14*math.sin(f*.95-.6)*wag)
def fertig(d):
    d.update();old=bpy.data.objects.get('schal');m=X.get('sm') or old.data.materials[0];X['sm']=m
    if old:bpy.data.objects.remove(old)
    dog.scarf(d,m,drop=X.get('drop',0),kipp=X.get('kipp',0),hals=X.get('hals',0))
def setz(d,x,y,rot,z=None):
    z=G['ground'](x,y)-.012 if z is None else z
    d.place(Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(rot),4,'Z'))
def trab(d,t):
    """Beine im Trab, t in Schritten"""
    for n,ph in(('front Leg IK.L',0),('back IK.R',.05),('front Leg IK.R',.5),('back IK.L',.55)):
        q=(t+ph)%1
        if q<.5:y=-.75+3.0*q;z=0      # Standphase: Fuss wandert nach hinten
        else:w=(q-.5)*2;y=.75-1.5*w;z=.55*math.sin(math.pi*w)
        d.mv(n,(0,y,z))
# --- Luftschichten in der Schnittebene
class Luft:
    def __init__(s,name,x0,x1,z0,z1,col,arc=False,st=.9):
        G['haze'](x0,x1,z0,z1,col,.0,.0,name,arc);s.o=bpy.data.objects[name];X['ln']=X.get('ln',0)+1;s.o.location.y=-.006*X['ln'];s.me=s.o.data;s.base=[v.co.copy() for v in s.me.vertices]
    def bild(s,al,pos=None):
        s.me.attributes['al'].data.foreach_set('value',[max(0,min(.9,al(v))) for v in s.base])
        if pos:
            for v,b in zip(s.me.vertices,s.base):v.co=pos(b)
        s.me.update()
def leucht(name,col,es):return G['mat'](name,col,.6,emit=col,es=es)
class Punkte:
    """kleine leuchtende Luftteilchen auf Bahnen (fn(i,u)->Ort, u=0..1)"""
    def __init__(s,n,mat,fn,seed=1,per=(40,80),gr=(.008,.018),stretch=1):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(0,0,-50));me=bpy.context.object.data;me.materials.append(mat);r=random.Random(seed);s.fn=fn;s.p=[(ob('pk',me),r.random(),r.uniform(*per),r.uniform(*gr),r.random()*999) for _ in range(n)];s.st=stretch
        for o,*_ in s.p:o.visible_shadow=False
    def bild(s,f,staerke=1):
        for i,(o,p0,per,g,sd) in enumerate(s.p):
            q=f/per+p0;u=q%1;a=s.fn(sd+int(q)*17.3,u);on=a is not None and (i/len(s.p))<staerke;show(o,on)
            if not on:continue
            k=math.sin(math.pi*u)**.5;o.location=a
            if s.st>1:
                b=s.fn(sd+int(q)*17.3,min(1,u+.02)) or a;v=Vector(b)-Vector(a)
                if v.length>1e-5:o.rotation_mode='QUATERNION';o.rotation_quaternion=v.to_track_quat('X','Z');o.scale=(g*s.st*k,g*k,g*k);continue
            o.scale=(g*k,)*3
# --- Werkzeuge
def saege():
    e=ob('saege',None);L=.62;v=[];n=40
    for i in range(n+1):
        x=L*i/n;w=.115-.05*i/n;z=.012 if i%2 else 0
        for y in(-.0025,.0025):v+=[(x,y,w),(x,y,z)]
    f=[]
    for i in range(n):
        a=4*i;b=a+4;f+=[(a,a+1,b+1,b),(a+2,b+2,b+3,a+3),(a,b,b+2,a+2),(a+1,a+3,b+3,b+1)]
    f+=[(0,2,3,1),(4*n,4*n+1,4*n+3,4*n+2)]
    b=G['mesh']('blatt',v,f,G['mat']('stahl',(.55,.58,.62),.28,metal=1));b.parent=e
    h=G['mat']('griff',(.42,.17,.05),.45,noisebump=.25)
    for c,s,r in(((-.055,0,.065),(.035,.034,.17),(0,.25,0)),((-.012,0,.135),(.12,.034,.035),(0,.1,0)),((-.02,0,.0),(.1,.034,.032),(0,-.1,0))):
        o=G['box'](c,s,h,rot=r,bev=.012);o.parent=e
    return e
def kam(a,b,k,ta,tb,lens=None,wackel=0,f=0):
    c=G['co'];c.location=lerp(a,b,k);t=lerp(ta,tb,k)
    if wackel:c.location+=Vector((noise.noise(Vector((f*.9,0,0))),0,noise.noise(Vector((0,f*.9,0)))))*wackel
    c.rotation_euler=(t-c.location).to_track_quat('-Z','Y').to_euler()
    if lens:c.data.lens=lens
SUN=lambda e,col,rx,rz,s=.03:(lambda o:(setattr(o,'rotation_euler',(math.radians(rx),0,math.radians(rz))),o)[1])(G['light']('SUN',(0,0,5),e,col,s))
TAG=('snowy_field.hdr',1.0);NACHT=(None,0)
# =================================================== Aufbau
def setup(g):
    G.update(g);nr=G['NR'];return globals()[f'bau{nr}']()
def spaten(loc,rot):
    e,_=G['imp']('rusted_spade_01',loc,1.35);e.rotation_euler=rot;return e
# ---- 3 Bloecke saegen
def bau3():
    X['st']=Staub(3);X['bank']=[];w,h,t=.60,.36,.42;X['dim']=(w,h,t)
    for j in range(2):
        for i in range(7):X['bank'].append((klotz((-2.62+w*i,-.55+t*j,h/2-.02),(w-.004,t-.004,h)),i,j))
    klotz((-1.0,1.1,h/2-.08),(6.2,1.6,h));klotz((-4.0,-.2,h/2-.02),(2.0,1.6,h))
    X['stapel']=[klotz((1.42,.62,.16),(w,t,h)),klotz((2.06,.66,.16),(w,t,h))]
    X['s']=saege();X['kerbe']=[G['box']((0,0,0),(1,1,1),G['mat']('kerbe',(.10,.17,.28),.9)) for _ in range(3)]
    # die drei vordersten Bloecke von rechts: Zielorte
    fr=[b for b in X['bank'] if b[2]==0];X['cut']=[fr[-1][0],fr[-2][0],fr[-3][0]];X['xk']=[-2.62+w*i-w/2 for i in(6,5,4)]
    X['T']=[(6,40,46,64),(58,88,92,110),(104,130,134,150)];X['ziel']=[(1.42,.62,.52),(2.06,.66,.52),(1.74,.62,.88)]
    for (a,b,c,e),xk,z in zip(X['T'],X['xk'],X['ziel']):
        for q in range(a,b,2):X['st'].wolke(q,(xk,-.76,.30-.3*(q-a)/(b-a)),5,.35,.5,(.004,.012),.03,(0,-.45,0))
        X['st'].wolke(e-1,(z[0],z[1]-.2,z[2]-.18),16,.7,.4)
    X['hund']=G['hund'](.55,-1.55,20,n=150000)
    s=SUN(3.0,(1,.90,.76),62,-50);return (-1.7,-4.6,1.35),(.2,0,.4),33,TAG,s
def bild3(f):
    w,h,t=X['dim'];sg=X['s'];akt=0
    for i,((a,b,c,e),xk,z,o,k) in enumerate(zip(X['T'],X['xk'],X['ziel'],X['cut'],X['kerbe'])):
        m0=X.setdefault('m%d'%i,mitte(o));q=ss(a,b,f)
        k.scale=(.012,.36*min(1,q*3)+.01,max(.001,h*q));k.location=(xk,-.55,h-.018-h*q/2+.004);show(k,a<f<c+3)
        u=ss(c,e,f);off=(Vector(z)-m0)*u+Vector((.05*ss(b,c,f),0,.55*math.sin(math.pi*min(1,u))));o.matrix_world=piv(m0,off,(0,.12*math.sin(math.pi*u),.25*math.sin(math.pi*u)))
        if f>=a-8:akt=i
    a,b,c,e=X['T'][akt];xk=X['xk'][akt];q=ss(a,b,f);ein=1-ss(a-8,a,f)*1;aus=ss(b+1,b+7,f) if akt<2 else 0
    strich=.13*math.sin((f-a)*.85)*(1 if a<=f<=b else 0)
    # Blatt in der y-z-Ebene, Griff zur Kamera
    sg.scale=(1.3,)*3;sg.rotation_euler=(0,math.radians(-14+8*q),math.radians(90));sg.location=(xk,-1.02+strich,h+.05-.33*q+.45*max(ein,aus));X['st'].bild(f)
    setz(X['hund'],1.50,-1.05,14);pose(X['hund'],f,look=(-.5+.10*math.sin(f*.85) if a<=f<=b else .5,0,-.12-.3*q*(a<=f<=b)),wag=.8);fertig(X['hund'])
    k=f/D[3];kam((-.75,-3.05,1.30),(-.30,-3.45,1.15),ss(0,1,k),(.72,-.5,.26),(.72,-.3,.34))
# ---- 4 gerader Turm
def bau4():
    P=G['patch'];R,T=G['R'],G['T'];X['w']=[];X['st']=Staub(4);r=random.Random(3);N=17
    for row in range(7):
        for i in range(N):
            p=2*math.pi*(i+.5*(row%2))/N;t0=-99 if row<3 else (row-3)*17+i-6
            o=P(p+.010,p+2*math.pi/N-.010,lambda u,row=row:.21*row-.02,lambda u,row=row:.21*row+.18,R+r.uniform(-.015,.015),R+T+r.uniform(-.015,.015),lean=0);X['w'].append((o,mitte(o),t0,p))
            if t0>=0 and i%2==0:X['st'].wolke(t0+7,mitte(o)-Vector((0,0,.17)),4,.4,.3)
    X['dach']=klotz((0,0,3.0),(.62,.42,.27));X['st'].wolke(103,(.66,.35,.1),40,1.4,1.2,(.006,.02),.2)
    X['hund']=G['hund'](-.25,-.1,70,n=130000)
    s=SUN(3.0,(1,.90,.76),40,-50);return (0,-6.4,1.3),(0,0,1),30,TAG,s
def bild4(f):
    for o,c,t0,p in X['w']:
        k=ss(t0-1,t0+7,f);show(o,f>=t0-1);o.matrix_world=piv(c,(.35*(1-k)*math.cos(p),.35*(1-k)*math.sin(p),.8*(1-k)),(.25*(1-k),.2*(1-k),0))
    # Dachblock schwebt ueber dem Loch, findet keinen Halt und faellt hinein
    q=ss(62,80,f);fall=max(0,min(1,(f-91)/12));z=lerp((1.3,-1.2,3.9),(.1,.1,2.75),q);z.z+=.03*math.sin(f*.5);z=z.lerp(Vector((.66,.35,.13)),fall*fall)
    if f>103:z.z+=.06*abs(math.sin((f-103)*.6))*math.exp(-(f-103)*.25)
    show(X['dach'],f>=60);X['dach'].matrix_world=piv((0,0,3.0),z-Vector((0,0,3.0)),(.9*fall*fall-(.75*fall if fall>=1 else 0),.12*math.sin(f*.45)*(1-fall),.4*fall));X['st'].bild(f)
    sh=ss(96,102,f)*(1-ss(110,119,f)*.6)
    setz(X['hund'],-.28,-.1,75);pose(X['hund'],f,shock=.75*sh,look=(.0+.7*sh,.25,.55*(1-sh)),kopf=(-26*(1-sh),0,0),wag=1-sh);fertig(X['hund'])
    k=ss(12,84,f);a=lerp((-1.2,-6.6,1.2),(-.9,-5.0,3.6),min(1,k*2));b=lerp((-.9,-5.0,3.6),(-.15,-2.75,5.6),max(0,k*2-1));p=a.lerp(b,k)
    kam(p,p,0,lerp((0,0,1.0),(0,.05,.75),k),(0,0,0),30)
# ---- 5 Spirale
def bau5():
    random.seed(4);G['igloo'](schale=False,schluss=False);X['b']=[];X['st']=Staub(5);X['keil']=[];P=G['patch'];R,T,DT=G['R'],G['T'],G['DT'];I=G['IGL']
    erste=[b for b in I if b[1]<2*math.pi-.05];rest=[b for b in I if b[1]>=2*math.pi-.05];n=len(rest)
    for o,ph,dph,th in erste:
        X['b'].append((o,mitte(o),-99,ph));hi=lambda u,ph=ph,d=dph:(ph+d*u)/(2*math.pi)*DT+DT*.45
        if ph+dph<2*math.pi-.25:
            k=P(ph+.01,ph+dph-.01,lambda u:hi(u)-.004,lambda u:DT*1.42,R+.005,R+T-.005);X['keil'].append((k,mitte(k),8+44*ph/(2*math.pi),ph+dph/2))
    for i,(o,ph,dph,th) in enumerate(rest):
        t0=56+98*(i/n)**.92;X['b'].append((o,mitte(o),t0,ph))
        if i%2==0:X['st'].wolke(t0+7,mitte(o),4,.4,.3)
    for k,c,t0,p in X['keil']:X['st'].wolke(t0,c,8,.6,.6)
    X['s']=saege();X['hund']=G['hund'](-1.55,-3.1,100,n=150000)
    s=SUN(3.0,(1,.86,.68),64,-52);return (0,-6,2),(0,0,.8),32,TAG,s
def bild5(f):
    R,T,DT=G['R'],G['T'],G['DT']
    for o,c,t0,p in X['b']:
        k=ss(t0-1,t0+7,f);show(o,f>=t0-1);n=c.normalized();o.matrix_world=piv(c,n*.75*(1-k)+Vector((0,0,.35*(1-k))),(.3*(1-k),0,.35*(1-k)))
    for o,c,t0,p in X['keil']:
        t=(f-t0)/FPS;show(o,t<.95)
        if t>0:n=Vector((math.cos(p),math.sin(p),0));o.matrix_world=piv(c,n*1.5*t+Vector((0,0,max(-c.z+.06,.9*t-4.2*t*t))),(3*t,2*t,0),max(.05,1-max(0,t-.55)*2.3))
        else:o.matrix_world=Matrix()
    # Saege faehrt die Schraege entlang
    ph=2*math.pi*(f-8)/44;sg=X['s'];show(sg,True);ph=min(5.95,max(-.1,ph));th=ph/(2*math.pi)*DT+DT*.45;w=math.sin(f*1.1)*.07;r=R+T+.30-w;weg=ss(50,60,f)
    sg.location=(r*math.cos(ph),r*math.sin(ph),(R+T/2)*math.sin(th)-.01+1.6*weg);sg.rotation_euler=(math.radians(84),0,ph+math.pi)
    for c in sg.children:show(c,f<62)
    X['st'].bild(f);blick=ss(52,62,f)
    a=(f-56)/98*5.2*2*math.pi;setz(X['hund'],-.62,-3.15,125);pose(X['hund'],f,look=(.35*math.sin(f*.12),0,.15+.45*ss(60,150,f)),kopf=(-14*ss(60,150,f),0,0),wag=1);fertig(X['hund'])
    k=ss(0,1,f/D[5]);w=math.radians(-112+25*k);r=6.0-.1*k;p=(r*math.cos(w),r*math.sin(w),1.7+1.2*k);kam(p,p,0,(.12-.12*k,-.5,.55+.25*k),(0,0,0),32)
# ---- 6 Schlussstein
def bau6():
    random.seed(4);X['stein']=G['igloo'](schale=False);X['c']=mitte(X['stein']);X['st']=Staub(6)
    for a in range(26):X['st'].wolke(41,(.42*math.cos(a/26*6.283),.42*math.sin(a/26*6.283),1.88),6,.9,.7,(.004,.013),.05,(.5*math.cos(a/26*6.283),.5*math.sin(a/26*6.283),0),boden=-9)
    X['hund']=G['hund'](-1.75,-3.0,120,n=130000)
    s=SUN(3.2,(1,.76,.50),72,-58);return (1.7,-3.9,3.5),(0,0,1.6),34,TAG,s
def bild6(f):
    k=ss(2,40,f);k2=k*k;o=X['stein'];h=1.15*(1-k2);o.matrix_world=piv(X['c'],(.25*(1-k),-.15*(1-k),h),(.22*math.sin(f*.28)*(1-k),.18*math.cos(f*.24)*(1-k),1.0*(1-k)));X['st'].bild(f)
    setz(X['hund'],-1.0,-2.95,115);pose(X['hund'],f,look=(.1,0,.5),kopf=(-18,0,0),wag=1);fertig(X['hund'])
    st=math.exp(-max(0,f-41)*.25)*(f>=41);q=ss(0,1,f/D[6]);kam((-.7,-3.5,3.5),(-1.1,-5.4,2.75),q,(.0,0,1.95),(-.35,-1.0,1.05),34,.05*st,f)
# ---- Schnittbild-Grundlage (7,9-13,16)
class Feuer:
    """Flamme und Laternenglas gemeinsam heller/dunkler"""
    def __init__(s,ms):
        s.i=[]
        for k,m in enumerate(ms):
            b=m.node_tree.nodes['Principled BSDF'].inputs;b['Emission Color'].default_value=(1,.45,.10,1);s.i.append((b['Emission Strength'],1 if k==0 else .11))
        s.default_value=22
    def __setattr__(s,n,v):
        if n!='default_value':return object.__setattr__(s,n,v)
        for q,f in s.i:q.default_value=v*f
def flamme(z):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=12,radius=.021,location=z);o=bpy.context.object;o.scale=(.8,.8,1.7);m=leucht('flamme',(1,.45,.10),22);o.data.materials.append(m);o.visible_shadow=False;X['fm']=Feuer([m]+[q for q in bpy.data.materials if 'glass' in q.name and 'Lantern' in q.name]);return o
def schnitt(lampe=1,hund=(-.02,.30,4),figur=True,blau=0):
    g=G;random.seed(4);g['igloo']();g['tunnel']('x');X['fig']=[]
    if figur:
        g['bag']((-.98,.86,.075),.0);g['figure'](-1.0,.86,.255)
    os.environ['LO']='.34';os.environ['EX']='.046'
    X['hund']=g['hund'](hund[0],hund[1],hund[2],True,z=.045)
    X['hz']=hund;b=g['light']('AREA',(-.6,-1.6,1.0),5*lampe+1.2,(1,.74,.5) if lampe>.5 else (.6,.75,1));b.data.size=.8;b.rotation_euler=(math.radians(68),0,0);X['fuell']=b
    e,_=g['imp']('Lantern_01',(-.25,.62,.92),.8);g['cylwire']((-.25,.62,1.2),(-.25,.62,1.52));X['L1']=g['light']('POINT',(-.25,.50,1.05),15*lampe,(1,.5,.2),.06);X['L2']=g['light']('POINT',(-.2,.2,.8),5*lampe,(1,.55,.27),.4)
    flamme((-.25,.62,.996));X['zu']=None
    if g['NR']>=9:g['patch'](0,2*math.pi,lambda u:.24,lambda u:math.radians(77),G['R']+.05,G['R']+G['T']-.07,n=40,m=g['block'],cy=.05);X['zu']=g['S'].collection.objects[-1]
    X['K']=[g['light']('POINT',(x,.2,-.1),0,(.12,.38,1),.35) for x in(1.2,2.5)]
    a=g['light']('AREA',(0,-6,4),90,(.55,.7,1));a.data.size=6;a.rotation_euler=(math.radians(62),0,0);a=g['light']('AREA',(1,-5,-2.2),90,(1,.86,.7));a.data.size=5;a.rotation_euler=(math.radians(90),0,0)
    s=SUN(.35,(.55,.7,1),50,30,.02);return (.2,-8.4,1.25),(.80,0,.98),41,NACHT,s
def liegen(f,**k):
    E=[float(q) for q in os.environ.get('SCH','.070,0,-.12').split(',')];X['drop'],X['kipp'],X['hals']=E
    d=X['hund'];h=X['hz'];setz(d,h[0],h[1],h[2],.045);pose(d,f,liegt=True,**k);fertig(d)
def graben(p):
    """Graben im Schnittbild auf Fortschritt p setzen"""
    G['TR'][0]=p;g=G['ground'];me=G['GRD'].data
    if 'gi' not in X:X['gi']=[v.index for v in me.vertices if .4<v.co.x<4.1 and v.co.y<.6];X['ci']=[i for i in range(0,len(G['CSN'].data.vertices),3) if .4<G['CSN'].data.vertices[i].co.x<4.1]
    for i in X['gi']:c=me.vertices[i].co;c.z=g(c.x,c.y)
    me.update();m=G['CSN'].data
    for i in X['ci']:
        c=m.vertices[i].co;c.z=g(c.x,0);u=m.vertices[i+1].co;u.z=min(c.z-.01,-.86+.05*noise.noise(Vector((c.x*1.3,0,7))))
    m.update()
def hz(z0,z1):return lambda b:0
def bau7():
    r=schnitt(.12);wm=leucht('wind',(.62,.80,1),.9);R=G['R']
    def bahn(sd,u):
        q=random.Random(int(sd*7));a=math.radians(q.uniform(100,172));p=Vector((R*1.25*math.cos(a),q.uniform(.03,.8),R*1.25*math.sin(a)));e=Vector((q.uniform(.2,1.7),q.uniform(.0,.7),q.uniform(.15,.8)));w=p.lerp(e,u);w.z+=.10*math.sin(u*7+sd)*u;w.y=max(.02,w.y+.08*math.sin(u*5+sd));return w
    X['pk']=Punkte(190,wm,bahn,2,(16,30),(.0035,.0075),7);X['st7']=Punkte(150,G['snow'],bahn,5,(20,42),(.005,.011));return r
def bild7(f):
    X['pk'].bild(f);X['st7'].bild(f);X['L1'].data.energy=2.4+1.3*noise.noise(Vector((f*.35,0,0)))
    liegen(f,zitter=1.25,wag=0,look=(.25*math.sin(f*.05),.15,-.15),zu=.35);k=ss(0,1,f/D[7]);kam((-.02,-4.6,.95),(-.18,-3.3,.62),k,(-.05,.2,.72),(-.14,.2,.40),41)
# ---- 8 Fugen stopfen (aussen, Licht scheint durch die Ritzen)
def bau8():
    random.seed(4);G['igloo']();G['tunnel']('-y');G['light']('POINT',(0,0,.7),110,(1,.5,.2),.25);R,T=G['R'],G['T'];n=230;m=130
    a0,a1=math.radians(178),math.radians(268);v=[];X['q']=[];b0,b1=math.radians(-2),math.radians(74)
    for j in range(m+1):
        for i in range(n+1):
            p=a0+(a1-a0)*i/n;t=b0+(b1-b0)*j/m;w=Vector((math.cos(t)*math.cos(p),math.cos(t)*math.sin(p),math.sin(t)));X['q'].append((w,i/n,j/m,R+T-.026+.022*noise.noise(w*9)+.014*noise.noise(w*26)));v.append(w*(R+T-.17))
    X['fug']=G['mesh']('fuge',v,[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(m) for i in range(n)],G['snow'],True)
    X['st']=Staub(8);r=random.Random(5)
    for q in range(6,66,1):
        x=(q-6)/58;p=a0+(a1-a0)*x;t=math.radians(r.uniform(5,56));c=Vector((math.cos(t)*math.cos(p),math.cos(t)*math.sin(p),math.sin(t)))*(R+T+.04);X['st'].wolke(q,c,7,.35,.35,(.006,.018),.05,c.normalized()*.4)
    X['ball']=[]
    for q in range(4,62,4):
        x=(q+1-6)/58;p=a0+(a1-a0)*max(0,x);t=math.radians(r.choice([13,29.5,46]))+r.uniform(-.05,.05);c=Vector((math.cos(t)*math.cos(p),math.cos(t)*math.sin(p),math.sin(t)))*(R+T);b=set(G['S'].objects);G['lump']((0,0,0),r.uniform(.07,.11),q);o=[z for z in G['S'].objects if z not in b][0];X['ball'].append((o,q,c))
    X['hund']=G['hund'](-2.75,-1.9,150,n=120000);a=G['light']('AREA',(-4.5,-4.5,2.2),26,(.65,.78,1));a.data.size=2.5;a.rotation_euler=(Vector((-1.2,-1,.6))-Vector((-4.5,-4.5,2.2))).to_track_quat('-Z','Y').to_euler()
    s=SUN(.55,(.55,.7,1),52,-60,.02);return (-3.2,-4.4,1.2),(-1.1,-.9,.8),34,NACHT,s
def bild8(f):
    R,T=G['R'],G['T'];me=X['fug'].data;fr=(f-6)/58
    for v,(w,x,y,r) in zip(me.vertices,X['q']):
        k=ss(-.02,.07,fr-x-.06*noise.noise(Vector((x*9,y*7,2))));v.co=w*((R+T-.17)*(1-k)+r*k)
    me.update()
    for o,q,c in X['ball']:
        k=(f-q+7)/7;show(o,0<k<1.5);n=c.normalized()
        if 0<k<1.5:o.location=c+n*.9*(1-min(1,k))+Vector((0,0,.25*math.sin(math.pi*min(1,k))));z=1 if k<1 else 1-(k-1)*1.7;o.scale=(max(.05,z),)*3
    X['st'].bild(f);d=X['hund'];setz(d,-2.55,-2.35,190);pose(d,f,look=(-.3+.6*fr,0,.1),wag=.5,zitter=.3);fertig(d)
    k=ss(0,1,f/D[8]);kam((-3.7,-4.6,1.25),(-2.9,-5.1,1.15),k,(-1.25,-.9,.80),(-1.0,-1.1,.78),34)
# ---- 9 Kaelte sammelt sich
BL=(.03,.22,.85);WR=(1,.38,.08)
def bau9():
    r=schnitt(.8);X['kalt']=Luft('kalt',-1.62,3.4,0,.55,BL);X['atem']=Punkte(26,leucht('hauch',(.8,.9,1),.5),lambda sd,u:Vector((-.62-.35*u,.24+.05*math.sin(sd),.33+.35*u*u+.05*math.sin(sd*3))),4,(26,38),(.004,.010))
    def b(sd,u):
        q=random.Random(int(sd*7));x=3.3-4.6*u;return Vector((x+q.uniform(-.2,.2),q.uniform(.0,.35),.08+q.uniform(0,.28)+.03*math.sin(u*9+sd)))
    X['pk']=Punkte(90,leucht('frost',(.25,.55,1),1.6),b,8,(70,120),(.005,.011));return r
def kaltprofil(H,s):
    """blaue Schicht der Hoehe H ueber dem Boden, oben weich"""
    return (lambda b:s*max(0,1-b.z/.55)**1.1*ss(3.4,2.3,b.x)*(1 if abs(b.x)<9 else 0) if 0 else s*max(0,1-b.z/.55)**1.1*(1-ss(2.5,3.4,b.x))),(lambda b:Vector((b.x if b.x>-1.55 else -1.55,b.y,G['ground'](b.x,0)+.004+b.z/.55*H)))
def bild9(f):
    k=ss(6,75,f);a,p=kaltprofil(.08+.50*k,.50*k);X['kalt'].bild(a,p);X['pk'].bild(f,k);X['atem'].bild(f,1)
    for l in X['K']:l.data.energy=0
    X['K'][0].location=(.4,-.2,.25);X['K'][0].data.energy=2.2*k;X['fm'].default_value=22-8*k;X['L1'].data.energy=12-4*k
    liegen(f,zitter=.3+.9*k,wag=0,look=(.1,.1,-.10-.1*k),zu=.25*k);q=ss(0,1,f/D[9]);kam((.10,-5.4,.95),(-.28,-2.9,.52),q,(.15,0,.72),(-.30,0,.36),41)
# ---- 10 Eingang tiefer graben
def bau10():
    r=bau9();X['sp']=spaten((1,0,1),(0,0,0));X['st']=Staub(10);rr=random.Random(2);X['br']=[]
    for i in range(46):
        t=6+i*1.55;b=set(G['S'].objects);G['lump']((0,0,0),rr.uniform(.05,.13),i);o=[z for z in G['S'].objects if z not in b][0];x=.6+min(1,(t-4)/70)*2.7;X['br'].append((o,t,Vector((x,.12+rr.uniform(-.1,.2),-.35)),Vector((rr.uniform(.9,1.9),rr.uniform(-.1,.7),rr.uniform(2.9,3.8))),rr.uniform(3.4,5.2)))
        if i%2:X['st'].wolke(t,(x,.1,-.1),6,.7,1.5,(.005,.014),.1,(.5,0,.6),boden=-.7)
    return r
def grabfort(f):return max(0,min(1,(f-4)/72))
def bild10(f):
    p=grabfort(f);graben(p);a,ps=kaltprofil(.58-.10*p,.50);X['kalt'].bild(lambda b:a(b)*(1 if b.x<.5 else 1-.0*p),lambda b:Vector((b.x if b.x>-1.55 else -1.55,b.y,min(0.0,G['ground'](b.x,0))*(1 if b.x>.45 else 0)+(.06 if b.x<=.45 else 0)+.004+b.z/.55*(.55 if b.x<.45 else .55-min(0,G['ground'](b.x,0))*.6))))
    X['pk'].bild(f,1);X['atem'].bild(f,1);X['st'].bild(f);X['K'][0].location=(.4,-.2,.25);X['K'][0].data.energy=2.2;X['L1'].data.energy=8
    e=X['sp'];xk=.55+4.4*p*.72;q=(f*.115)%1;hub=math.sin(math.pi*q)**2;e.location=(min(3.2,xk+.15)+.18*hub,.16,-.30+.50*hub+.62*(1-p)*.35);e.rotation_euler=(0,math.radians(-28+46*hub),0);
    if f>78:e.location.x+=.02*(f-78);e.location.z+=.05*(f-78)
    for o,t0,c,v,xe in X['br']:
        t=(f-t0)/FPS;show(o,t>=0)
        if t>=0:
            z=c.z+v.z*t-4.9*t*t;x=min(c.x+v.x*t,99);g=G['ground'](x,.2)+.03
            tl=(v.z+math.sqrt(v.z**2+4*4.9*(c.z+.02)))/9.8 if v.z**2+4*4.9*(c.z+.02)>0 else 1;tt=min(t,tl);x=c.x+(xe-c.x)*tt/tl;z=c.z+v.z*tt-4.9*tt*tt;o.location=(x,c.y+v.y*tt,max(z,.03 if tt>=tl else -9));o.rotation_euler=(5*tt,4*tt,tt)
    liegen(f,zitter=.9*(1-.4*p),wag=0,look=(.35,.1,.05),zu=0);k=ss(0,1,f/D[10]);kam((1.25,-5.3,.85),(1.50,-6.0,.85),k,(1.10,0,.18),(1.45,0,.30),41)
# ---- 11 Kaeltefalle
def bau11():
    r=schnitt(1);X['kalt']=Luft('kalt',-1.62,3.4,0,.55,BL);X['grub']=Luft('grub',.53,3.35,0,1,BL);X['wa']=Luft('wa',-1.6,1.6,.06,1.62,WR,True)
    def b(sd,u):
        q=random.Random(int(sd*7));a=Vector((q.uniform(-1.2,.2),q.uniform(.0,.3),q.uniform(.1,.35)));m=Vector((.62,a.y,.12+q.uniform(0,.1)));e=Vector((q.uniform(.9,2.6),a.y,-.6+q.uniform(0,.35)));return a.lerp(m,u/.55) if u<.55 else m.lerp(e,ss(0,1,(u-.55)/.45))
    def w(sd,u):
        q=random.Random(int(sd*7));x=q.uniform(-.9,.7);return Vector((x+.12*math.sin(u*6+sd),q.uniform(.0,.5),.35+u*(math.sqrt(max(.1,1.5**2-x*x))-.45)))
    X['pk']=Punkte(120,leucht('frost',(.25,.55,1),1.8),b,8,(36,64),(.006,.013));X['pw']=Punkte(90,leucht('glut',(1,.5,.16),1.8),w,9,(50,90),(.005,.011));return r
def grubbild(s,H=.98):
    def pos(b):
        x=b.x;u=b.z;g=G['ground'](x,0);return Vector((x,b.y,g+.004+u*max(.01,(.02-g))*H))
    X['grub'].bild(lambda b:s*(1-.75*b.z**1.3)*(1-ss(2.9,3.35,b.x)),pos)
def bild11(f):
    k=ss(4,62,f);X['kalt'].bild(lambda b:.50*(1-k)*max(0,1-b.z/.55)**1.1*(1-ss(.35,.6,b.x)),lambda b:Vector((max(b.x,-1.55),b.y,.064+b.z/.55*(.55*(1-.8*k)))))
    grubbild(.35+.33*k);w=ss(30,95,f);X['wa'].bild(lambda b:.30*w*ss(.05,1.5,b.z+.25*w));X['pk'].bild(f,1-.65*ss(60,110,f));X['pw'].bild(f,w)
    for l in X['K']:l.data.energy=2+2.5*k
    X['L1'].data.energy=8+9*w;X['L2'].data.energy=5+4*w
    liegen(f,zitter=.6*(1-ss(10,60,f)),wag=ss(80,95,f)*.8,look=(.1+.2*w,0,.05+.35*w),zu=0);q=ss(0,1,f/D[11]);kam((.95,-5.0,.80),(.22,-4.7,.80),q,(.95,0,.18),(.25,0,.52),41)
# ---- 12 schlechte Luft
GR=(.34,.36,.20)
def bau12():
    r=schnitt(1);X['grub']=Luft('grub',.53,3.35,0,1,BL);X['mief']=Luft('mief',-1.6,1.6,.06,1.62,GR,True);X['wa']=Luft('wa',-1.6,1.6,.06,1.62,WR,True)
    def b(sd,u):
        q=random.Random(int(sd*7));x=q.uniform(-1.2,1.1);z=q.uniform(.3,math.sqrt(max(.2,1.5**2-x*x)));return Vector((x+.25*math.sin(u*3+sd),q.uniform(.0,.4),z+.12*math.cos(u*4+sd)))
    X['pk']=Punkte(170,leucht('mf',(.42,.43,.22),.55),b,3,(60,120),(.004,.010));return r
def miefbild(f,m,feld=None):
    X['mief'].bild(lambda b:m*(.36+.42*noise.noise(Vector((b.x*1.7+f*.012,b.z*1.9-f*.008,f*.012))))*(.55+.45*ss(.0,1.0,b.z))*(feld(b) if feld else 1));X['pk'].bild(f,m)
def bild12(f):
    m=ss(4,80,f);grubbild(.62);X['wa'].bild(lambda b:.24*(1-m)*ss(.05,1.5,b.z+.25));miefbild(f,1.25*m)
    for l in X['K']:l.data.energy=4
    X['fm'].default_value=22-17*m;X['L1'].data.energy=(17-12*m)*(1+.25*m*noise.noise(Vector((f*.5,0,0))));X['L2'].data.energy=9-6*m
    n=ss(20,85,f);liegen(f,atem=1+2.0*m,wag=0,look=(.1,0,.30-.75*n+.06*math.sin(f*.5)*m),zu=.75*ss(35,80,f)*(.8+.2*math.sin(f*.2)));q=ss(0,1,f/D[12]);kam((-.02,-4.3,.8),(-.34,-2.75,.52),q,(-.02,0,.60),(-.34,0,.38),41)
# ---- 13 Luftloch
AL=math.radians(127)
def bau13():
    r=bau12();R,T=G['R'],G['T'];n=Vector((math.cos(AL),0,math.sin(AL)));X['n']=n
    h=G['mat']('stock',(.30,.15,.06),.6,noisebump=.8);bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=.026,depth=1.5,location=(0,0,0));X['stock']=bpy.context.object;X['stock'].data.materials.append(h)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=.060,depth=1.2,location=(0,0,0));c=X['bohr']=bpy.context.object;c.hide_render=True;c.display_type='WIRE'
    q=n.to_track_quat('Z','Y')
    for o in(X['stock'],c):o.rotation_mode='QUATERNION';o.rotation_quaternion=q
    p=n*(R+T/2)
    for o in [b[0] for b in G['IGL']]+[X['zu']]:
        if min((v.co-p).length for v in o.data.vertices)<.45:b=o.modifiers.new('loch','BOOLEAN');b.operation='DIFFERENCE';b.object=c;b.solver='EXACT'
    X['st']=Staub(13)
    for t in(17,22,27,32):X['st'].wolke(t,n*(R-.02)+Vector((0,.05,0)),12,.35,.1,(.006,.020),.05,-n*.5,boden=.09)
    for t in(82,88,94):X['st'].wolke(t,n*(R+T+.02),12,.5,.6,(.006,.020),.05,n*.8,boden=-9)
    def raus(sd,u):
        k=random.Random(int(sd*7));s=Vector((k.uniform(-1.0,.9),k.uniform(0,.35),k.uniform(.35,1.1)));a=n*(R-.10)+Vector((0,.03,0));e=n*(R+T+.75+k.uniform(0,.5))+Vector((k.uniform(-.2,.2),.05,k.uniform(0,.4)));m=n*(R+T)+Vector((0,.03,0))
        return s.lerp(a,ss(0,1,u/.6)) if u<.6 else (a.lerp(m,(u-.6)/.15) if u<.75 else m.lerp(e,(u-.75)/.25))
    X['raus']=Punkte(150,leucht('zug',(.62,.64,.46),.55),raus,6,(26,46),(.006,.014),2);X['bau']=[];return r
def bild13(f):
    R,T,n=G['R'],G['T'],X['n'];q=ss(6,34,f);tip=R+T+.25-(T+.42)*q+.10*math.sin(f*.8)*(6<f<34);weg=ss(38,50,f);z=ss(76,82,f)*(1-ss(98,106,f));tip+=.95*weg*(1-z)-(.95-.95)*z;tip+=.12*math.sin(f*.75)*z
    X['stock'].location=n*(tip+.75)+Vector((0,.035,0));tief=max(min(tip,X.get('mt',9)),R-.25) if f<=38 else R-.25
    # Lochtiefe nur von f abhaengig, damit jedes Bild einzeln berechnet werden kann
    tief=min([R+T+.25-(T+.42)*ss(6,34,j)+.10*math.sin(j*.8)*(6<j<34) for j in range(0,min(f,38)+1)]);X['bohr'].location=n*(tief+.6)+Vector((0,.02,0));auf=ss(34,46,f)
    m=1-ss(38,100,f);grubbild(.62);X['wa'].bild(lambda b:.26*(1-m)*ss(.05,1.5,b.z+.25));miefbild(f,1.25*m);X['raus'].bild(f,auf*(1-.65*ss(80,115,f)));X['st'].bild(f)
    for l in X['K']:l.data.energy=4
    X['fm'].default_value=22-17*m;X['L1'].data.energy=17-12*m;X['L2'].data.energy=9-6*m;w=ss(50,85,f)
    liegen(f,atem=1+1.5*m,wag=.9*ss(70,85,f),look=(-.15*w,0,-.45+.85*w),zu=.7*(1-ss(45,58,f)));k=ss(0,1,f/D[13]);kam((-.62,-4.3,1.15),(-.35,-5.0,.95),k,(-.70,0,1.08),(-.40,0,.82),41)
# ---- 14/15 fertig
def aussen(hund):
    g=G;random.seed(4);g['igloo']();g['tunnel']('-y');X['I']=g['light']('POINT',(0,0,.7),110,(1,.5,.2),.25);g['light']('POINT',(0,-1.9,.1),10,(1,.5,.2),.1)
    X['lat'],_=g['imp']('Lantern_01',(-1.85,-3.0,g['ground'](-1.85,-3.0)-.01),1.0);X['LL']=g['light']('POINT',(-1.85,-3.0,.36),8,(1,.5,.18),.05);X['F']=flamme((-1.85,-3.0,g['ground'](-1.85,-3.0)+.085))
    X['hund']=g['hund'](*hund,n=170000);a=g['light']('AREA',(-2.8,-5.2,1.6),14,(1,.72,.45));a.data.size=1.2;a.rotation_euler=(Vector((-1.15,-2.8,.4))-Vector((-2.8,-5.2,1.6))).to_track_quat('-Z','Y').to_euler();X['AL']=a
    # Luftloch oben links bleibt sichtbar
    n=Vector((-.62,-.52,1.05)).normalized();bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=.055,depth=.9,location=n*1.8);c=bpy.context.object;c.rotation_mode='QUATERNION';c.rotation_quaternion=n.to_track_quat('Z','Y');c.hide_render=True
    for o in list(g['S'].objects):
        if o.name.startswith('block') and min((v.co-n*1.8).length for v in o.data.vertices)<.45:b=o.modifiers.new('loch','BOOLEAN');b.object=c;b.solver='EXACT'
    # verstopfte Fugen: Licht nur noch schwach durch den Schnee
    m=bpy.data.materials['warm'].node_tree.nodes['Principled BSDF'];m.inputs['Emission Strength'].default_value=.55
    s=SUN(.55,(.55,.7,1),52,-60,.02);return (-2.0,-6.4,1.15),(.12,.6,.98),32,NACHT,s
def bau14():
    r=aussen((-1.10,-2.95,96));X['st']=Staub(14);X['st'].wolke(30,(-1.85,-3.0,.05),26,.6,.35,(.004,.012),.09);return r
def bild14(f):
    q=min(1,f/30);z0=G['ground'](-1.85,-3.0)-.01;h=1.0*(1-ss(0,1,q));sw=.16*math.sin(f*.22)*(1-ss(16,30,f));X['lat'].location=(-1.85,-3.0,z0+h);X['lat'].rotation_euler=(sw*.6,sw,0)
    an=ss(38,43,f)*(1+.35*math.exp(-max(0,f-41)*.18)*math.sin(f*1.7))+.0;X['LL'].data.energy=.25+13*an;X['F'].location=(-1.85,-3.0,z0+h+.095);X['fm'].default_value=26*an+.02;X['LL'].location=(-1.85,-3.0,.36+h);X['AL'].data.energy=3+11*an;X['st'].bild(f)
    setz(X['hund'],-1.05,-2.95,96);b=ss(44,60,f);pose(X['hund'],f,look=(-.75*(1-b),0,(.15*(1-q)-.35)*(1-b)),tilt=ss(26,36,f)*(1-ss(48,58,f)),wag=.25+.75*an);fertig(X['hund'])
    k=ss(0,1,f/D[14]);kam((-2.55,-4.95,.62),(-2.35,-5.4,.80),k,(-1.42,-2.8,.48),(-1.12,-2.2,.60),32)
def bau15():return aussen((-1.10,-3.4,96))
WEG=[(-1.02,-3.35),(-.72,-3.95),(-.10,-4.25),(.02,-3.60),(.0,-2.7),(0,-1.9)]
def weg(s):
    s=max(0,min(.999,s))*(len(WEG)-1);i=int(s);u=s-i;P=[Vector(WEG[max(0,min(len(WEG)-1,j))]) for j in(i-1,i,i+1,i+2)];return .5*((2*P[1])+(P[2]-P[0])*u+(2*P[0]-5*P[1]+4*P[2]-P[3])*u*u+(3*P[1]-P[0]-3*P[2]+P[3])*u**3)
def bild15(f):
    X['LL'].data.energy=13;s=max(0,(f-4)/62);p=weg(s);v=weg(min(.998,s+.02))-weg(max(0,s-.01));d=X['hund'];rot=math.degrees(math.atan2(v.y,v.x))+180;h=lambda e:G['ground'](p.x+v.normalized().x*e,p.y+v.normalized().y*e)
    drin=ss(.52,.72,s);setz(d,p.x,p.y,rot,(h(.25)+h(-.25))/2-.012+.02*abs(math.sin(f*.55)));pose(d,f,look=(0,-.25*drin,.05-.95*drin),wag=.7);trab(d,f*.088);fertig(d)
    k=ss(0,1,f/D[15]);kam((-1.9,-6.9,1.10),(-1.2,-7.9,1.75),k,(.16,-1.2,.66),(.12,.3,.95),32)
# ---- 16 Hund schlaeft, blinzelt in die Kamera
def bau16():
    r=schnitt(1,(-.05,.62,58));X['wa']=Luft('wa',-1.6,1.6,.06,1.62,WR,True);a=G['light']('AREA',(-1.0,-1.5,.9),7,(1,.72,.45));a.data.size=.7;a.rotation_euler=(Vector((-.2,.4,.2))-Vector((-1.0,-1.5,.9))).to_track_quat('-Z','Y').to_euler();return r
def bild16(f):
    X['wa'].bild(lambda b:.10*ss(.3,1.5,b.z));X['L1'].data.energy=11+1.2*noise.noise(Vector((f*.2,0,0)));a=ss(58,70,f);auf=ss(60,66,f)
    liegen(f,atem=1.3,wag=.7*ss(74,84,f),look=(.05,.0-.2*(1-a),-.95*(1-a)+.12*a),tilt=ss(76,88,f)*.8,zu=1-auf+.9*math.exp(-((f-97)/1.6)**2))
    k=ss(0,1,f/D[16]);kam((-1.02,-1.55,.42),(-.90,-1.15,.36),k,(-.17,.50,.36),(-.24,.44,.34),52)
# ---- 1 Pulverschnee stapeln (geht nahtlos in clip.py ueber)
def vor1():
    X['st']=Staub(1);X['w']=[];W=G['WALL']
    for i,(row,p,o) in enumerate(W):
        t0=-99 if i<19 else 4+(i-19)*2.62;X['w'].append((o,mitte(o),t0,p))
        if t0>=0:X['st'].wolke(t0+8,mitte(o)-Vector((0,0,.15)),7,.5,.4)
    X['hund']=G['HUND']
def bild1(f):
    for o,c,t0,p in X['w']:
        k=ss(t0,t0+8,f);show(o,f>=t0);o.matrix_world=piv(c,(.25*(1-k)*math.cos(p),.25*(1-k)*math.sin(p),.95*(1-k)),(.3*(1-k),.25*(1-k),0))
    X['st'].bild(f);j=f-D[1];e=1-ss(D[1]-24,D[1],f);pose(X['hund'],j,look=(.15*math.sin(j*.09)+.6*e*math.sin(f*.06),0,.15*e),wag=1);fertig(X['hund'])
    k=ss(0,1,f/D[1]);kam((.25,-5.7,.70),(.95,-6.3,1.25),k,(.12,.2,.66),(.10,1.2,.86),33)
# =================================================== Bilder rechnen
def run(g):
    G.update(g);nr=G['NR'];S=G['S'];S.render.fps=FPS;S.render.use_persistent_data=True;S.cycles.adaptive_threshold=.05;S.render.image_settings.file_format='PNG'
    if nr==1:vor1()
    os.makedirs(BASE+'/fr',exist_ok=True);only=[int(x) for x in os.environ.get('F','').split(',') if x];fl=G['FLK'];rg=random.Random(9);dr=[(rg.uniform(.45,.8),rg.uniform(-.12,.12),rg.uniform(0,6)) for _ in fl]
    for f in only or range(1,D[nr]+1):
        fn=BASE+f'/fr/s{nr}_{f:04d}.png'
        if os.path.exists(fn) and not only:continue
        t0=time.time();tt=(f+300)/FPS;wind=-1.6 if nr==7 else .15
        for (o,x,y,z),(v,dx,ph) in zip(fl,dr):
            zz=(z-v*tt)%7+.05;xx=(x-(-wind if nr==7 else 0)*0+(1.6 if nr==7 else .1)*tt+dx*math.sin(tt+ph)+6)%12-6;o.location=(xx,y,zz);show(o,not(G['cut'] and math.hypot(xx,zz)<1.97) and not(G['cut'] and xx>0 and zz<.8 and y<.8))
        globals()[f'bild{nr}'](f);t1=time.time();S.render.filepath=fn;bpy.ops.render.render(write_still=True);print('F',nr,f,'Aufbau',round(t1-t0,1),'gesamt',round(time.time()-t0,1),flush=True)
