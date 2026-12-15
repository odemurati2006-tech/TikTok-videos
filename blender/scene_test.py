"""5-second test scene: town street, kid waves, a house jolts upward ('Rumms'), camera dollies in.
Run: blender -b -P scene_test.py -- START END OUTDIR"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib as L

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["1", "150", "out"]
start, end, out = int(argv[0]), int(argv[1]), argv[2]

L.reset(); L.setup_render(samples=int(os.environ.get("SAMPLES", "24")))
L.world((0.5, 0.72, 1.0), 1.1); L.sun()
sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, 150

bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, 0)); g = bpy.context.active_object; g.data.materials.append(L.mat(L.GRASS, 0.8))
L.block("road", (0, -6, 0.02), (300, 6, 0.04), (0.35, 0.35, 0.38), 0, rough=0.9)
for x in range(-60, 61, 6): L.block(f"line{x}", (x, -6, 0.05), (2.5, 0.3, 0.02), (0.95, 0.95, 0.95), 0)

L.house("oma", (-13, 6, 0), (0.98, 0.85, 0.6), (0.85, 0.4, 0.25))
ours = L.house("ours", (0, 6, 0), (0.98, 0.9, 0.62), (0.95, 0.5, 0.2), float_h=0.12)
L.house("n1", (13, 6, 0), (0.75, 0.88, 0.98), (0.3, 0.45, 0.85), float_h=2.5)
L.house("n2", (-24, 16, 0), (0.98, 0.75, 0.85), (0.6, 0.3, 0.6), float_h=6.0)
L.house("n3", (22, 20, 0), (0.75, 0.95, 0.75), (0.3, 0.6, 0.3), float_h=11.0)
for i, (x, y) in enumerate([(-7, 3), (7, 2.5), (-19, 4), (19, 4), (-30, 10), (30, 12)]): L.tree(f"tree{i}", (x, y))
for i, (x, y, z) in enumerate([(-20, 60, 26), (15, 70, 30), (40, 55, 22), (-45, 50, 20)]): L.cloud(f"cl{i}", (x, y, z), 2.2)

kid = L.person("kid", (-2.2, -1.5, 0), (1.0, 0.55, 0.15), (0.2, 0.35, 0.75), (0.35, 0.22, 0.1), "happy", rotz=math.radians(-10))
sis = L.person("sis", (2.2, -1.2, 0), (0.75, 0.4, 0.95), (0.45, 0.3, 0.6), (0.55, 0.3, 0.12), "shock", scale=0.9, rotz=math.radians(12), longhair=True)

# animation
for f in range(1, 151, 6):   # kid waves
    L.key(kid["armR"], f, rotation_euler=(0, math.radians(150 + 25 * math.sin(f / 4)), 0))
L.key(kid["armL"], 1, rotation_euler=(0, 0, 0))
L.key(ours, 1, location=(0, 6, 0.12)); L.key(ours, 60, location=(0, 6, 0.12))
L.key(ours, 70, location=(0, 6, 3.2)); L.key(ours, 76, location=(0, 6, 2.8)); L.key(ours, 150, location=(0, 6, 3.0))
L.key(sis["head"], 60, rotation_euler=(0, 0, 0)); L.key(sis["head"], 72, rotation_euler=(math.radians(-25), 0, math.radians(-15)))
cam, tgt = L.camera((3, -16, 3.2), (0, 4, 3.0), lens=24)
L.key(cam, 1, location=(4, -17, 3.0)); L.key(cam, 150, location=(1.5, -12.5, 3.6))
L.key(tgt, 1, location=(0, 4, 2.6)); L.key(tgt, 150, location=(0, 5, 4.2))

os.makedirs(out, exist_ok=True)
sc.render.filepath = os.path.join(os.path.abspath(out), "f_####")
sc.frame_start, sc.frame_end = start, end
bpy.ops.render.render(animation=True)
