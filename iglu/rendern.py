"""Rechnet Teil P von N des ganzen Films: rendern.py P N groesse spp schritt [szenen]"""
import subprocess,sys,os,ast
B=os.path.dirname(os.path.abspath(__file__));P,N=int(sys.argv[1]),int(sys.argv[2]);Z,SPP,ST=sys.argv[3],sys.argv[4],int(sys.argv[5]);nur=[int(x) for x in sys.argv[6].split(',')] if len(sys.argv)>6 and sys.argv[6]!='alle' else None
PLAN=ast.literal_eval([l for l in open(B+'/film.py') if l.startswith('PLAN=')][0][5:])
GEW={4:1.3,8:1.7,14:1.6,15:1.5,7:1.2}   # ungefaehrer Aufwand je Bild
A=[(s,f) for s,n in PLAN if not nur or s in nur for f in range(1,n+1,ST)];g=[GEW.get(s,1) for s,_ in A];T=sum(g);acc=0;job={}
for (s,f),w in zip(A,g):
    if int(acc/T*N)==P:job.setdefault(s,[]).append(f)
    acc+=w
print('Teil',P,{s:(q[0],q[-1],len(q)) for s,q in job.items()},flush=True)
for s,q in job.items():
    fehlt=q
    for _ in range(3):
        fehlt=[f for f in q if not os.path.exists(f'{B}/fr/s{s}_{f:04d}.png')]
        if not fehlt:break
        subprocess.run([sys.executable,B+'/scene.py',f's{s}',Z,SPP],env={**os.environ,'F':','.join(map(str,fehlt))})
    else:
        if [f for f in q if not os.path.exists(f'{B}/fr/s{s}_{f:04d}.png')]:sys.exit(f'Szene {s} unvollstaendig')
