import numpy as np
from scipy.signal import butter,sosfilt
from scipy.io import wavfile
SR=48000;D=4.0;n=int(SR*D);r=np.random.default_rng(2);x=np.zeros(n)
bp=lambda s,a,b:sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),s)
t=np.arange(n)/SR
x+=bp(r.standard_normal(n),180,700)*.05*(1+.5*np.sin(2*np.pi*.3*t))   # Wind
e=np.clip((t-.85)/.35,0,1)*np.exp(-np.clip(t-1.5,0,9)*2.3);x+=(bp(r.standard_normal(n),300,2600)*.35+bp(r.standard_normal(n),40,140)*.9)*e*.55
for _ in range(230):                                                 # einzelne Brocken
    s=.9+r.gamma(3,.22);
    if s>3.6:continue
    m=int(SR*r.uniform(.02,.09));i=int(s*SR);k=min(m,n-i);q=bp(r.standard_normal(m),r.uniform(150,500),r.uniform(1200,4000))*np.exp(-np.linspace(0,7,m));x[i:i+k]+=q[:k]*r.uniform(.05,.4)
for s,g in((1.15,.6),(1.42,.8),(1.7,.7),(1.95,.4)):
    m=int(.35*SR);tt=np.arange(m)/SR;i=int(s*SR);x[i:i+m]+=np.sin(2*np.pi*(58*tt+6*np.exp(-tt*18)))*np.exp(-tt*13)*g*.5
x[-int(.3*SR):]*=np.linspace(1,0,int(.3*SR));x=np.tanh(x*1.2);x/=abs(x).max()*1.15
wavfile.write('ton.wav',SR,(np.c_[x,np.roll(x,190)]*32767).astype(np.int16))
