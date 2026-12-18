"""Roblox-style building blocks for Blender (bevelled plastic blocks, decal faces, houses, trees)."""
import bpy, math, numpy as np

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

_mats = {}
def mat(rgb, rough=0.45, emit=0.0, name=None):
    rgb = tuple(c ** 2.2 for c in rgb)   # sRGB -> linear, kraeftigere Farben
    key = (tuple(round(c, 3) for c in rgb), rough, emit)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(name or f"m{len(_mats)}"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Strength"].default_value = emit
    _mats[key] = m; return m

def block(name, loc, size, rgb, bevel=0.08, rough=0.45, emit=0.0, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        m = o.modifiers.new("bev", "BEVEL"); m.width = bevel; m.segments = 3; m.limit_method = "NONE"
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat(rgb, rough, emit))
    if parent: o.parent = parent
    return o

def pyramid(name, loc, r, h, rgb, parent=None):
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=r, radius2=0, depth=h, location=loc, rotation=(0, 0, math.pi / 4))
    o = bpy.context.active_object; o.name = name
    m = o.modifiers.new("bev", "BEVEL"); m.width = 0.06; m.segments = 2
    o.data.materials.append(mat(rgb, 0.5)); o.parent = parent
    return o

def sphere(name, loc, r, rgb, emit=0.0, parent=None, squash=1.0):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=24, ring_count=12)
    o = bpy.context.active_object; o.name = name; o.scale = (1, 1, squash); bpy.ops.object.shade_smooth()
    o.data.materials.append(mat(rgb, 0.8, emit)); o.parent = parent
    return o

# ---------- decal faces ----------
def face_image(kind="happy", size=256):
    img = np.zeros((size, size, 4), np.float32)
    yy, xx = np.mgrid[0:size, 0:size] / size
    def ell(cx, cy, rx, ry): return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1
    blk = np.array([0.03, 0.03, 0.03, 1]); wht = np.array([1, 1, 1, 1])
    if kind == "happy":
        for cx in (0.33, 0.67):   # ^ ^ eyes: ring top half
            ring = ell(cx, 0.45, 0.09, 0.075) & ~ell(cx, 0.47, 0.06, 0.05) & (yy < 0.46)
            img[ring] = blk
        mouth = ell(0.5, 0.6, 0.2, 0.17) & (yy > 0.62)
        img[mouth] = blk
        img[ell(0.5, 0.64, 0.14, 0.05) & (yy > 0.62)] = wht
    else:   # neutral / shock
        for cx in (0.34, 0.66):
            img[ell(cx, 0.45, 0.065, 0.1 if kind == "shock" else 0.085)] = blk
            img[ell(cx - 0.02, 0.41, 0.022, 0.03)] = wht
        if kind == "shock": img[ell(0.5, 0.72, 0.07, 0.09)] = blk
        else: img[ell(0.5, 0.66, 0.16, 0.08) & (yy > 0.66)] = blk
    img = img[::-1]   # blender images are bottom-up
    im = bpy.data.images.new(f"face_{kind}", size, size, alpha=True); im.pixels = img.ravel().tolist()
    m = bpy.data.materials.new(f"face_{kind}"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = im
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"]); nt.links.new(tex.outputs["Alpha"], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = 0.4
    return m
_faces = {}
def face(kind):
    if kind not in _faces: _faces[kind] = face_image(kind)
    return _faces[kind]

# ---------- characters ----------
SKIN = (0.98, 0.78, 0.55)
def person(name, loc, shirt, pants, hair, kind="happy", scale=1.0, rotz=0.0, longhair=False):
    root = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(root)
    root.location = loc; root.rotation_euler = (0, 0, rotz); root.scale = (scale,) * 3
    P = {}
    P["legL"] = block(name + "_legL", (-0.26, 0, 0.5), (0.48, 0.48, 1.0), pants, 0.06, parent=root)
    P["legR"] = block(name + "_legR", (0.26, 0, 0.5), (0.48, 0.48, 1.0), pants, 0.06, parent=root)
    P["torso"] = block(name + "_torso", (0, 0, 1.5), (1.04, 0.52, 1.0), shirt, 0.07, parent=root)
    for side, k in ((-1, "armL"), (1, "armR")):
        piv = bpy.data.objects.new(name + "_" + k, None); bpy.context.collection.objects.link(piv); piv.parent = root; piv.location = (side * 0.76, 0, 1.95)
        block(name + "_" + k + "_m", (0, 0, -0.45), (0.46, 0.48, 1.0), shirt, 0.06, parent=piv)
        block(name + "_" + k + "_h", (0, 0, -1.02), (0.44, 0.46, 0.18), SKIN, 0.05, parent=piv)
        P[k] = piv
    head = bpy.data.objects.new(name + "_headpiv", None); bpy.context.collection.objects.link(head); head.parent = root; head.location = (0, 0, 2.0)
    block(name + "_head", (0, 0, 0.42), (0.8, 0.8, 0.8), SKIN, 0.14, parent=head)
    block(name + "_hair", (0, 0.04, 0.8), (0.86, 0.86, 0.22), hair, 0.08, parent=head)
    block(name + "_hairB", (0, 0.36, 0.55), (0.86, 0.2, 0.6 if not longhair else 1.1), hair, 0.06, parent=head)
    bpy.ops.mesh.primitive_plane_add(size=0.72, location=(0, -0.41, 0.4), rotation=(math.pi / 2, 0, 0))
    fp = bpy.context.active_object; fp.name = name + "_face"; fp.parent = head; fp.data.materials.append(face(kind))
    P["head"] = head; P["root"] = root; P["face"] = fp
    return P

# ---------- environment ----------
GRASS = (0.25, 0.7, 0.3); DIRT = (0.45, 0.3, 0.18); WHITE = (0.95, 0.95, 0.95)
def house(name, loc, wall, roof, float_h=0.0):
    root = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(root); root.location = (loc[0], loc[1], loc[2] + float_h)
    block(name + "_wall", (0, 0, 2.0), (6, 5, 4), wall, 0.12, parent=root)
    block(name + "_trim", (0, 0, 4.1), (6.5, 5.5, 0.3), WHITE, 0.08, parent=root)
    pyramid(name + "_roof", (0, 0, 5.4), 4.3, 2.4, roof, parent=root)
    block(name + "_chim", (1.8, 1.0, 5.3), (0.8, 0.8, 1.8), (0.7, 0.3, 0.25), 0.06, parent=root)
    for x in (-1.7, 1.7):
        block(name + f"_win{x}", (x, -2.52, 2.6), (1.3, 0.1, 1.2), (0.7, 0.88, 1.0), 0.03, rough=0.1, emit=0.3, parent=root)
        block(name + f"_wsill{x}", (x, -2.6, 2.0), (1.5, 0.2, 0.12), WHITE, 0.03, parent=root)
    block(name + "_door", (0, -2.52, 1.1), (1.2, 0.1, 2.2), (0.55, 0.32, 0.18), 0.03, parent=root)
    block(name + "_grass", (0, 0, -0.06), (6.4, 5.4, 0.12), GRASS, 0.05, parent=root)
    block(name + "_dirt", (0, 0, -0.55), (6.2, 5.2, 0.9), DIRT, 0.1, parent=root)
    return root

def tree(name, loc, s=1.0):
    block(name + "_t", (loc[0], loc[1], 1.5 * s), (0.8 * s, 0.8 * s, 3 * s), (0.45, 0.28, 0.15), 0.08)
    block(name + "_l", (loc[0], loc[1], 4.0 * s), (3.4 * s, 3.4 * s, 2.6 * s), (0.2, 0.62, 0.25), 0.25)
    block(name + "_l2", (loc[0], loc[1], 5.6 * s), (2.2 * s, 2.2 * s, 1.4 * s), (0.25, 0.7, 0.3), 0.2)

def cloud(name, loc, s=1.0):
    for i, (dx, dz, r) in enumerate(((0, 0, 2.2), (2.2, -0.3, 1.7), (-2.1, -0.4, 1.6), (1.0, 1.1, 1.5), (-0.8, 0.9, 1.4))):
        sphere(f"{name}_{i}", (loc[0] + dx * s, loc[1], loc[2] + dz * s), r * s, (1, 1, 1), emit=0.4)

def setup_render(res=(1080, 1920), samples=24, engine="CYCLES"):
    sc = bpy.context.scene; sc.render.engine = engine
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100; sc.render.fps = 30
    sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.device = "CPU"
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1; sc.cycles.transparent_max_bounces = 4
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"
    sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 92

def world(rgb=(0.55, 0.75, 1.0), strength=1.0):
    """returns the Background node (keyframable)."""
    w = bpy.data.worlds.new("W"); bpy.context.scene.world = w; w.use_nodes = True
    rgb = tuple(c ** 2.2 for c in rgb)
    bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (*rgb, 1); bg.inputs["Strength"].default_value = strength
    return bg

def sun(rot=(math.radians(50), 0, math.radians(35)), energy=3.5, angle=3.0, rgb=(1.0, 0.95, 0.85)):
    d = bpy.data.lights.new("Sun", "SUN"); d.energy = energy; d.angle = math.radians(angle); d.color = rgb
    o = bpy.data.objects.new("Sun", d); bpy.context.collection.objects.link(o); o.rotation_euler = rot
    return o

def camera(loc, look_at, lens=28):
    c = bpy.data.cameras.new("Cam"); c.lens = lens; o = bpy.data.objects.new("Cam", c); bpy.context.collection.objects.link(o)
    o.location = loc; bpy.context.scene.camera = o
    t = bpy.data.objects.new("CamTarget", None); bpy.context.collection.objects.link(t); t.location = look_at
    tc = o.constraints.new("TRACK_TO"); tc.target = t; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
    return o, t

def key(obj, frame, **kw):
    for k, v in kw.items():
        setattr(obj, k, v); obj.keyframe_insert(data_path=k, frame=frame)
