"""Lädt die freien Poly-Haven-Dateien (CC0) für die Szene nach assets/"""
import urllib.request,json,os
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets');os.makedirs(A,exist_ok=True)
g=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'iglu-render/1.0'}),timeout=300).read()
F=lambda k:json.loads(g('https://api.polyhaven.com/files/'+k))
for t in('red_brick_03','weathered_planks','brown_mud_03','curly_teddy_natural'):open(f'{A}/{t}_Diffuse.jpg','wb').write(g(F(t)['Diffuse']['1k']['jpg']['url']))
open(f'{A}/snowy_field.hdr','wb').write(g(F('snowy_field')['hdri']['2k']['hdr']['url']))
for m in('fir_sapling_medium','Lantern_01','rusted_spade_01'):
    b=F(m)['gltf']['1k']['gltf'];p=f'{A}/{m}';os.makedirs(p,exist_ok=True);open(f'{p}/{m}.gltf','wb').write(g(b['url']))
    for k,v in b['include'].items():
        q=os.path.normpath(os.path.join(p,k));assert q.startswith(p);os.makedirs(os.path.dirname(q),exist_ok=True);open(q,'wb').write(g(v['url']))
