"""Folge 'Wunderwesen' (~46 s, 15 fps, wird beim Zusammensetzen auf 30 fps/1080p gebracht).
Run: blender -b -P scene_wunder.py -- START END OUTDIR"""
import bpy, bmesh, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib as L

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["1", "700", "out"]
start, end, out = int(argv[0]), int(argv[1]), argv[2]
FPS = 15; TOTAL = 700
R = math.radians
def F(t): return int(round(t * FPS)) + 1

L.reset()
L.setup_render(res=(int(os.environ.get("RESX", "810")), int(os.environ.get("RESY", "1440"))), samples=int(os.environ.get("SAMPLES", "16")))
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, TOTAL
prefs = bpy.context.preferences.edit

def K(o, f, const=False, **kw):
    prefs.keyframe_new_interpolation_type = "CONSTANT" if const else "BEZIER"
    for k, v in kw.items():
        setattr(o, k, v); o.keyframe_insert(data_path=k, frame=f)
    prefs.keyframe_new_interpolation_type = "BEZIER"

def show(o, f_on, f_off=None):
    """object only visible from f_on (to f_off); also for children."""
    objs = [o] + list(o.children_recursive)
    for ob in objs:
        K(ob, 1, True, hide_render=True)
        K(ob, f_on, True, hide_render=False)
        if f_off: K(ob, f_off, True, hide_render=True)

def emp(name, loc, parent=None, rot=(0, 0, 0), s=1.0):
    e = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(e)
    e.location = loc; e.rotation_euler = rot; e.scale = (s, s, s); e.parent = parent
    return e

def B(*a, **k): return L.block(*a, **k)
def ear(name, loc, r, h, rgb, parent):
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=r, radius2=0, depth=h, location=loc, rotation=(0, 0, math.pi / 4))
    o = bpy.context.active_object; o.name = name; o.data.materials.append(L.mat(rgb, 0.5)); o.parent = parent
    m = o.modifiers.new("bev", "BEVEL"); m.width = 0.03; m.segments = 2
    return o

# ---------------- lights / world (day <-> night) ----------------
bg = L.world((0.45, 0.7, 1.0), 1.1)
sunO = L.sun()
NIGHT = F(26.5)
K(bg.inputs["Strength"], 1, True, default_value=1.1); K(bg.inputs["Strength"], NIGHT, True, default_value=0.04)
K(sunO.data, 1, True, energy=3.5); K(sunO.data, NIGHT, True, energy=0.0)

# ---------------- creatures ----------------
ORANGE = (1.0, 0.5, 0.12); CREAM = (1.0, 0.95, 0.88); DARK = (0.07, 0.07, 0.09)
def fox(name, loc, s=1.0, rotz=0.0):
    root = emp(name, loc, rot=(0, 0, rotz), s=s)
    B(name + "_body", (0, 0.1, 0.55), (0.6, 1.0, 0.5), ORANGE, 0.08, parent=root)
    B(name + "_chest", (0, -0.38, 0.55), (0.5, 0.1, 0.4), CREAM, 0.05, parent=root)
    for i, (x, y) in enumerate(((-0.18, -0.25), (0.18, -0.25), (-0.18, 0.45), (0.18, 0.45))):
        B(f"{name}_leg{i}", (x, y, 0.17), (0.18, 0.18, 0.34), (0.25, 0.12, 0.06), 0.04, parent=root)
    tail = emp(name + "_tailpiv", (0, 0.6, 0.65), parent=root, rot=(R(35), 0, 0))
    B(name + "_tail", (0, 0.35, 0), (0.32, 0.7, 0.32), ORANGE, 0.1, parent=tail)
    B(name + "_tailtip", (0, 0.78, 0), (0.3, 0.22, 0.3), CREAM, 0.08, parent=tail)
    head = emp(name + "_head", (0, -0.45, 0.95), parent=root)
    B(name + "_skull", (0, 0, 0), (0.58, 0.5, 0.5), ORANGE, 0.1, parent=head)
    B(name + "_snout", (0, -0.32, -0.08), (0.3, 0.26, 0.22), CREAM, 0.06, parent=head)
    B(name + "_nose", (0, -0.46, -0.02), (0.1, 0.06, 0.08), DARK, 0.02, parent=head)
    for x in (-0.15, 0.15):
        B(f"{name}_eye{x}", (x, -0.26, 0.08), (0.09, 0.04, 0.11), (1.0, 0.75, 0.2), 0.02, emit=3.0, parent=head)
        ear(f"{name}_ear{x}", (x * 1.3, 0.02, 0.38), 0.15, 0.32, ORANGE, head)
    return root, head, tail

def dragon(name, loc, s=1.0, rotz=0.0):
    root = emp(name, loc, rot=(0, 0, rotz), s=s); RED = (0.9, 0.15, 0.12)
    B(name + "_body", (0, 0, 0.5), (0.6, 0.9, 0.55), RED, 0.1, parent=root)
    B(name + "_belly", (0, -0.31, 0.45), (0.42, 0.1, 0.4), (1.0, 0.85, 0.3), 0.04, parent=root)
    head = emp(name + "_head", (0, -0.5, 0.95), parent=root)
    B(name + "_skull", (0, 0, 0), (0.5, 0.55, 0.45), RED, 0.1, parent=head)
    B(name + "_snout", (0, -0.35, -0.08), (0.36, 0.3, 0.24), RED, 0.06, parent=head)
    for x in (-0.13, 0.13):
        B(f"{name}_eye{x}", (x, -0.28, 0.1), (0.1, 0.04, 0.1), (1, 1, 0.6), 0.02, emit=2.0, parent=head)
        ear(f"{name}_horn{x}", (x, 0.1, 0.32), 0.07, 0.3, (1.0, 0.9, 0.5), head)
    wings = []
    for side in (-1, 1):
        w = emp(f"{name}_wing{side}", (side * 0.3, 0.05, 0.75), parent=root)
        B(f"{name}_wingm{side}", (side * 0.45, 0, 0), (0.9, 0.5, 0.06), (0.7, 0.08, 0.1), 0.02, parent=w)
        wings.append((w, side))
    B(name + "_tail", (0, 0.65, 0.35), (0.22, 0.6, 0.22), RED, 0.06, parent=root)
    fire = emp(name + "_fire", (0, -0.55, -0.05), parent=head)
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.25, radius2=0.02, depth=0.9, location=(0, -0.45, 0), rotation=(R(-90), 0, 0))
    fo = bpy.context.active_object; fo.parent = fire; fo.data.materials.append(L.mat((1.0, 0.55, 0.1), 0.5, emit=12.0))
    return root, head, wings, fire

def owl(name, loc, s=1.0, rotz=0.0):
    root = emp(name, loc, rot=(0, 0, rotz), s=s); BR = (0.55, 0.38, 0.22)
    B(name + "_body", (0, 0, 0.45), (0.6, 0.5, 0.7), BR, 0.12, parent=root)
    B(name + "_belly", (0, -0.26, 0.4), (0.42, 0.06, 0.45), (0.85, 0.75, 0.55), 0.04, parent=root)
    head = emp(name + "_head", (0, 0, 0.95), parent=root)
    B(name + "_skull", (0, 0, 0), (0.62, 0.55, 0.45), BR, 0.12, parent=head)
    for x in (-0.15, 0.15):
        B(f"{name}_eyew{x}", (x, -0.28, 0.02), (0.22, 0.04, 0.22), (1, 1, 1), 0.04, parent=head)
        B(f"{name}_eyep{x}", (x, -0.31, 0.02), (0.1, 0.03, 0.1), (1.0, 0.8, 0.1), 0.02, emit=4.0, parent=head)
        ear(f"{name}_tuft{x}", (x * 1.6, 0, 0.3), 0.08, 0.25, BR, head)
    ear(name + "_beak", (0, -0.3, -0.12), 0.06, 0.14, (1.0, 0.6, 0.1), head).rotation_euler = (R(180), 0, R(45))
    return root, head

def cloudwolf(name, loc, s=1.0, rotz=0.0):
    root = emp(name, loc, rot=(0, 0, rotz), s=s); W = (0.95, 0.97, 1.0)
    B(name + "_body", (0, 0.1, 0.8), (0.8, 1.6, 0.75), W, 0.25, emit=0.5, parent=root)
    for i, (x, y) in enumerate(((-0.25, -0.5), (0.25, -0.5), (-0.25, 0.7), (0.25, 0.7))):
        B(f"{name}_leg{i}", (x, y, 0.3), (0.25, 0.25, 0.6), W, 0.1, emit=0.5, parent=root)
    head = emp(name + "_head", (0, -0.85, 1.35), parent=root)
    B(name + "_skull", (0, 0, 0), (0.7, 0.6, 0.6), W, 0.2, emit=0.5, parent=head)
    B(name + "_snout", (0, -0.4, -0.1), (0.35, 0.35, 0.28), W, 0.1, emit=0.5, parent=head)
    for x in (-0.16, 0.16):
        B(f"{name}_eye{x}", (x, -0.31, 0.08), (0.1, 0.04, 0.1), (0.3, 0.6, 1.0), 0.02, emit=4.0, parent=head)
        ear(f"{name}_ear{x}", (x * 1.4, 0, 0.42), 0.14, 0.34, W, head)
    for i, (dx, dy, dz, r) in enumerate(((0, 0.95, 1.0, 0.35), (0.3, 0.2, 1.25, 0.3), (-0.3, -0.2, 1.2, 0.3), (0, 1.3, 1.25, 0.25))):
        L.sphere(f"{name}_puff{i}", (dx, dy, dz), r, W, emit=0.6, parent=root)
    return root, head

def monster(name, loc, s=1.0, rotz=0.0):
    root = emp(name, loc, rot=(0, 0, rotz), s=s)
    B(name + "_body", (0, 0.2, 1.6), (1.4, 1.0, 2.0), DARK, 0.15, parent=root)
    B(name + "_head", (0, -0.35, 2.7), (1.0, 0.9, 0.8), DARK, 0.15, parent=root)
    for x in (-0.22, 0.22):
        B(f"{name}_eye{x}", (x, -0.81, 2.75), (0.18, 0.04, 0.1), (1, 0.05, 0.02), 0.02, emit=25.0, parent=root)
    for side in (-1, 1):
        B(f"{name}_arm{side}", (side * 0.9, -0.3, 1.4), (0.3, 0.3, 2.2), DARK, 0.08, parent=root)
        for j in (-1, 0, 1):
            B(f"{name}_claw{side}{j}", (side * 0.9 + j * 0.1, -0.35, 0.1), (0.07, 0.07, 0.7), (0.15, 0.15, 0.17), 0.02, rough=0.2, parent=root)
    for side in (-1, 1):
        B(f"{name}_leg{side}", (side * 0.4, 0.2, 0.3), (0.45, 0.45, 0.6), DARK, 0.06, parent=root)
    return root

def egg_half(name, loc, top, rgb):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, segments=32, ring_count=16, location=(0, 0, 0))
    o = bpy.context.active_object; o.name = name; o.scale = (1, 1, 1.35)
    bpy.ops.object.transform_apply(scale=True)
    bm = bmesh.new(); bm.from_mesh(o.data)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0.05), plane_no=(0, 0, 1), clear_inner=top, clear_outer=not top)
    bm.to_mesh(o.data); bm.free()
    sol = o.modifiers.new("sol", "SOLIDIFY"); sol.thickness = 0.04
    bpy.ops.object.shade_smooth(); o.data.materials.append(L.mat(rgb, 0.35))
    o.location = loc
    return o

def extra_face(P, kind):
    bpy.ops.mesh.primitive_plane_add(size=0.72, location=(0, -0.415, 0.4), rotation=(math.pi / 2, 0, 0))
    fp = bpy.context.active_object; fp.parent = P["head"]; fp.data.materials.append(L.face(kind))
    return fp

def swap_face(P, extra, f):
    K(P["face"], 1, True, hide_render=False); K(P["face"], f, True, hide_render=True)
    K(extra, 1, True, hide_render=True); K(extra, f, True, hide_render=False)

def laugh(P, f0, f1, amp=12):
    for f in range(f0, f1 + 1, 2):
        K(P["head"], f, rotation_euler=(R(amp * (1 if (f // 2) % 2 else -0.3)), 0, 0))

NARR = dict(shirt=(0.2, 0.55, 1.0), pants=(0.2, 0.22, 0.35), hair=(0.15, 0.1, 0.08))
BENC = dict(shirt=(0.25, 0.8, 0.3), pants=(0.3, 0.25, 0.2), hair=(0.95, 0.75, 0.3))
cams = []
def shot(t, loc, look, lens=35, loc2=None, look2=None, t2=None):
    c, tg = L.camera(loc, look, lens)
    c.data.dof.use_dof = False
    f = F(t); cams.append((f, c))
    if loc2:
        f2 = F(t2); K(c, f, location=loc); K(c, f2, location=loc2)
        if look2: K(tg, f, location=look); K(tg, f2, location=look2)
    return c

# ================= SET 1: TOWN (x=0) =================
bpy.ops.mesh.primitive_plane_add(size=400, location=(150, 0, 0)); g = bpy.context.active_object; g.data.materials.append(L.mat(L.GRASS, 0.8))
L.block("road", (0, -6, 0.02), (140, 6, 0.04), (0.35, 0.35, 0.38), 0, rough=0.9)
for x in range(-60, 61, 6): L.block(f"line{x}", (x, -6, 0.05), (2.5, 0.3, 0.02), (0.95, 0.95, 0.95), 0)
for i, (x, wall, roof, fh) in enumerate([(-14, (0.98, 0.85, 0.6), (0.85, 0.4, 0.25), 0), (0, (0.98, 0.9, 0.62), (0.95, 0.5, 0.2), 0),
                                       (14, (0.75, 0.88, 0.98), (0.3, 0.45, 0.85), 0), (-26, (0.98, 0.75, 0.85), (0.6, 0.3, 0.6), 0), (27, (0.75, 0.95, 0.75), (0.3, 0.6, 0.3), 0)]):
    L.house(f"h{i}", (x, 6, 0), wall, roof, fh)
for i, (x, y) in enumerate([(-7, 3), (7, 2.5), (-20, 3.5), (20, 4)]): L.tree(f"tree{i}", (x, y))
for i, (x, y, z) in enumerate([(-20, 60, 26), (15, 70, 30), (40, 55, 22)]): L.cloud(f"cl{i}", (x, y, z), 2.2)
# townsfolk with creatures
p1 = L.person("tw1", (-5, -4, 0), (0.95, 0.3, 0.35), (0.25, 0.25, 0.4), (0.3, 0.2, 0.1), "happy", rotz=R(-90))
d1, d1h, d1w, d1f = dragon("tdrag", (-5, -4.2, 3.8), 0.7, R(-90)); d1f.scale = (0.01,) * 3
p2 = L.person("tw2", (5, -7, 0), (0.6, 0.3, 0.9), (0.3, 0.3, 0.3), (0.1, 0.05, 0.05), "happy", rotz=R(90), longhair=True)
w2, w2h = cloudwolf("twolf", (7.5, -7.5, 0), 0.8, R(90))
o3, _ = owl("towl", (0.85, -4.0, 3.15), 0.55)
p3 = L.person("tw3", (0, -4, 0), (1.0, 0.8, 0.2), (0.2, 0.3, 0.6), (0.4, 0.25, 0.1), "happy", rotz=R(10))
for pp, x0, x1 in ((p1, -5, 3), (p2, 5, -3)):
    K(pp["root"], 1, location=(x0, pp["root"].location.y, 0)); K(pp["root"], F(6.8), location=(x1, pp["root"].location.y, 0))
    for f in range(1, F(6.8), 3):
        a = 25 * (1 if (f // 3) % 2 else -1)
        K(pp["armL"], f, rotation_euler=(R(a), 0, 0)); K(pp["armR"], f, rotation_euler=(R(-a), 0, 0))
K(d1, 1, location=(-5, -4.2, 3.8)); K(d1, F(6.8), location=(3, -4.2, 4.3))
K(w2, 1, location=(7.5, -7.5, 0)); K(w2, F(6.8), location=(-0.5, -7.5, 0))
for f in range(1, F(6.8), 2):
    for w, side in d1w: K(w, f, rotation_euler=(0, R(side * (35 if (f // 2) % 2 else -25)), 0))
shot(0.0, (0, -26, 9), (0, 2, 3.5), 26, (0, -19, 6), (0, 0, 3), 2.6)

# ================= SET 2: KITCHEN (x=400) =================
KX = 400
B("k_floor", (KX, 0, 0.05), (16, 16, 0.1), (0.85, 0.7, 0.5), 0.02)
B("k_wall", (KX, 6, 4), (16, 0.4, 8), (0.98, 0.92, 0.75), 0.05)
B("k_wall3", (KX, -9, 4), (16, 0.4, 8), (0.98, 0.92, 0.75), 0.05)
B("k_wall2", (KX - 8, 0, 4), (0.4, 16, 8), (0.98, 0.92, 0.75), 0.05)
B("k_win", (KX + 2, 5.75, 4.5), (3, 0.1, 2.2), (0.7, 0.88, 1.0), 0.03, rough=0.1, emit=1.0)
B("k_table", (KX, 0, 1.6), (4.2, 2.6, 0.25), (0.6, 0.38, 0.2), 0.06)
for x in (-1.8, 1.8):
    for y in (-1, 1): B(f"k_tl{x}{y}", (KX + x, y, 0.8), (0.25, 0.25, 1.5), (0.5, 0.3, 0.15), 0.03)
B("k_pillow", (KX, -0.2, 1.82), (1.2, 1.2, 0.2), (0.85, 0.2, 0.25), 0.1)
EGG = (KX, -0.2, 2.55); EGC = (0.9, 0.95, 1.0)
egg_bot = egg_half("egg_bot", EGG, False, EGC)
egg_top = egg_half("egg_top", EGG, True, EGC)
for i, (a, z) in enumerate(((0, 0.3), (1.7, -0.1), (3.4, 0.45), (4.8, 0.0))):
    sp = L.sphere(f"egg_sp{i}", (0.44 * math.cos(a), 0.44 * math.sin(a), z), 0.1, (0.35, 0.55, 1.0), parent=egg_top if z > 0.05 else egg_bot)
eggglow = bpy.data.lights.new("eggglow", "POINT"); eggglow.color = (0.6, 0.8, 1.0)
eo = bpy.data.objects.new("eggglow", eggglow); bpy.context.collection.objects.link(eo); eo.location = (KX, -1.0, 3.0)
K(eggglow, 1, energy=0); K(eggglow, F(16.4), energy=60); K(eggglow, F(18.0), energy=150); K(eggglow, F(20.0), energy=400); K(eggglow, F(20.9), energy=40)
narr = L.person("narr", (KX, -3.0, 0), **NARR, kind="neutral")
narr_happy = extra_face(narr, "happy")
mom = L.person("mom", (KX - 2.6, 1.8, 0), (0.95, 0.45, 0.6), (0.3, 0.3, 0.45), (0.35, 0.2, 0.1), "happy", rotz=R(160), longhair=True)
dad = L.person("dad", (KX + 2.6, 1.8, 0), (0.4, 0.4, 0.45), (0.2, 0.2, 0.3), (0.1, 0.08, 0.05), "happy", rotz=R(200), scale=1.05)
ben = L.person("ben", (KX + 3.2, -1.4, 0), **BENC, kind="happy", rotz=R(250), scale=0.95)
narr["root"].rotation_euler = (0, 0, R(180))   # schaut auf das Ei (+Y)
# egg shake + crack
for f in range(F(18.2), F(19.4)):
    K(egg_top, f, rotation_euler=(0, R(6 * (1 if f % 2 else -1)), 0)); K(egg_bot, f, rotation_euler=(0, R(6 * (1 if f % 2 else -1)), 0))
K(egg_top, F(19.4), rotation_euler=(0, 0, 0), location=EGG); K(egg_bot, F(19.4), rotation_euler=(0, 0, 0))
K(egg_top, F(20.0), location=EGG); K(egg_top, F(20.6), location=(KX + 1.6, -0.6, 4.2), rotation_euler=(R(60), R(80), 0))
K(egg_top, F(21.2), location=(KX + 2.4, -0.4, 1.9), rotation_euler=(R(170), R(140), 0))
kfox, kfh, kft = fox("kfox", (KX, -0.2, 2.25), 0.6, R(0))
K(kfox, 1, scale=(0.001,) * 3); K(kfox, F(20.4), scale=(0.001,) * 3); K(kfox, F(21.0), scale=(0.65,) * 3); K(kfox, F(21.2), scale=(0.6,) * 3)
for f in range(F(21), F(26.5), 3): K(kft, f, rotation_euler=(R(35), 0, R(25 if (f // 3) % 2 else -25)))
swap_face(narr, narr_happy, F(21.1))
laugh(ben, F(23.7), F(26.5)); laugh(mom, F(25.0), F(26.5), 9); laugh(dad, F(25.0), F(26.5), 9)
# ben points/holds belly
K(ben["armR"], F(23.6), rotation_euler=(0, 0, 0)); K(ben["armR"], F(24.0), rotation_euler=(R(-80), 0, 0))
# hand shot: separate hand + fox (close-up)
HX = KX + 30
B("h_bg", (HX, 4, 2), (12, 0.3, 8), (0.98, 0.92, 0.75), 0.05)
B("h_tbl", (HX, 0, 0.7), (8, 6, 0.2), (0.6, 0.38, 0.2), 0.05)
B("h_arm", (HX + 0.9, -0.5, 1.6), (0.75, 2.6, 0.7), NARR["shirt"], 0.08)
B("h_hand", (HX, -0.2, 1.62), (1.6, 1.4, 0.32), L.SKIN, 0.12)
hfox, hfh, hft = fox("hfox", (HX - 0.1, -0.3, 1.78), 0.7, R(-15))
hl = bpy.data.lights.new("handL", "POINT"); hl.energy = 300; hlo = bpy.data.objects.new("handL", hl); bpy.context.collection.objects.link(hlo); hlo.location = (HX - 1.5, -3, 4)
for f in range(F(21.9), F(23.7), 3): K(hft, f, rotation_euler=(R(35), 0, R(30 if (f // 3) % 2 else -30)))
K(hfh, F(21.9), rotation_euler=(0, 0, 0)); K(hfh, F(22.6), rotation_euler=(R(-10), R(15), 0)); K(hfh, F(23.4), rotation_euler=(R(-15), R(-10), 0))

shot(2.6, (KX + 0.8, -3.6, 3.0), EGG, 50, (KX + 0.4, -2.8, 2.8), EGG, 4.5)       # egg close
shot(16.4, (KX + 0.9, 0.6, 3.1), (KX, -3.0, 2.5), 40)                            # narrator face behind egg
shot(18.2, (KX + 0.5, -3.0, 2.9), (KX, -0.2, 2.6), 55, (KX + 0.3, -2.4, 2.8), (KX, -0.2, 2.6), 20.9)   # egg crack
shot(20.9, (KX - 0.4, -2.2, 3.0), (KX, -0.2, 2.6), 45)                           # fox pops out
shot(21.9, (HX - 0.3, -4.2, 2.9), (HX - 0.1, -0.3, 2.0), 40, (HX - 0.2, -3.6, 2.8), (HX - 0.1, -0.3, 2.1), 23.7)   # fox on hand
shot(23.7, (KX + 1.0, -0.6, 3.2), (KX + 3.2, -1.4, 2.4), 40)  # ben laughs
shot(25.0, (KX - 1.5, -8.5, 5.0), (KX, 0, 2.6), 28)                              # group laughs

# ================= SET 3: STREET CREATURE (step 4.5–6.8) =================
shot(4.5, (-1, -12, 3.2), (0, -6, 2.4), 30, (1, -11, 3.0), (0, -6, 2.6), 6.8)

# ================= SET 4: BAKERY (x=100) =================
BX = 100
B("b_floor", (BX, 0, 0.05), (14, 14, 0.1), (0.75, 0.55, 0.4), 0.02)
B("b_wall", (BX, 5, 4), (14, 0.4, 8), (0.98, 0.85, 0.6), 0.05)
B("b_oven", (BX + 2.5, 4, 2.2), (3.5, 1.8, 4.4), (0.6, 0.35, 0.28), 0.12)
B("b_ovenmouth", (BX + 2.5, 3.08, 1.8), (2.0, 0.1, 1.2), (1.0, 0.45, 0.1), 0.05, emit=8.0)
B("b_counter", (BX - 1.2, 0, 1.2), (5, 2, 2.4), (0.95, 0.9, 0.82), 0.08)
for i, x in enumerate((-2.6, -1.5, -0.4)):
    L.sphere(f"b_bread{i}", (BX + x, -0.2, 2.62), 0.38, (0.85, 0.55, 0.25), squash=0.6)
baker = L.person("baker", (BX - 1.2, 2.2, 0), (0.97, 0.97, 0.97), (0.3, 0.3, 0.35), (0.3, 0.2, 0.1), "happy", rotz=R(180))
B("b_hat", (0, 0.04, 1.0), (0.8, 0.8, 0.5), (1, 1, 1), 0.12, parent=baker["head"])
bd, bdh, bdw, bdf = dragon("bdrag", (BX + 1.0, -0.3, 2.4), 0.8, R(-80))
fl = bpy.data.lights.new("fireL", "POINT"); fl.color = (1, 0.5, 0.15); flo = bpy.data.objects.new("fireL", fl); bpy.context.collection.objects.link(flo); flo.location = (BX + 2.0, 1.2, 3.2)
K(bdf, F(6.8), scale=(0.01,) * 3); K(fl, F(6.8), energy=0)
K(bdf, F(7.9), scale=(0.01,) * 3); K(bdf, F(8.3), scale=(1.3,) * 3); K(bdf, F(9.4), scale=(1.1,) * 3)
K(fl, F(7.9), energy=0); K(fl, F(8.3), energy=900); K(fl, F(9.4), energy=600)
K(bdh, F(7.6), rotation_euler=(0, 0, 0)); K(bdh, F(8.1), rotation_euler=(R(-12), 0, R(-15)))
for f in range(F(6.8), F(9.6), 2):
    for w, side in bdw: K(w, f, rotation_euler=(0, R(side * (35 if (f // 2) % 2 else -20)), 0))
shot(6.8, (BX - 2.5, -6.5, 4.2), (BX + 0.8, 1.5, 2.8), 30, (BX - 1.6, -5.2, 3.8), (BX + 1.2, 1.5, 2.8), 9.6)

# ================= SET 5: SCHOOL (x=200) =================
SX = 200
B("s_floor", (SX, 0, 0.05), (14, 14, 0.1), (0.7, 0.6, 0.5), 0.02)
B("s_wall", (SX, 5, 4), (14, 0.4, 8), (0.85, 0.92, 0.85), 0.05)
B("s_board", (SX, 4.75, 4.3), (7, 0.15, 3), (0.12, 0.35, 0.25), 0.05)
B("s_frame", (SX, 4.8, 4.3), (7.4, 0.1, 3.4), (0.55, 0.35, 0.2), 0.05)
for i, x in enumerate((-2.5, 0, 2.5)): B(f"s_line{i}", (SX + x, 4.66, 4.6), (1.6, 0.02, 0.08), (0.95, 0.95, 0.95), 0.0, emit=0.5)
teach = L.person("teach", (SX, 2.0, 0), (0.6, 0.25, 0.7), (0.2, 0.2, 0.3), (0.55, 0.3, 0.15), "neutral", rotz=0, longhair=True)
ow, owh = owl("sowl", (SX + 0.78, 2.0, 2.02), 0.7, 0)
for i, x in enumerate((-3, 3)):
    B(f"s_desk{i}", (SX + x, -2.5, 1.2), (2.4, 1.4, 0.2), (0.75, 0.55, 0.3), 0.04)
K(owh, F(9.6), rotation_euler=(0, 0, 0)); K(owh, F(10.8), rotation_euler=(0, 0, 0)); K(owh, F(11.2), rotation_euler=(0, 0, R(-45))); K(owh, F(12.0), rotation_euler=(R(10), 0, R(-40)))
shot(9.6, (SX - 1.0, -6, 3.8), (SX + 0.3, 2, 3.2), 32, (SX + 0.2, -3.6, 3.9), (SX + 0.6, 2, 3.4), 12.8)

# ================= SET 6: BEN + CLOUD WOLF (x=300) =================
WX = 300
for i, (x, y) in enumerate([(WX - 8, 8), (WX + 9, 10), (WX - 14, 14)]): L.tree(f"wt{i}", (x, y))
for i, (x, y, z) in enumerate([(WX - 15, 50, 20), (WX + 12, 60, 24)]): L.cloud(f"wcl{i}", (x, y, z), 2.0)
ben2 = L.person("ben2", (WX - 1.5, 0, 0), **BENC, kind="happy", rotz=R(-20))
cw, cwh = cloudwolf("cwolf", (WX + 2.0, 0.5, 0), 1.2, R(-60))
K(cw, F(12.8), location=(WX + 3.5, 1.0, 0)); K(cw, F(14.0), location=(WX + 2.2, 0.5, 2.2)); K(cw, F(15.0), location=(WX + 1.8, 0.4, 0))
K(cwh, F(15.0), rotation_euler=(0, 0, 0)); K(cwh, F(15.6), rotation_euler=(R(-25), 0, 0)); K(cwh, F(16.3), rotation_euler=(R(5), 0, 0))
K(ben2["armR"], F(12.8), rotation_euler=(0, 0, 0)); K(ben2["armR"], F(13.6), rotation_euler=(R(-160), 0, 0))
shot(12.8, (WX - 0.5, -9.5, 3.0), (WX + 0.8, 0.5, 2.6), 30, (WX + 0.2, -8.0, 2.6), (WX + 1.0, 0.5, 2.8), 16.4)

# ================= SET 7: BEDROOM, NIGHT (x=500) =================
NX = 500
B("n_floor", (NX, 0, 0.05), (14, 14, 0.1), (0.35, 0.3, 0.4), 0.02)
for nm, x0, x1 in (("n_wallL", -7, -1.6), ("n_wallR", 1.6, 7)):
    B(nm, (NX + (x0 + x1) / 2, 5, 4), (x1 - x0, 0.4, 8), (0.3, 0.35, 0.55), 0.04)
B("n_wallB", (NX, 5, 0.9), (3.2, 0.4, 1.8), (0.3, 0.35, 0.55), 0.04)
B("n_wallT", (NX, 5, 6.7), (3.2, 0.4, 2.6), (0.3, 0.35, 0.55), 0.04)
B("n_wall2", (NX - 7, 0, 4), (0.4, 14, 8), (0.3, 0.35, 0.55), 0.04)
B("n_sill", (NX, 4.6, 1.85), (3.6, 1.0, 0.22), (0.9, 0.9, 0.95), 0.04)
for i, (x, z, w, h) in enumerate(((-1.6, 3.6, 0.15, 3.6), (1.6, 3.6, 0.15, 3.6), (0, 3.6, 0.12, 3.6), (0, 5.4, 3.3, 0.15))):
    B(f"n_frame{i}", (NX + x, 5.0, z), (w, 0.3, h), (0.9, 0.9, 0.95), 0.03)
bpy.ops.mesh.primitive_plane_add(size=1, location=(NX, 5.05, 3.6), rotation=(R(90), 0, 0)); gl = bpy.context.active_object
gl.scale = (3.2, 3.6, 1); gm = bpy.data.materials.new("glass"); gm.use_nodes = True
gb = gm.node_tree.nodes["Principled BSDF"]; gb.inputs["Transmission Weight"].default_value = 1.0; gb.inputs["Roughness"].default_value = 0.02
gl.data.materials.append(gm); gl.hide_render = True
B("n_bed", (NX - 4, 1.2, 0.7), (3.2, 5.0, 1.0), (0.85, 0.3, 0.35), 0.15)
B("n_pillow", (NX - 4, 3.0, 1.4), (2.2, 1.0, 0.4), (0.95, 0.95, 1), 0.15)
B("n_lamp", (NX + 5, 3, 0.8), (1.2, 1.2, 1.6), (0.6, 0.45, 0.3), 0.08)
# outside: dark street + moon light
B("o_ground", (NX, 30, -0.02), (80, 50, 0.04), (0.12, 0.14, 0.18), 0)
for i, x in enumerate((-12, 10)): L.house(f"oh{i}", (NX + x, 32, 0), (0.4, 0.45, 0.6), (0.25, 0.25, 0.35))
L.sphere("moon", (NX + 6, 60, 22), 3.0, (0.85, 0.9, 1.0), emit=6.0)
ml = bpy.data.lights.new("moonL", "AREA"); ml.shape = "RECTANGLE"; ml.size, ml.size_y = 3.0, 3.4; ml.color = (0.55, 0.65, 1.0)
mlo = bpy.data.objects.new("moonL", ml); bpy.context.collection.objects.link(mlo); mlo.location = (NX, 7, 4.5); mlo.rotation_euler = (R(-100), 0, 0); mlo.visible_camera = False; mlo.visible_transmission = False; mlo.visible_glossy = False
K(ml, 1, True, energy=0); K(ml, NIGHT, True, energy=900)
fill = bpy.data.lights.new("fill", "POINT"); fill.color = (0.5, 0.55, 1.0); fo2 = bpy.data.objects.new("fill", fill); bpy.context.collection.objects.link(fo2); fo2.location = (NX, -6, 7)
K(fill, 1, True, energy=0); K(fill, NIGHT, True, energy=500)
narr2 = L.person("narr2", (NX - 3.4, -0.5, 0), **NARR, kind="neutral", rotz=R(160))
narr2_shock = extra_face(narr2, "shock")
swap_face(narr2, narr2_shock, F(29.6))
mon = monster("mon", (NX + 0.2, 6.1, -0.6), 1.25, R(0))
K(mon, 1, location=(NX + 0.2, 6.1, -0.6)); K(mon, F(29.7), location=(NX + 0.2, 6.1, -0.6)); K(mon, F(31.0), location=(NX + 0.2, 6.1, -0.2))
K(mon, F(37.4), location=(NX + 0.2, 6.1, -0.2), rotation_euler=(0, 0, 0))
K(mon, F(37.9), location=(NX + 0.5, 9, 0), rotation_euler=(0, 0, R(160)))
K(mon, F(40.5), location=(NX + 6, 40, 0), rotation_euler=(0, 0, R(170)))
nf, nfh, nft = fox("nfox", (NX - 2.0, 1.0, 0.1), 0.6, R(0))
# jump onto sill (31.4–33.7)
K(nf, F(31.4), location=(NX - 2.0, 1.0, 0.1), rotation_euler=(0, 0, R(-30)))
K(nf, F(32.2), location=(NX - 1.0, 2.8, 3.4)); K(nf, F(32.8), location=(NX, 4.4, 1.98), rotation_euler=(0, 0, R(180)))
# grow (33.7–37.4): turns to face window side-on and grows huge
K(nf, F(33.7), location=(NX, 4.4, 1.98), scale=(0.6,) * 3, rotation_euler=(0, 0, R(180)))
K(nf, F(34.6), location=(NX, 3.6, 1.0), scale=(2.4,) * 3)
K(nf, F(35.4), location=(NX, 3.0, 0.4), scale=(3.6,) * 3)
K(nf, F(37.2), location=(NX + 0.5, 1.5, 0.1), scale=(5.6,) * 3, rotation_euler=(0, 0, R(180)))
K(nf, F(40.5), location=(NX + 0.5, 1.5, 0.1), scale=(5.6,) * 3, rotation_euler=(0, 0, R(180)))
K(nf, F(41.8), rotation_euler=(0, 0, R(30)))
for f in range(F(26.5), F(46.3), 3): K(nft, f, rotation_euler=(R(35), 0, R(20 if (f // 3) % 2 else -20)))
K(nfh, F(40.5), rotation_euler=(0, 0, 0)); K(nfh, F(42.0), rotation_euler=(R(-8), 0, R(-15)))
glow = bpy.data.lights.new("foxglow", "POINT"); glow.color = (1, 0.6, 0.2); go = bpy.data.objects.new("foxglow", glow); bpy.context.collection.objects.link(go); go.location = (NX - 1, -2, 6)
K(glow, 1, True, energy=0); K(glow, F(33.7), energy=0); K(glow, F(37.2), energy=1300)

shot(26.5, (NX + 4.5, -8.5, 6.5), (NX - 1, 2.5, 2.2), 26)                                        # dark room
shot(28.5, (NX - 0.4, -1.2, 3.6), (NX, 5, 3.6), 32, (NX - 0.2, 0.6, 3.6), (NX, 5, 3.6), 29.7)    # window
shot(29.7, (NX + 0.3, 1.4, 3.3), (NX, 6, 3.0), 30)                                                 # claws/eyes
shot(30.8, (NX - 2.8, 2.0, 2.8), (NX - 3.4, -0.5, 2.45), 45)                                      # narrator shock
shot(31.4, (NX + 4.0, -2.5, 3.2), (NX - 0.5, 3.0, 2.0), 28)                                        # fox jumps
shot(33.7, (NX - 1.0, -2.5, 1.4), (NX, 3.5, 2.6), 26, (NX - 1.5, -9.0, 2.0), (NX, 2.0, 5.0), 37.4)  # grows, pull back
shot(37.4, (NX + 1.2, 4.6, 2.6), (NX + 2, 20, 1.8), 30, (NX + 1.2, 4.7, 2.6), (NX + 4, 30, 1.5), 40.5)  # monster flees
shot(40.5, (NX + 2.2, -6.5, 5.0), (NX + 0.5, 0.0, 5.8), 32, (NX + 1.5, -5.0, 5.6), (NX + 0.5, -0.5, 6.2), 44.4)  # fox turns
shot(44.4, (NX - 3.0, 1.6, 2.7), (NX - 3.4, -0.5, 2.45), 50)                                      # narrator close

cams.sort(key=lambda x: x[0])
for f, c in cams:
    m = sc.timeline_markers.new(f"c{f}", frame=f); m.camera = c
sc.camera = cams[0][1]

os.makedirs(out, exist_ok=True)
sc.render.filepath = os.path.join(os.path.abspath(out), "f_####")
if os.environ.get("STILLS"):
    for f in [int(x) for x in os.environ["STILLS"].split(",")]:
        sc.frame_set(f); sc.render.filepath = os.path.join(os.path.abspath(out), f"s_{f:04d}"); bpy.ops.render.render(write_still=True)
else:
    sc.frame_start, sc.frame_end = start, end
    bpy.ops.render.render(animation=True)
