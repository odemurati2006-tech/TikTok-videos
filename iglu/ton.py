"""Geraeusche und Musik fuer den ganzen Film, komplett selbst erzeugt (keine fremden Aufnahmen)"""
import sys,os,ast,numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
B=os.path.dirname(os.path.abspath(__file__));PLAN=ast.literal_eval([l for l in open(B+'/film.py') if l.startswith('PLAN=')][0][5:])
SR=48000;FPS=24;ST={};a=0
for s,n in PLAN:ST[s]=a/FPS;a+=n
D=a/FPS;n=int(SR*D);r=np.random.default_rng(7);fx=np.zeros((n,2));mu=np.zeros((n,2));t=np.arange(n)/SR
bp=lambda x,lo,hi:sosfilt(butter(2,[lo,hi],'band',fs=SR,output='sos'),x)
lp=lambda x,f:sosfilt(butter(2,f,'low',fs=SR,output='sos'),x)
T=lambda s,f:ST[s]+f/FPS
def add(b,x,at,g=1,pan=0):
    i=int(at*SR);j=max(0,-i);i=max(0,i);m=min(len(x)-j,n-i)
    if m>0:b[i:i+m,0]+=x[j:j+m]*g*np.cos((pan+1)*np.pi/4)*1.4;b[i:i+m,1]+=x[j:j+m]*g*np.sin((pan+1)*np.pi/4)*1.4
def rausch(d,lo,hi,ab=6,an=.004):
    m=int(d*SR);q=np.arange(m)/m;return bp(r.standard_normal(m),lo,hi)*np.exp(-q*ab)*np.minimum(1,np.arange(m)/(an*SR))
def dumpf(f=70,d=.3,k=14):
    m=int(d*SR);q=np.arange(m)/SR;return np.sin(2*np.pi*(f*q+5*np.exp(-q*22)))*np.exp(-q*k)
def schnee(at,g=1,pan=0,gross=1):             # Schneeblock setzt auf: dumpf + Knirschen
    add(fx,dumpf(r.uniform(75,105)/gross**.5,.22),at,.22*g,pan)
    add(fx,rausch(.13,350,r.uniform(2200,3600),7),at,.34*g,pan)
    for _ in range(4):add(fx,rausch(r.uniform(.012,.03),900,5000,6),at+r.uniform(0,.11),r.uniform(.05,.14)*g,pan)
def wusch(at,d=.4,g=.2,lo=300,hi=1600,pan=0):
    m=int(d*SR);add(fx,bp(r.standard_normal(m),lo,hi)*np.sin(np.pi*np.arange(m)/m)**2,at,g,pan)
def knirsch(at,g=.2,pan=0,d=.10):
    for _ in range(9):add(fx,rausch(r.uniform(.008,.025),700,4200,5),at+r.uniform(0,d),r.uniform(.3,1)*g,pan)
def huell(a,b,an,ab):return np.clip((t-a)/an,0,1)*np.clip((b-t)/ab,0,1)
# ---------- Umgebung: Wind je Szene
w1=bp(r.standard_normal(n),160,650);w2=bp(r.standard_normal(n),420,1100);p1=lp(r.standard_normal(n),.6);p1=p1/abs(p1).max()
amb=w1*.035*(1+.7*p1)*(1-.55*huell(ST[9],ST[14],.6,.5)-.75*huell(ST[16],D+9,.4,.1))
fx+=np.c_[amb,np.roll(amb,370)]
# Wind pfeift durch die Ritzen (7), abgeschnitten durch das Stopfen (8)
e=huell(ST[7]-.1,ST[9]-.5,.5,2.6);gl=1+.35*np.sin(2*np.pi*.37*t)+.25*np.sin(2*np.pi*.83*t+1);ph=2*np.pi*np.cumsum(620+150*np.sin(2*np.pi*.31*t)+70*np.sin(2*np.pi*.9*t))/SR
pf=(np.sin(ph)*.020+np.sin(ph*1.503)*.009)*(1+lp(r.standard_normal(n),18)*6)*gl*e+w2*.13*gl*e+w1*.10*e;fx+=np.c_[pf,np.roll(pf,260)]
# ---------- 1 Waende stapeln
for i in range(19,68):schnee(T(1,4+(i-19)*2.62+7),.55 if i%2 else .75,np.sin(i*.9)*.6)
# ---------- 2 Einsturz (Zeitverlauf wie im urspruenglichen ton.py)
b=ST[2];tt=t-b;e=np.clip((tt-.85)/.35,0,1)*np.exp(-np.clip(tt-1.5,0,9)*2.3);x=(bp(r.standard_normal(n),300,2600)*.35+bp(r.standard_normal(n),40,140)*.9)*e*.55;fx+=np.c_[x,np.roll(x,190)]
for _ in range(210):
    s=.9+r.gamma(3,.22)
    if s<3.6:add(fx,rausch(r.uniform(.02,.09),r.uniform(150,500),r.uniform(1200,4000),7),b+s,r.uniform(.05,.4)*.8,r.uniform(-.7,.7))
for s,g in((1.15,.6),(1.42,.8),(1.7,.7),(1.95,.4)):add(fx,dumpf(58,.35,13),b+s,g*.5)
# ---------- 3 Saegen: Strich im Takt des Bildes sin((f-a)*.85)
for a0,b0,c0,e0 in((6,40,46,64),(58,88,92,110),(104,130,134,150)):
    f=a0;k=0
    while f<b0:
        hin=k%2==0;m=int(.145*SR);q=np.arange(m)/m;z=bp(r.standard_normal(m),900 if hin else 650,4200 if hin else 2800)*np.sin(np.pi*q)**.8*(.6+.4*np.sign(np.sin(2*np.pi*(95 if hin else 75)*q*.145)));add(fx,z,T(3,f),.30 if hin else .20,.15);f+=np.pi/.85;k+=1
    if c0<139:wusch(T(3,c0+1),.55,.10);
    if e0<=139:schnee(T(3,e0),1.0,.4,1.6)
# ---------- 4 Turm
for i in range(68):schnee(T(4,i-6+7),.42 if i%3 else .6,np.sin(i*.37)*.7)
wusch(T(4,60),.7,.10);wusch(T(4,90),.5,.16,200,900);schnee(T(4,103),1.9,.2,2.2);knirsch(T(4,106),.18)
# ---------- 5 Schraege schneiden, Spirale
for k in range(16):
    m=int(.13*SR);q=np.arange(m)/m;add(fx,bp(r.standard_normal(m),850,3900)*np.sin(np.pi*q),T(5,6+k*2.85),.20,np.sin(k*.4)*.6)
for k in range(8):knirsch(T(5,12+k*5.4),.13,np.sin(k*.8)*.6)
for i in range(46):schnee(T(5,56+98*(i/46)**.92+7),.42 if i%2 else .62,np.sin(i*.55)*.6)
# ---------- 6 Schlussstein
wusch(T(6,4),1.3,.07,200,900);schnee(T(6,41),2.0,0,2.4);knirsch(T(6,42),.25,0,.25)
# ---------- 7 Zittern
for k in range(13):knirsch(T(7,8+k*8),.035,-.1,.06)
# ---------- 8 Fugen stopfen
for i,q in enumerate(range(4,62,4)):schnee(T(8,q),.8,-.7+i*.1);knirsch(T(8,q+1),.12,-.7+i*.1,.12)
# ---------- 9 Kaelte: tiefes Grollen mit glasigen Tropfen
def ton_(f,d,ab,ob=((1,1),),an=.004):
    m=int(d*SR);q=np.arange(m)/SR;return sum(g*np.sin(2*np.pi*f*o*q)*np.exp(-q*ab*(1+.35*(o-1))) for o,g in ob)*np.minimum(1,q/an)
for k in range(12):add(fx,ton_(r.choice([2093,2349,2637,3136,3520]),.9,7),T(9,6+k*10),.020,r.uniform(-.8,.8))
# ---------- 10 Graben im Takt des Spatens (Periode 1/.115 Bilder)
for k in range(9):
    f=(k+.05)/.115
    if f<78:add(fx,rausch(.20,250,2600,5),T(10,f),.40,.3);add(fx,ton_(1650,.18,30),T(10,f),.018,.3);add(fx,rausch(.3,400,2200,5,.05),T(10,f+5),.15,.55);schnee(T(10,f+12),.6,.7)
# ---------- 11 Kaelte faellt, Waerme steigt
m=int(2.2*SR);q=np.arange(m)/m;add(fx,bp(r.standard_normal(m),150,900)*np.sin(np.pi*q)**1.5,T(11,4),.16,.3)
# ---------- 12 schwerer Atem
for k in range(4):
    m=int(.75*SR);q=np.arange(m)/m;add(fx,bp(r.standard_normal(m),350,1300)*np.sin(np.pi*q)**2,T(12,8+k*24),.05+.012*k,-.1);add(fx,bp(r.standard_normal(m),250,850)*np.sin(np.pi*q)**2,T(12,20+k*24),.06+.012*k,-.1)
# ---------- 13 Luftloch
for f in(8,16,24,31):knirsch(T(13,f),.34,-.4,.16);add(fx,rausch(.16,300,1800,5),T(13,f),.22,-.4)
add(fx,dumpf(120,.15,30),T(13,33),.35,-.4);m=int(2.3*SR);q=np.arange(m)/m;add(fx,bp(r.standard_normal(m),700,2600)*np.minimum(1,q*9)*np.exp(-q*3.2),T(13,37),.20,-.4)
for f in(82,88,94):knirsch(T(13,f),.22,-.4,.12)
# ---------- 14 Laterne
for f in(5,12,19):add(fx,ton_(1180,.25,18,((1,1),(2.7,.5))),T(14,f),.016,-.4)
schnee(T(14,30),.8,-.4);add(fx,ton_(930,.5,11,((1,1),(2.76,.6),(5.4,.3))),T(14,30),.045,-.4);add(fx,rausch(.35,500,5000,5,.02),T(14,38),.16,-.4)
# ---------- 15 Pfoten im Schnee
for k in range(20):
    f=4+k/.088/4
    if f<64:knirsch(T(15,f),.16*(1-.5*k/14),.1+.02*k,.07)
# ---------- 16 Schlafatem, dann Schwanzklopfen
for k,f in enumerate((3,27,51)):
    m=int(.8*SR);q=np.arange(m)/m;add(fx,bp(r.standard_normal(m),260,900)*np.sin(np.pi*q)**2,T(16,f),.085,-.05)
for k in range(5):add(fx,dumpf(95,.12,30),T(16,78+k*5.2),.10,.2)
# ==================== Musik: Kalimba + weiche Flaeche + Bass, 92 Schlaege
BPM=92;S8=60/BPM/2;mf=lambda m:440*2**((m-69)/12)
def kal(m,at,g=.12,pan=0):add(mu,ton_(mf(m),1.6,4.2,((1,1),(2.0,.22),(3.93,.16),(5.4,.05))),at,g,pan)
def pizz(m,at,g=.12):add(mu,ton_(mf(m),.5,11,((1,1),(2,.5),(3,.25),(4,.1))),at,g,0)
def flaeche(ms,a,b,g=.03):
    i=int(max(0,a-.4)*SR);j=int(min(D,b+.6)*SR);q=np.arange(j-i)/SR;L=len(q)/SR;h=np.clip(q/.7,0,1)*np.clip((L-q)/.9,0,1);x=np.zeros((j-i,2))
    for m in ms:
        for k,dt in enumerate((-.05,.06)):
            f=mf(m+dt);x[:,k]+=(np.sin(2*np.pi*f*q)+.35*np.sin(4*np.pi*f*q+1)+.12*np.sin(6*np.pi*f*q))*(1+.12*np.sin(2*np.pi*(.21+.05*k)*q))
    mu[i:j]+=x*h[:,None]*g
AK={'C':(48,52,55),'G':(43,50,59),'a':(45,52,60),'F':(41,53,57),'e':(40,52,55),'d':(50,53,57)}
takt=S8*8;N=int(np.ceil(D/takt));hell=['C','a','F','G'];kalt=['a','F','d','e'];folge=[]
for k in range(N):
    z=k*takt+.05;s=max(q for q in ST if ST[q]<=z+.02);folge.append((k*takt,s,(kalt if s in(7,8,9,10,12) else hell)[k%4]))
muster=[0,2,4,1,3,2,4,2];auf=-1
for k,(z,s,c) in enumerate(folge):
    if k==N-1:c='C'
    g0,te,qu=AK[c];dunkel=s in(7,8,9,10,12);leise=.55 if s in(7,9,12) else 1
    if 2<=k:flaeche((g0+12,te+12,qu+12) if s>=11 and not dunkel else (g0,te,qu),z,z+takt,.018 if not dunkel else .022)
    stufen=[g0+24,te+24,qu+24,g0+36,te+36]
    if k==N-1:
        for i,m in enumerate((60,64,67,72,76)):kal(m,z+i*S8*.6,.10,-.3+i*.15)
        continue
    for i in range(8):
        if dunkel and i%2 and s!=8 and s!=10:continue
        kal(stufen[muster[(i+k)%8]],z+i*S8+r.uniform(-.004,.004),.085*leise*(1.15 if i%4==0 else .8),np.sin(i*1.3)*.35)
    for i in((0,3,4,6) if not dunkel else (0,4)):pizz(g0 if g0<50 else g0-12,z+i*S8,.17*leise)
    if s in(1,3,4,5,8,10,14,15):          # leises Klopfen
        for i in range(8):add(mu,rausch(.03,5000,11000,6),z+i*S8,.022 if i%2 else .035,.2)
        for i in(2,6):add(mu,rausch(.05,900,2600,7),z+i*S8,.05,-.1)
# kleine Melodie am Ende
for i,m in enumerate((76,79,84,83,79,76)):kal(m,T(14,40)+i*S8*2,.07,.1)
# Nachhall
h=int(1.5*SR);ir=np.c_[r.standard_normal(h),r.standard_normal(h)]*np.exp(-np.arange(h)/SR*4.2)[:,None];ir=np.c_[lp(ir[:,0],4200),lp(ir[:,1],4200)];ir/=np.sqrt((ir**2).sum(0))
rev=lambda x,g:x+g*np.c_[fftconvolve(x[:,0],ir[:,0])[:n],fftconvolve(x[:,1],ir[:,1])[:n]]
mu=rev(mu,.32);fx=rev(fx,.10)
# Musik weicht Einsturz und Dachblock aus
du=1-.75*np.exp(-((t-(ST[2]+1.7))/.8)**2)-.4*np.exp(-((t-T(4,104))/.35)**2);mu*=du[:,None]
x=mu*.78+fx*.95;x*=(np.clip(t/.03,0,1)*np.clip((D-t)/.5,0,1))[:,None];x=np.tanh(x*2.4);x*=.89/abs(x).max()
wavfile.write(sys.argv[1] if len(sys.argv)>1 else 'ton.wav',SR,(x*32767).astype(np.int16));print('Ton',round(D,2),'s, RMS',[round(float(20*np.log10(np.sqrt((x[int(ST[s]*SR):int((ST[s]+k/24)*SR)]**2).mean())+1e-9)),1) for s,k in PLAN])
