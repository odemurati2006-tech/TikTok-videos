"""Folge 'Wunderwesen' v2 – Roblox-Look, 30 fps, ~44 s.
Run: blender -b -P scene_wunder2.py -- START END OUTDIR"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib as L
import lib2 as X
from lib2 import K, R

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["1", "1330", "out"]
start, end, out = int(argv[0]), int(argv[1]), argv[2]
FPS = 30; TOTAL = 1330
def F(t): return int(round(t * FPS)) + 1

L.reset()
L.setup_render(res=(int(os.environ.get("RESX", "720")), int(os.environ.get("RESY", "1280"))), samples=int(os.environ.get("SAMPLES", "12")))
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, TOTAL
sc.view_settings.look = "AgX - Punchy"
X.bloom()
S = X.Shots(sc, F)

def emp(name, loc, parent=None, rot=(0, 0, 0), s=1.0):
    e = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(e)
    e.location = loc; e.rotation_euler = rot; e.scale = (s, s, s); e.parent = parent
    return e
B = L.block
def ear(name, loc, r, h, rgb, parent, rot=(0, 0, math.pi / 4)):
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=r, radius2=0, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(L.mat(rgb, 0.4)); o.parent = parent
    m = o.modifiers.new("bev", "BEVEL"); m.width = 0.03; m.segments = 2
    return o
def light(name, kind, loc, rgb, energy, size=None, rot=None):
    d = bpy.data.lights.new(name, kind); d.color = rgb; d.energy = energy
    if size is not None: d.shadow_soft_size = size
    o = bpy.data.objects.new(name, d); bpy.context.collection.objects.link(o); o.location = loc
    if rot: o.rotation_euler = rot
    return o, d
def face_dir(dx, dy): return math.atan2(dx, -dy)

# ---------------- Licht: Tag / Nacht / Morgen ----------------
bg = X.sky()
sunO = L.sun(energy=3.2, angle=4.0)
NIGHT, MORN = F(22.2), F(37.8)
for f, s, e in ((1, 1.0, 3.2), (NIGHT, 0.015, 0.0), (MORN, 1.0, 3.2)):
    K(bg.inputs["Strength"], f, True, default_value=s); K(sunO.data, f, True, energy=e)

# ---------------- Wesen ----------------
ORANGE = (1.0, 0.5, 0.1); CREAM = (1.0, 0.95, 0.88); DARK = (0.06, 0.06, 0.08)
def fox(name, loc, s=1.0, rotz=0.0):
    root = emp(name, loc, rot=(0, 0, rotz), s=s)
    body = emp(name + "_bodyp", (0, 0, 0), parent=root)
    B(name + "_body", (0, 0.1, 0.55), (0.62, 1.0, 0.52), ORANGE, 0.12, parent=body)
    B(name + "_chest", (0, -0.38, 0.52), (0.5, 0.1, 0.42), CREAM, 0.06, parent=body)
    for i, (x, y) in enumerate(((-0.18, -0.25), (0.18, -0.25), (-0.18, 0.45), (0.18, 0.45))):
        B(f"{name}_leg{i}", (x, y, 0.17), (0.18, 0.18, 0.34), (0.22, 0.1, 0.05), 0.05, parent=body)
    tail = emp(name + "_tailpiv", (0, 0.6, 0.68), parent=body, rot=(R(40), 0, 0))
    B(name + "_tail", (0, 0.38, 0), (0.36, 0.76, 0.36), ORANGE, 0.14, parent=tail)
    B(name + "_tailtip", (0, 0.84, 0), (0.34, 0.24, 0.34), CREAM, 0.12, parent=tail)
    head = emp(name + "_head", (0, -0.45, 0.98), parent=body)
    B(name + "_skull", (0, 0, 0), (0.6, 0.52, 0.52), ORANGE, 0.14, parent=head)
    B(name + "_cheek", (0, -0.2, -0.12), (0.62, 0.2, 0.22), CREAM, 0.08, parent=head)
    B(name + "_snout", (0, -0.34, -0.08), (0.3, 0.26, 0.22), CREAM, 0.08, parent=head)
    B(name + "_nose", (0, -0.48, -0.02), (0.11, 0.06, 0.08), DARK, 0.03, parent=head)
    for x in (-0.15, 0.15):
        B(f"{name}_eye{x}", (x, -0.265, 0.08), (0.1, 0.03, 0.13), DARK, 0.03, parent=head)
        B(f"{name}_eyeg{x}", (x - 0.02, -0.28, 0.12), (0.035, 0.02, 0.04), (1, 1, 1), 0.01, emit=2.0, parent=head)
        ear(f"{name}_ear{x}", (x * 1.3, 0.02, 0.4), 0.16, 0.34, ORANGE, head)
        ear(f"{name}_earin{x}", (x * 1.3, -0.04, 0.38), 0.09, 0.22, DARK, head)
    return root, head, tail, body

def wag(tail, f0, f1, step=6, amp=25):
    for i, f in enumerate(range(f0, f1, step)):
        K(tail, f, rotation_euler=(R(40), 0, R(amp if i % 2 else -amp)))

def dragon(name, loc, s=1.0, rotz=0.0):
    root = emp(name, loc, rot=(0, 0, rotz), s=s); RED = (0.92, 0.16, 0.12)
    B(name + "_body", (0, 0, 0.5), (0.62, 0.9, 0.58), RED, 0.14, parent=root)
    B(name + "_belly", (0, -0.32, 0.45), (0.44, 0.1, 0.42), (1.0, 0.85, 0.3), 0.05, parent=root)
    head = emp(name + "_head", (0, -0.5, 0.98), parent=root)
    B(name + "_skull", (0, 0, 0), (0.52, 0.56, 0.46), RED, 0.14, parent=head)
    B(name + "_snout", (0, -0.36, -0.08), (0.38, 0.32, 0.26), RED, 0.08, parent=head)
    for x in (-0.13, 0.13):
        B(f"{name}_eye{x}", (x, -0.285, 0.1), (0.1, 0.03, 0.12), DARK, 0.03, parent=head)
        B(f"{name}_eyeg{x}", (x - 0.02, -0.3, 0.13), (0.035, 0.02, 0.04), (1, 1, 1), 0.01, emit=2.0, parent=head)
        ear(f"{name}_horn{x}", (x, 0.1, 0.33), 0.07, 0.3, (1.0, 0.9, 0.5), head)
    wings = []
    for side in (-1, 1):
        w = emp(f"{name}_wing{side}", (side * 0.3, 0.05, 0.78), parent=root)
        B(f"{name}_wingm{side}", (side * 0.45, 0, 0), (0.9, 0.5, 0.06), (0.75, 0.08, 0.1), 0.03, parent=w)
        wings.append((w, side))
    tl = emp(name + "_tailp", (0, 0.4, 0.4), parent=root)
    B(name + "_tail", (0, 0.3, 0), (0.24, 0.62, 0.24), RED, 0.08, parent=tl)
    fire = emp(name + "_fire", (0, -0.55, -0.05), parent=head)
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.3, radius2=0.03, depth=1.1, location=(0, -0.55, 0), rotation=(R(-90), 0, 0))
    fo = bpy.context.active_object; fo.parent = fire; fo.data.materials.append(L.mat((1.0, 0.55, 0.1), 0.5, emit=14.0))
    return root, head, wings, fire, tl

def flap(wings, f0, f1, step=4, a=40):
    for i, f in enumerate(range(f0, f1, step)):
        for w, side in wings: K(w, f, rotation_euler=(0, R(side * (a if i % 2 else -a * 0.6)), 0))

def owl(name, loc, s=1.0, rotz=0.0):
    root = emp(name, loc, rot=(0, 0, rotz), s=s); BR = (0.55, 0.38, 0.22)
    B(name + "_body", (0, 0, 0.45), (0.62, 0.52, 0.7), BR, 0.16, parent=root)
    B(name + "_belly", (0, -0.27, 0.4), (0.42, 0.06, 0.46), (0.88, 0.78, 0.58), 0.05, parent=root)
    head = emp(name + "_head", (0, 0, 0.98), parent=root)
    B(name + "_skull", (0, 0, 0), (0.66, 0.56, 0.48), BR, 0.16, parent=head)
    eyes = []
    for x in (-0.16, 0.16):
        B(f"{name}_eyew{x}", (x, -0.285, 0.02), (0.24, 0.03, 0.24), (1, 1, 1), 0.05, parent=head)
        eyes.append(B(f"{name}_eyep{x}", (x, -0.31, 0.02), (0.11, 0.03, 0.11), (1.0, 0.75, 0.05), 0.03, emit=1.0, parent=head))
        ear(f"{name}_tuft{x}", (x * 1.6, 0, 0.32), 0.08, 0.26, BR, head)
    ear(name + "_beak", (0, -0.31, -0.13), 0.06, 0.15, (1.0, 0.6, 0.1), head, rot=(R(180), 0, R(45)))
    return root, head, eyes

def cloudwolf(name, loc, s=1.0, rotz=0.0, rgb=(0.96, 0.97, 1.0), emit=0.35, eye_emit=5.0):
    root = emp(name, loc, rot=(0, 0, rotz), s=s)
    body = emp(name + "_bodyp", (0, 0, 0), parent=root)
    B(name + "_body", (0, 0.1, 0.85), (0.85, 1.6, 0.78), rgb, 0.3, emit=emit, parent=body)
    legs = []
    for i, (x, y) in enumerate(((-0.26, -0.5), (0.26, -0.5), (-0.26, 0.7), (0.26, 0.7))):
        lp = emp(f"{name}_legp{i}", (x, y, 0.65), parent=body)
        B(f"{name}_leg{i}", (0, 0, -0.32), (0.26, 0.26, 0.66), rgb, 0.1, emit=emit, parent=lp); legs.append(lp)
    head = emp(name + "_head", (0, -0.9, 1.4), parent=body)
    B(name + "_skull", (0, 0, 0), (0.72, 0.62, 0.62), rgb, 0.24, emit=emit, parent=head)
    B(name + "_snout", (0, -0.42, -0.12), (0.36, 0.36, 0.28), rgb, 0.12, emit=emit, parent=head)
    B(name + "_nose", (0, -0.61, -0.06), (0.12, 0.05, 0.09), DARK, 0.03, parent=head)
    eyes = []
    for x in (-0.17, 0.17):
        eyes.append(B(f"{name}_eye{x}", (x, -0.315, 0.08), (0.12, 0.03, 0.1), (0.25, 0.6, 1.0), 0.02, emit=eye_emit, parent=head))
        ear(f"{name}_ear{x}", (x * 1.4, 0, 0.44), 0.15, 0.36, rgb, head)
    for i, (dx, dy, dz, r) in enumerate(((0, 0.95, 1.05, 0.38), (0.32, 0.2, 1.28, 0.32), (-0.32, -0.2, 1.24, 0.32), (0, 1.35, 1.3, 0.28), (0.2, -0.5, 1.25, 0.28))):
        L.sphere(f"{name}_puff{i}", (dx, dy, dz), r, rgb, emit=emit + 0.1, parent=body)
    tl = emp(name + "_tailp", (0, 0.9, 1.1), parent=body, rot=(R(40), 0, 0))
    L.sphere(name + "_tail", (0, 0.35, 0), 0.32, rgb, emit=emit + 0.1, parent=tl)
    return root, head, legs, eyes, body

def gallop(legs, body, f0, f1, step=4, a=35):
    for i, f in enumerate(range(f0, f1, step)):
        s = 1 if i % 2 else -1
        for j, lp in enumerate(legs): K(lp, f, rotation_euler=(R(a * s * (1 if j < 2 else -1)), 0, 0))
        K(body, f, location=(0, 0, 0.15 if i % 2 else 0))

def slime(name, loc, s=1.0):
    root = emp(name, loc, s=s)
    B(name + "_b", (0, 0, 0.35), (0.7, 0.7, 0.7), (0.3, 0.85, 1.0), 0.22, rough=0.1, emit=0.6, parent=root)
    for x in (-0.14, 0.14): B(f"{name}_e{x}", (x, -0.36, 0.45), (0.09, 0.03, 0.14), DARK, 0.03, parent=root)
    return root

# ================= SET 1: STADT (x=0) =================
X.plate("base", (0, 0, -0.25), (260, 120, 0.5), (0.3, 0.72, 0.3))
X.plate("road", (0, -6, 0.02), (260, 6, 0.04), (0.38, 0.38, 0.42))
X.plate("walk", (0, -2.2, 0.06), (260, 1.6, 0.12), (0.75, 0.75, 0.78))
for x in range(-120, 121, 6): B(f"line{x}", (x, -6, 0.06), (2.5, 0.3, 0.02), (0.98, 0.95, 0.6), 0)
HOUSES = [(-28, (0.98, 0.75, 0.85), (0.6, 0.3, 0.6)), (-14, (0.98, 0.85, 0.6), (0.85, 0.4, 0.25)), (0, (0.98, 0.92, 0.62), (0.95, 0.5, 0.2)),
          (14, (0.7, 0.85, 1.0), (0.25, 0.45, 0.9)), (28, (0.75, 0.95, 0.75), (0.3, 0.6, 0.3)), (42, (1.0, 0.8, 0.7), (0.8, 0.25, 0.25)),
          (56, (0.85, 0.8, 1.0), (0.45, 0.35, 0.8))]
for i, (x, w, r) in enumerate(HOUSES): L.house(f"h{i}", (x, 6, 0), w, r)
for i, (x, y) in enumerate([(-21, 3), (-7, 3), (7, 2.5), (21, 3.5), (35, 3), (49, 3)]): L.tree(f"tree{i}", (x, y))
for i, (x, y, z) in enumerate([(-20, 60, 26), (15, 70, 30), (40, 55, 22), (-45, 65, 28)]): L.cloud(f"cl{i}", (x, y, z), 2.4)
# Leute mit Wesen
t1 = X.avatar("t1", (-8, -2.2, 0), (0.95, 0.25, 0.3), (0.2, 0.25, 0.45), hair=(0.3, 0.2, 0.1), rotz=R(-90))
td, tdh, tdw, tdf, _ = dragon("tdrag", (-8, -2.2, 3.6), 0.6, R(-90)); tdf.scale = (0.01,) * 3
t2 = X.avatar("t2", (8, -7.5, 0), (0.6, 0.3, 0.9), (0.25, 0.25, 0.3), skin=X.SKIN, hair=(0.1, 0.05, 0.05), rotz=R(90), longhair=True)
tw, twh, twl, _, twb = cloudwolf("twolf", (10, -8.4, 0), 0.75, R(90))
t3 = X.avatar("t3", (-1.5, -2.6, 0), (0.15, 0.5, 0.95), (0.2, 0.6, 0.25), hat="cap", rotz=R(15))   # klassischer Noob-Look
o3, o3h, _ = owl("towl", (-0.72, -2.6, 2.02), 0.5, R(15))
gma = X.avatar("gma", (-14, -2.0, 0), (0.75, 0.55, 0.85), (0.35, 0.3, 0.4), skin=X.SKIN, hair=(0.85, 0.85, 0.88), rotz=R(90))
sl = slime("slime", (-12.6, -2.0, 0), 0.75)
T_END = F(5.8)
for P, a, b in ((t1, (-8, -2.2), (4, -2.2)), (t2, (8, -7.5), (-4, -7.5))):
    K(P["root"], 1, location=(*a, 0)); K(P["root"], T_END, location=(*b, 0)); X.walk(P, 1, T_END, 18, 28)
K(td, 1, location=(-8, -2.2, 3.6)); K(td, T_END, location=(4, -2.2, 4.0)); flap(tdw, 1, T_END, 5)
K(tw, 1, location=(10, -8.4, 0)); K(tw, T_END, location=(-2, -8.4, 0)); gallop(twl, twb, 1, T_END, 6, 22)
X.idle(t3, 1, T_END, 0.5); X.init_face(t3, "smile")
K(gma["root"], F(4.0), location=(-14, -2.0, 0)); K(gma["root"], F(5.9), location=(-10.6, -2.0, 0)); X.walk(gma, F(4.0), F(5.9), 22, 20)
for i, f in enumerate(range(F(4.0), F(5.9), 5)):
    K(sl, f, location=(-12.6 + 3.4 * (f - F(4.0)) / (F(5.9) - F(4.0)), -2.9, 0.55 if i % 2 else 0.0), scale=(0.75, 0.75, 0.65 if i % 2 == 0 else 0.82))
S.add(0.0, 2.4, (2, -34, 16), (2, 0, 2), 26, (0, -17, 5), (0, -2, 2.6))
S.add(4.0, 5.8, (-13.5, -9.0, 2.2), (-12.0, -2.0, 1.6), 30, (-11.0, -8.6, 2.0), (-10.2, -2.0, 1.6))

# ================= SET 2: KÜCHE (x=400) =================
KX = 400
X.plate("k_floor", (KX, 0, -0.2), (18, 18, 0.4), (0.82, 0.62, 0.42), 2.0)
for nm, loc, size in (("k_wall", (KX, 6.2, 4), (18, 0.4, 8)), ("k_wall3", (KX, -9, 4), (18, 0.4, 8)), ("k_wall2", (KX - 8, 0, 4), (0.4, 18, 8)), ("k_wall4", (KX + 8, 0, 4), (0.4, 18, 8))):
    B(nm, loc, size, (0.98, 0.9, 0.7), 0.05)
B("k_stripe", (KX, 5.95, 1.2), (18, 0.1, 0.3), (0.85, 0.45, 0.3), 0.02)
B("k_win", (KX + 2.5, 5.95, 4.6), (3.2, 0.1, 2.4), (0.75, 0.9, 1.0), 0.03, rough=0.1, emit=1.5)
B("k_cab", (KX - 3.5, 5.3, 1.4), (5, 1.4, 2.8), (0.55, 0.75, 0.9), 0.08)
B("k_table", (KX, 0, 1.6), (4.4, 2.8, 0.25), (0.62, 0.4, 0.22), 0.08)
for x in (-1.9, 1.9):
    for y in (-1.1, 1.1): B(f"k_tl{x}{y}", (KX + x, y, 0.75), (0.25, 0.25, 1.5), (0.52, 0.32, 0.17), 0.04)
B("k_pillow", (KX, -0.2, 1.84), (1.3, 1.3, 0.22), (0.85, 0.2, 0.25), 0.12)
light("k_lamp", "POINT", (KX, -1, 6.5), (1, 0.9, 0.75), 900, 2.0)
EGG = (KX, -0.2, 2.6); EGC = (0.92, 0.96, 1.0)
import bmesh
def egg_half(name, loc, top, rgb):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, segments=40, ring_count=20, location=(0, 0, 0))
    o = bpy.context.active_object; o.name = name; o.scale = (1, 1, 1.35); bpy.ops.object.transform_apply(scale=True)
    bm = bmesh.new(); bm.from_mesh(o.data)
    # Zickzack-Bruchkante
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0.05), plane_no=(0, 0, 1), clear_inner=top, clear_outer=not top)
    bm.to_mesh(o.data); bm.free()
    sol = o.modifiers.new("sol", "SOLIDIFY"); sol.thickness = 0.04
    bpy.ops.object.shade_smooth(); o.data.materials.append(L.mat(rgb, 0.3)); o.location = loc
    return o
egg_bot = egg_half("egg_bot", EGG, False, EGC); egg_top = egg_half("egg_top", EGG, True, EGC)
for i, (a, z) in enumerate(((0, 0.3), (1.7, -0.15), (3.4, 0.45), (4.8, -0.05), (2.5, 0.15), (5.6, 0.4))):
    L.sphere(f"egg_sp{i}", (0.45 * math.cos(a), 0.45 * math.sin(a), z), 0.11, (0.4, 0.6, 1.0), parent=egg_top if z > 0.05 else egg_bot)
eo, eg = light("eggglow", "POINT", (KX, -1.2, 3.1), (0.6, 0.8, 1.0), 0)
K(eg, 1, energy=0); K(eg, F(2.4), energy=120); K(eg, F(14.3), energy=100); K(eg, F(15.5), energy=250); K(eg, F(16.6), energy=700); K(eg, F(17.6), energy=60)
narr = X.avatar("narr", (KX, -3.1, 0), (0.2, 0.55, 1.0), (0.2, 0.22, 0.35), hair=(0.18, 0.1, 0.06), rotz=R(180), extra_faces=("shock", "sad", "laugh"))
mom = X.avatar("mom", (KX - 2.7, 1.9, 0), (0.95, 0.45, 0.6), (0.3, 0.3, 0.45), skin=X.SKIN, hair=(0.35, 0.2, 0.1), rotz=face_dir(2.7, -2.1), longhair=True, extra_faces=("laugh",))
dad = X.avatar("dad", (KX + 2.7, 1.9, 0), (0.35, 0.4, 0.5), (0.2, 0.2, 0.3), skin=X.SKIN, hair=(0.1, 0.08, 0.05), rotz=face_dir(-2.7, -2.1), scale=1.06, extra_faces=("laugh",))
ben = X.avatar("ben", (KX + 3.3, -1.5, 0), (0.25, 0.8, 0.3), (0.3, 0.25, 0.2), hat="cap", rotz=face_dir(-3.3, 1.3), scale=0.96, extra_faces=("laugh",))
for P, k in ((narr, "smile"), (mom, "smile"), (dad, "smile"), (ben, "smile")): X.init_face(P, k)
X.idle(narr, F(14.3), F(22.2), 0.2); X.idle(mom, F(14.3), F(20.7), 1.1, 0.8); X.idle(dad, F(14.3), F(20.7), 2.0, 0.8); X.idle(ben, F(14.3), F(19.6), 3.0)
X.set_face(narr, "shock", F(15.6)); X.set_face(narr, "smile", F(17.6)); X.set_face(narr, "sad", F(20.0))
for P in (mom, dad): X.set_face(P, "laugh", F(20.7))
X.set_face(ben, "laugh", F(19.6)); X.laugh(ben, F(19.6), F(22.2)); X.laugh(mom, F(20.7), F(22.2), 7); X.laugh(dad, F(20.7), F(22.2), 7)
for f in range(F(15.5), F(16.5), 2):
    a = R(7 * (1 if f % 4 < 2 else -1)); K(egg_top, f, rotation_euler=(0, a, 0)); K(egg_bot, f, rotation_euler=(0, a, 0))
K(egg_top, F(16.5), rotation_euler=(0, 0, 0), location=EGG); K(egg_bot, F(16.5), rotation_euler=(0, 0, 0))
K(egg_top, F(16.6), location=EGG); K(egg_top, F(17.0), location=(KX + 1.4, -0.8, 4.3), rotation_euler=(R(70), R(90), 0))
K(egg_top, F(17.5), location=(KX + 2.6, -0.5, 1.95), rotation_euler=(R(175), R(150), 0))
kfox, kfh, kft, _ = fox("kfox", (KX, -0.2, 2.3), 0.6)
K(kfox, 1, scale=(0.001,) * 3); K(kfox, F(17.3), scale=(0.001,) * 3); K(kfox, F(17.7), scale=(0.68,) * 3); K(kfox, F(17.9), scale=(0.6,) * 3)
wag(kft, F(17.6), F(22.2)); K(kfh, F(17.7), rotation_euler=(0, 0, 0)); K(kfh, F(18.1), rotation_euler=(R(-8), 0, R(18)))
S.add(2.4, 4.0, (KX + 0.9, -3.4, 3.2), EGG, 45, (KX + 0.5, -2.5, 2.95), EGG)
S.add(14.3, 15.5, (KX + 1.3, 0.6, 3.6), (KX, -3.1, 2.5), 40, (KX + 1.1, 0.0, 3.4), (KX, -3.1, 2.5))
S.add(15.5, 17.5, (KX + 0.6, -3.0, 2.95), (KX, -0.2, 2.65), 55, (KX + 0.35, -2.3, 2.85), (KX, -0.2, 2.65))
S.add(17.5, 18.3, (KX - 0.5, -2.3, 3.0), (KX, -0.2, 2.75), 45, (KX - 0.35, -1.9, 2.95), (KX, -0.2, 2.8))
S.add(19.6, 20.7, (KX + 1.2, -0.4, 3.0), (KX + 3.3, -1.5, 2.45), 42, (KX + 1.6, -0.7, 2.9), (KX + 3.3, -1.5, 2.45))
S.add(20.7, 22.2, (KX + 0.5, -8.2, 4.6), (KX, 0.2, 2.4), 28, (KX + 0.2, -6.8, 4.2), (KX, 0.2, 2.4))

# Hand-Großaufnahme
HX = KX + 40
X.plate("h_tbl", (HX, 0, 0.5), (10, 8, 0.4), (0.62, 0.4, 0.22))
B("h_bg", (HX, 4, 3), (12, 0.3, 8), (0.98, 0.9, 0.7), 0.05)
B("h_arm", (HX + 1.0, -0.8, 1.55), (0.62, 2.4, 0.62), (0.2, 0.55, 1.0), 0.06)
B("h_hand", (HX, -0.2, 1.55), (1.5, 1.3, 0.34), X.YELLOW, 0.14)
light("h_l", "AREA", (HX - 1.5, -3.5, 4), (1, 0.95, 0.85), 250, rot=(R(45), 0, R(-25)))
hfox, hfh, hft, _ = fox("hfox", (HX - 0.05, -0.3, 1.72), 0.62, R(-18))
wag(hft, F(18.3), F(19.7), 5, 30); K(hfh, F(18.3), rotation_euler=(0, 0, 0)); K(hfh, F(18.9), rotation_euler=(R(-14), R(18), 0)); K(hfh, F(19.5), rotation_euler=(R(-10), R(-12), R(8)))
S.add(18.3, 19.6, (HX - 0.4, -3.9, 2.6), (HX - 0.05, -0.3, 2.05), 42, (HX - 0.25, -3.2, 2.5), (HX - 0.05, -0.3, 2.1))

# ================= SET 3: BÄCKEREI (x=100) =================
BX = 100
X.plate("b_floor", (BX, 0, -0.2), (16, 16, 0.4), (0.75, 0.55, 0.4))
B("b_wall", (BX, 5, 4), (16, 0.4, 8), (0.98, 0.85, 0.6), 0.05)
B("b_wall2", (BX - 8, 0, 4), (0.4, 16, 8), (0.98, 0.85, 0.6), 0.05)
B("b_oven", (BX + 2.6, 4, 2.3), (3.6, 1.8, 4.6), (0.62, 0.35, 0.28), 0.16)
B("b_ovenrim", (BX + 2.6, 3.06, 1.85), (2.4, 0.08, 1.6), (0.3, 0.18, 0.14), 0.05)
mouth = B("b_ovenmouth", (BX + 2.6, 3.02, 1.85), (2.0, 0.08, 1.2), (1.0, 0.45, 0.1), 0.05, emit=0.3)
B("b_counter", (BX - 1.2, 0, 1.2), (5, 2, 2.4), (0.95, 0.9, 0.82), 0.1)
for i, x in enumerate((-2.6, -1.5, -0.4)): L.sphere(f"b_bread{i}", (BX + x, -0.2, 2.62), 0.38, (0.85, 0.55, 0.25), squash=0.6)
baker = X.avatar("baker", (BX - 1.4, 2.3, 0), (0.97, 0.97, 0.97), (0.3, 0.3, 0.35), skin=X.SKIN, hat="chef", rotz=R(-20))
X.init_face(baker, "smile"); X.idle(baker, F(5.8), F(8.1), 0.3)
bd, bdh, bdw, bdf, _ = dragon("bdrag", (BX + 0.9, -0.2, 2.42), 0.8, R(-70))
fl, fd = light("fireL", "POINT", (BX + 2.0, 1.4, 3.0), (1, 0.5, 0.15), 0)
K(bdf, 1, scale=(0.01,) * 3); K(bdf, F(6.9), scale=(0.01,) * 3); K(bdf, F(7.3), scale=(1.3,) * 3); K(bdf, F(8.0), scale=(1.1,) * 3)
K(fd, F(6.9), energy=0); K(fd, F(7.3), energy=1100); K(fd, F(8.0), energy=700)
mm = mouth.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
K(mm, F(6.9), default_value=0.3); K(mm, F(7.6), default_value=12.0)
K(bdh, F(6.6), rotation_euler=(0, 0, 0)); K(bdh, F(7.0), rotation_euler=(R(-14), 0, R(-12)))
flap(bdw, F(5.8), F(8.1), 4)
S.add(5.8, 8.0, (BX - 2.8, -6.2, 4.0), (BX + 0.8, 1.5, 2.7), 30, (BX - 1.2, -4.4, 3.4), (BX + 1.4, 1.5, 2.6))

# ================= SET 4: SCHULE (x=200) =================
SX = 200
X.plate("s_floor", (SX, 0, -0.2), (16, 16, 0.4), (0.7, 0.62, 0.52))
B("s_wall", (SX, 5, 4), (16, 0.4, 8), (0.85, 0.92, 0.88), 0.05)
B("s_board", (SX, 4.75, 4.3), (7, 0.15, 3), (0.12, 0.35, 0.25), 0.05)
B("s_frame", (SX, 4.8, 4.3), (7.4, 0.1, 3.4), (0.55, 0.35, 0.2), 0.05)
for i, x in enumerate((-2.5, 0, 2.5)): B(f"s_line{i}", (SX + x, 4.66, 4.6), (1.6, 0.02, 0.08), (0.95, 0.95, 0.95), 0.0, emit=0.5)
teach = X.avatar("teach", (SX - 1.0, 2.2, 0), (0.6, 0.25, 0.7), (0.2, 0.2, 0.3), skin=X.SKIN, hair=(0.55, 0.3, 0.15), longhair=True, rotz=R(20))
X.init_face(teach, "smile"); X.idle(teach, F(8.0), F(10.8), 1.5)
ow, owh, oweyes = owl("sowl", (SX - 0.2, 2.2, 2.02), 0.68, R(20))
B("s_desk", (SX + 2.2, -2.2, 1.3), (2.2, 1.4, 0.2), (0.75, 0.55, 0.3), 0.05)
stud = X.avatar("stud", (SX + 2.2, -3.2, 0), (1.0, 0.6, 0.15), (0.2, 0.3, 0.6), hair=(0.6, 0.35, 0.1), rotz=R(200), extra_faces=("scared",))
X.init_face(stud, "smile"); X.set_face(stud, "scared", F(10.0))
K(owh, F(8.0), rotation_euler=(0, 0, 0)); K(owh, F(9.8), rotation_euler=(0, 0, 0)); K(owh, F(10.05), rotation_euler=(R(-8), 0, R(-55)))
for e in oweyes:
    mi = e.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    K(mi, F(9.8), default_value=1.0); K(mi, F(10.05), default_value=14.0)
S.add(8.0, 9.8, (SX - 2.5, -5.6, 3.6), (SX - 0.4, 2.2, 3.0), 32, (SX - 1.4, -3.6, 3.4), (SX - 0.3, 2.2, 3.1))
S.add(9.8, 10.8, (SX - 0.6, 0.1, 3.4), (SX - 0.2, 2.2, 3.0), 40, (SX - 0.5, 0.5, 3.35), (SX - 0.2, 2.2, 3.0))

# ================= SET 5: BEN + WOLKENWOLF (x=300) =================
WX = 300
for i, (x, y) in enumerate([(WX - 8, 8), (WX + 9, 10), (WX - 14, 14), (WX + 15, 6)]): L.tree(f"wt{i}", (x, y))
for i, (x, y, z) in enumerate([(WX - 15, 50, 20), (WX + 12, 60, 24)]): L.cloud(f"wcl{i}", (x, y, z), 2.2)
ben2 = X.avatar("ben2", (WX - 1.8, 0, 0), (0.25, 0.8, 0.3), (0.3, 0.25, 0.2), hat="cap", rotz=R(-25), extra_faces=("laugh",))
X.init_face(ben2, "smile"); X.set_face(ben2, "laugh", F(12.2))
cw, cwh, cwl, _, cwb = cloudwolf("cwolf", (WX + 2.5, 1.0, 0), 1.6, R(-70))
K(cw, F(10.8), location=(WX + 6, 3, 0)); K(cw, F(12.0), location=(WX + 3.2, 1.6, 1.8)); K(cw, F(12.6), location=(WX + 2.6, 1.0, 0))
gallop(cwl, cwb, F(10.8), F(12.6), 4, 30)
K(cwh, F(12.8), rotation_euler=(0, 0, 0)); K(cwh, F(13.3), rotation_euler=(R(-28), 0, 0)); K(cwh, F(14.3), rotation_euler=(R(4), 0, R(10)))
K(ben2["armR"], F(10.8), rotation_euler=(0, 0, 0)); K(ben2["armR"], F(11.6), rotation_euler=(R(-165), 0, 0))
X.idle(ben2, F(10.8), F(14.3), 0.9)
S.add(10.8, 12.2, (WX + 1.0, -12.0, 3.2), (WX + 1.5, 1.0, 2.4), 28, (WX + 1.0, -10.5, 3.0), (WX + 1.5, 1.0, 2.8))
S.add(12.2, 14.3, (WX + 0.6, -3.6, 0.8), (WX + 2.4, 1.0, 3.4), 24, (WX + 0.2, -4.6, 0.7), (WX + 2.4, 1.0, 4.2))

# ================= SET 6: KINDERZIMMER, NACHT (x=500) =================
NX = 500
X.plate("n_floor", (NX, 0, -0.2), (16, 16, 0.4), (0.55, 0.42, 0.32))
WALL = (0.32, 0.38, 0.62)
for nm, x0, x1 in (("n_wallL", -8, -1.9), ("n_wallR", 1.9, 8)):
    B(nm, (NX + (x0 + x1) / 2, 5, 4), (x1 - x0, 0.4, 8), WALL, 0.04)
B("n_wallB", (NX, 5, 0.95), (3.8, 0.4, 1.9), WALL, 0.04); B("n_wallT", (NX, 5, 6.9), (3.8, 0.4, 2.2), WALL, 0.04)
B("n_wall2", (NX - 8, 0, 4), (0.4, 16, 8), WALL, 0.04)
B("n_sill", (NX, 4.55, 1.9), (4.2, 1.1, 0.22), (0.92, 0.92, 0.96), 0.05)
for i, (x, z, w, h) in enumerate(((-1.9, 3.85, 0.16, 3.9), (1.9, 3.85, 0.16, 3.9), (0, 3.85, 0.12, 3.9), (0, 5.8, 3.9, 0.16), (0, 3.9, 3.9, 0.1))):
    B(f"n_frame{i}", (NX + x, 5.0, z), (w, 0.3, h), (0.92, 0.92, 0.96), 0.03)
B("n_bed", (NX - 4.5, 1.4, 0.7), (3.2, 5.2, 1.0), (0.85, 0.25, 0.3), 0.18)
B("n_pillow", (NX - 4.5, 3.3, 1.42), (2.2, 1.0, 0.42), (0.95, 0.95, 1), 0.18)
B("n_rug", (NX + 0.5, -1.0, 0.03), (5, 4, 0.05), (0.95, 0.75, 0.3), 0.02)
B("n_poster", (NX - 5.0, 4.78, 4.2), (2.0, 0.05, 2.6), (0.95, 0.55, 0.2), 0.02)
B("n_desk", (NX + 5.5, 3.6, 1.2), (3.0, 1.6, 0.2), (0.6, 0.42, 0.25), 0.05)
B("n_lampb", (NX + 6.2, 3.8, 1.7), (0.5, 0.5, 0.8), (0.2, 0.2, 0.25), 0.05)
B("n_lamps", (NX + 6.2, 3.8, 2.25), (0.8, 0.8, 0.4), (1.0, 0.85, 0.5), 0.1, emit=4.0)
# draußen
X.plate("o_ground", (NX, 32, -0.2), (90, 50, 0.4), (0.25, 0.4, 0.3))
for i, x in enumerate((-12, 10)): L.house(f"oh{i}", (NX + x, 34, 0), (0.6, 0.65, 0.8), (0.3, 0.3, 0.45))
for i, x in enumerate((-4, 5)): L.tree(f"ot{i}", (NX + x, 20))
L.sphere("moon", (NX + 6, 70, 26), 3.4, (0.9, 0.93, 1.0), emit=8.0)
mlo, ml = light("moonL", "AREA", (NX + 2, 9, 7), (0.55, 0.65, 1.0), 0, rot=(R(-115), 0, R(10)))
ml.shape = "RECTANGLE"; ml.size, ml.size_y = 3.6, 3.8
mlo.visible_camera = False; mlo.visible_glossy = False
fo2, fill = light("fill", "POINT", (NX + 1, -6, 7), (0.45, 0.5, 1.0), 0, 4.0)
lo, ld = light("deskL", "POINT", (NX + 6.2, 3.0, 2.6), (1, 0.75, 0.4), 0, 0.5)
for f, on in ((1, False), (NIGHT, True), (MORN, False)):
    K(ml, f, True, energy=1100 if on else 0); K(fill, f, True, energy=450 if on else 0); K(ld, f, True, energy=160 if on else 0)
narr2 = X.avatar("narr2", (NX - 3.4, -0.6, 0), (0.2, 0.55, 1.0), (0.2, 0.22, 0.35), hair=(0.18, 0.1, 0.06), rotz=R(160), extra_faces=("scared", "shock"))
X.init_face(narr2, "smile"); X.set_face(narr2, "scared", F(22.6)); X.set_face(narr2, "shock", F(28.6))
X.idle(narr2, NIGHT, F(37.8), 0.4, 0.6)
K(narr2["head"], F(30.5), rotation_euler=(0, 0, 0)); K(narr2["head"], F(31.3), rotation_euler=(R(-25), 0, R(10)))
# Wolf als Monster (dunkel, blaue Augen) + Krallen am Fenster
nw, nwh, nwl, nweyes, nwb = cloudwolf("nwolf", (NX + 0.2, 8.6, 0.6), 2.4, 0, rgb=(0.3, 0.32, 0.4), emit=0.0, eye_emit=0.0)
claws = emp("claws", (NX + 0.6, 5.35, 4.6))
for j in range(3):
    B(f"claw{j}", (j * 0.32 - 0.32, 0, 0), (0.1, 0.12, 0.9), (0.85, 0.85, 0.9), 0.03, rough=0.2, parent=claws)
B("pawc", (0, 0.25, 0.55), (1.2, 0.5, 0.6), (0.3, 0.32, 0.4), 0.15, parent=claws)
K(claws, 1, location=(NX + 0.6, 6.5, 4.6)); K(claws, F(22.5), location=(NX + 0.6, 6.5, 4.6))
K(claws, F(22.7), location=(NX + 0.6, 5.35, 4.8)); K(claws, F(25.4), location=(NX + 0.6, 5.35, 3.0)); K(claws, F(25.6), location=(NX + 0.6, 6.8, 3.0))
for e in nweyes:
    mi = e.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    K(mi, 1, default_value=0.0); K(mi, F(25.4), default_value=0.0); K(mi, F(26.0), default_value=30.0)
K(nw, 1, location=(NX + 0.2, 8.6, 0.6), rotation_euler=(0, 0, 0)); K(nw, F(32.3), location=(NX + 0.2, 8.6, 0.6), rotation_euler=(0, 0, 0))
K(nwh, F(32.3), rotation_euler=(0, 0, 0)); K(nwh, F(32.8), rotation_euler=(R(-35), 0, 0))
K(nw, F(32.9), location=(NX + 0.2, 9.0, 0.6), rotation_euler=(0, 0, R(180))); K(nw, F(33.3), location=(NX + 0.8, 11.0, 0.4), rotation_euler=(0, 0, R(172)))
K(nw, F(34.8), location=(NX + 3.0, 26, 0.0), rotation_euler=(0, 0, R(172))); K(nw, F(37.8), location=(NX + 3.0, 26.4, 0.0), rotation_euler=(0, 0, R(172)))
gallop(nwl, nwb, F(33.0), F(34.8), 4, 35)
K(nwh, F(34.9), rotation_euler=(R(5), 0, 0)); K(nwh, F(35.6), rotation_euler=(R(5), 0, R(140)))
# Mondlicht enthüllt weißes Fell: Spot auf den Wolf
spo, spd = light("revealL", "SPOT", (NX + 3, 15, 14), (0.85, 0.9, 1.0), 0, rot=(R(35), 0, R(170)))
K(spd, 1, True, energy=0); K(spd, F(34.4), energy=0); K(spd, F(35.5), energy=60000)
spc = spo.constraints.new("TRACK_TO"); spc.target = nw; spc.track_axis = "TRACK_NEGATIVE_Z"; spc.up_axis = "UP_Y"
nwmat = bpy.data.objects["nwolf_body"].data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
K(nwmat, F(34.4), default_value=0.0); K(nwmat, F(35.8), default_value=0.8)
# Fuchs: springt, wächst
nf, nfh, nft, _ = fox("nfox", (NX - 2.6, 0.6, 0.0), 0.6, R(170))
K(nf, 1, location=(NX - 2.6, 0.6, 0.0), rotation_euler=(0, 0, R(170)), scale=(0.6,) * 3)
K(nf, F(26.8), location=(NX - 2.6, 0.6, 0.0), rotation_euler=(0, 0, R(170)))
K(nf, F(27.5), location=(NX - 1.3, 2.8, 3.6)); K(nf, F(28.1), location=(NX, 4.3, 2.01), rotation_euler=(0, 0, R(180)))
K(nf, F(28.7), location=(NX, 4.3, 2.01), scale=(0.6,) * 3)
K(nf, F(29.4), location=(NX, 3.8, 1.2), scale=(2.0,) * 3)
K(nf, F(30.3), location=(NX, 3.2, 0.5), scale=(3.4,) * 3)
K(nf, F(31.6), location=(NX + 0.3, 1.8, 0.0), scale=(5.4,) * 3)
K(nf, F(32.3), location=(NX + 0.3, 1.8, 0.0), scale=(5.4,) * 3, rotation_euler=(0, 0, R(180)))
K(nfh, F(32.0), rotation_euler=(0, 0, 0)); K(nfh, F(32.4), rotation_euler=(R(-10), 0, 0)); K(nfh, F(33.4), rotation_euler=(R(5), 0, 0))
wag(nft, NIGHT, F(37.8), 8, 18)
go, glow = light("foxglow", "POINT", (NX - 1, -2.5, 6), (1, 0.6, 0.25), 0, 3.0)
K(glow, 1, energy=0); K(glow, F(28.7), energy=0); K(glow, F(31.6), energy=900); K(glow, MORN, True, energy=0)

S.add(22.2, 24.3, (NX + 4.2, -8.0, 6.0), (NX - 0.5, 3.0, 2.8), 26, (NX + 2.6, -5.2, 5.0), (NX, 4.0, 3.4))
S.add(24.3, 25.5, (NX + 0.4, 1.6, 4.0), (NX + 0.6, 5.3, 3.9), 34, (NX + 0.5, 2.4, 3.8), (NX + 0.6, 5.3, 3.6))
S.add(25.5, 26.8, (NX + 0.1, 1.0, 3.6), (NX + 0.2, 7.0, 3.9), 32, (NX + 0.15, 2.4, 3.7), (NX + 0.2, 7.0, 3.9))
S.add(26.8, 28.7, (NX + 4.2, -2.4, 3.2), (NX - 0.9, 2.6, 2.2), 26, (NX + 3.6, -1.4, 3.0), (NX - 0.2, 3.6, 2.4))
S.add(28.7, 29.66, (NX - 0.6, 0.6, 1.0), (NX, 4.0, 2.8), 24, (NX - 0.6, 0.2, 0.9), (NX, 3.8, 3.4))
S.add(29.66, 30.55, (NX - 2.2, -3.5, 1.6), (NX, 3.2, 3.6), 24, (NX - 2.4, -4.2, 1.6), (NX, 3.0, 4.4))
S.add(30.55, 32.3, (NX - 2.6, 2.4, 2.0), (NX - 3.4, -0.6, 2.5), 32, (NX - 2.9, 1.6, 1.9), (NX - 3.4, -0.6, 2.6))
S.add(32.3, 34.4, (NX + 2.6, 6.4, 4.4), (NX + 1.0, 14, 2.4), 28, (NX + 2.6, 6.6, 4.4), (NX + 3.0, 24, 1.8))
S.add(34.4, 37.8, (NX - 1.5, 16.5, 2.4), (NX + 3.0, 26.4, 2.8), 30, (NX - 0.2, 19.5, 2.4), (NX + 3.0, 26.4, 2.9))

# ================= SET 7: MORGEN, BEN (Straße x=40) =================
MX = 40
ben3 = X.avatar("ben3", (MX, -1.2, 0), (0.25, 0.8, 0.3), (0.3, 0.25, 0.2), hat="cap", rotz=R(0), face="scratch", extra_faces=("sad",))
X.set_face(ben3, "scratch", 1); X.set_face(ben3, "sad", F(40.5))
mw, mwh, mwl, _, mwb = cloudwolf("mwolf", (MX + 1.8, 0.6, 0), 1.0, R(-15))
for j in range(3):
    B(f"mw_scr{j}", (0.25 + j * 0.1, -0.33, 0.05 - j * 0.02), (0.035, 0.02, 0.32), (0.85, 0.1, 0.1), 0.0, emit=0.5, parent=mwh).rotation_euler = (0, R(25), 0)
K(mwh, F(40.5), rotation_euler=(0, 0, 0)); K(mwh, F(41.5), rotation_euler=(R(18), 0, R(-10)))
K(ben3["root"], F(37.8), location=(MX, 1.5, 0)); K(ben3["root"], F(39.3), location=(MX, -1.2, 0)); X.walk(ben3, F(37.8), F(39.3), 20, 22)
K(ben3["head"], F(39.3), rotation_euler=(0, 0, 0)); K(ben3["head"], F(40.6), rotation_euler=(R(12), 0, 0))
S.add(37.8, 39.3, (MX + 3.5, -9.5, 3.2), (MX, 0, 2.2), 30, (MX + 2.2, -8.0, 3.0), (MX, -0.8, 2.3))
S.add(39.3, 40.5, (MX + 0.2, -3.0, 2.55), (MX, -1.2, 2.45), 45, (MX + 0.15, -2.6, 2.5), (MX, -1.2, 2.45))
S.add(40.5, 42.2, (MX - 1.0, -5.6, 2.4), (MX + 0.8, -0.2, 2.4), 34, (MX - 0.7, -4.6, 2.35), (MX + 0.8, -0.2, 2.5))

# ================= Schluss: Erzähler mit Fuchs auf der Schulter =================
EX = 70
narr3 = X.avatar("narr3", (EX, -1.5, 0), (0.2, 0.55, 1.0), (0.2, 0.22, 0.35), hair=(0.18, 0.1, 0.06), rotz=R(-10))
X.init_face(narr3, "smile"); X.idle(narr3, F(42.2), TOTAL, 0.7)
efox, efh, eft, _ = fox("efox", (EX + 0.62, -1.4, 2.02), 0.42, R(-10))
efox.parent = narr3["hip"]; efox.location = (0.62, 0.05, 2.02); efox.rotation_euler = (0, 0, 0)
wag(eft, F(42.2), TOTAL, 5, 30); K(efh, F(42.6), rotation_euler=(0, 0, 0)); K(efh, F(43.0), rotation_euler=(R(-10), 0, R(20)))
S.add(42.2, 44.3, (EX + 0.6, -6.8, 3.0), (EX + 0.2, -1.5, 2.6), 34, (EX + 0.4, -5.2, 2.9), (EX + 0.25, -1.5, 2.65))

S.finish()
os.makedirs(out, exist_ok=True)
if os.environ.get("STILLS"):
    for f in [int(x) for x in os.environ["STILLS"].split(",")]:
        sc.frame_set(f); sc.render.filepath = os.path.join(os.path.abspath(out), f"s_{f:04d}"); bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = os.path.join(os.path.abspath(out), "f_####")
    sc.frame_start, sc.frame_end = start, end
    bpy.ops.render.render(animation=True)
