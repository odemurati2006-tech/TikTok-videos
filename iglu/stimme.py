"""Legt Adams Aufnahme satzweise auf die 16 Szenen und mischt sie ueber ton.wav: stimme.py ton.wav aus.wav"""
import sys,os,ast,subprocess,numpy as np
from scipy.signal import butter,sosfilt
from scipy.io import wavfile
B=os.path.dirname(os.path.abspath(__file__));PLAN=ast.literal_eval([l for l in open(B+'/film.py') if l.startswith('PLAN=')][0][5:])
SR,x=wavfile.read(sys.argv[1]);x=x/32768;n=len(x)
v=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',B+'/stimme/adam.mp3','-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).astype(float)
# Satz: Anfang, Ende in der Aufnahme (Pausen gemessen), Einsatz nach Szenenbeginn
S=[(0,4.89,.35),(5.43,8.67,-.45),(9.22,13.94,.35),(14.48,17.71,.5),(18.20,23.92,.4),(24.39,27.34,.1),(27.90,31.04,.6),(31.49,33.49,.4),(34.07,38.73,.4),(39.17,42.24,.25),(42.67,47.06,.2),(47.59,50.44,.5),(50.95,54.00,.5),(54.49,56.46,.5),(56.93,59.18,.25),(59.56,60.95,.9)]
sp=np.zeros(n);st=0;alt=-1
for (s,k),(a,b,o) in zip(PLAN,S):
    a=max(0,a-.05);b+=.12;q=v[int(a*SR):int(b*SR)].copy();f=int(.03*SR);q[:f]*=np.linspace(0,1,f);q[-f:]*=np.linspace(1,0,f)
    at=st+o;assert at>alt+.15,(s,at,alt);i=int(at*SR);sp[i:i+len(q)]+=q[:n-i];alt=at+b-a;print(s,round(at,2),round(alt,2),'Szenenende',round(st+k/24,2));st+=k/24
sp=sosfilt(butter(2,75,'high',fs=SR,output='sos'),sp)
an=np.abs(sp)>.02;rms=lambda y:np.sqrt((y**2).mean());sp*=.16/rms(sp[an]);sp=np.tanh(sp*1.15)/1.15
# Bett weicht der Stimme sanft aus (Huellkurve ueber 0,35 s)
h=np.convolve(an[::480].astype(float),np.hanning(70)/np.hanning(70).sum()*2.2,'same').clip(0,1);h=np.interp(np.arange(n),np.arange(len(h))*480,h)
bett=x*(.80*10**(-9.5*h/20))[:,None];y=bett+sp[:,None]
y*=.80/abs(y).max() if abs(y).max()>.80 else 1
print('Stimme/Bett dB',round(20*np.log10(rms(sp[an])/rms(bett[an])),1));wavfile.write(sys.argv[2],SR,(y*32767).astype(np.int16))
