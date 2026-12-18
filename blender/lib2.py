"""Roblox-Look v2: R6-Avatare mit runden Köpfen, klassische Gesichter, Noppen-Baseplates,
Himmelsverlauf, Bloom, weiche Animations-Helfer. Baut auf lib.py auf."""
import bpy, bmesh, math, numpy as np
import lib as L
R = math.radians

# ---------- Materialien ----------
def plastic(rgb, rough=0.32, emit=0.0):
    m = L.mat(rgb, rough, emit)
    b = m.node_tree.nodes["Principled BSDF"]
    try: b.inputs["Specular IOR Level"].default_value = 0.6
    except Exception: pass
    return m

_stud = {}
def stud_mat(rgb, scale=2.0, rough=0.4):
    """Baseplate mit Roblox-Noppen (Bump), in Weltkoordinaten gekachelt."""
    key = (tuple(rgb), scale)
    if key in _stud: return _stud[key]
    N = 64; yy, xx = np.mgrid[0:N, 0:N] / N - 0.5; r = np.sqrt(xx ** 2 + yy ** 2)
    h = np.clip((0.33 - r) / 0.04, 0, 1)                                     # Noppe
    ring = np.exp(-((r - 0.34) / 0.03) ** 2) * 0.5                            # Schattenkante
    img = bpy.data.images.new("stud", N, N, alpha=False)
    px = np.zeros((N, N, 4), np.float32); px[..., 0] = h; px[..., 1] = ring; px[..., 3] = 1
    img.pixels = px.ravel().tolist(); img.colorspace_settings.name = "Non-Color"
    lin = tuple(c ** 2.2 for c in rgb)
    m = bpy.data.materials.new("studs"); m.use_nodes = True; nt = m.node_tree; nd = nt.nodes
    b = nd["Principled BSDF"]; b.inputs["Roughness"].default_value = rough
    geo = nd.new("ShaderNodeNewGeometry"); vm = nd.new("ShaderNodeVectorMath"); vm.operation = "SCALE"; vm.inputs["Scale"].default_value = scale
    tex = nd.new("ShaderNodeTexImage"); tex.image = img; tex.interpolation = "Linear"
    sep = nd.new("ShaderNodeSeparateColor"); bump = nd.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.55
    try: bump.inputs["Distance"].default_value = 0.04
    except Exception: pass
    mix = nd.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs[6].default_value = (*lin, 1); mix.inputs[7].default_value = (0.78, 0.78, 0.78, 1)
    nt.links.new(geo.outputs["Position"], vm.inputs[0]); nt.links.new(vm.outputs[0], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], sep.inputs[0]); nt.links.new(sep.outputs[0], bump.inputs["Height"])
    nt.links.new(sep.outputs[1], mix.inputs[0]); nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    _stud[key] = m; return m

def plate(name, loc, size, rgb, scale=2.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.active_object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True); o.data.materials.append(stud_mat(rgb, scale)); return o

# ---------- Himmel & Bloom ----------
def sky(zenith=(0.18, 0.45, 0.95), horizon=(0.7, 0.88, 1.0), light=1.0):
    w = bpy.data.worlds.new("Sky"); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; nd = nt.nodes
    bg = nd["Background"]; tc = nd.new("ShaderNodeTexCoord"); sep = nd.new("ShaderNodeSeparateXYZ")
    ramp = nd.new("ShaderNodeValToRGB"); cr = ramp.color_ramp
    cr.elements[0].position = 0.0; cr.elements[0].color = (*[c ** 2.2 for c in horizon], 1)
    cr.elements[1].position = 0.45; cr.elements[1].color = (*[c ** 2.2 for c in zenith], 1)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = light
    return bg

def bloom(threshold=0.9, mix=-0.75):
    sc = bpy.context.scene
    try:
        sc.use_nodes = True; nt = sc.node_tree; nd = nt.nodes
        rl = nd.get("Render Layers") or nd.new("CompositorNodeRLayers"); comp = nd.get("Composite") or nd.new("CompositorNodeComposite")
        g = nd.new("CompositorNodeGlare"); g.glare_type = "FOG_GLOW"; g.quality = "MEDIUM"; g.threshold = threshold; g.mix = mix; g.size = 7
        nt.links.new(rl.outputs["Image"], g.inputs["Image"]); nt.links.new(g.outputs["Image"], comp.inputs["Image"])
    except Exception as e:
        print("bloom skipped:", e)

# ---------- Gesichter (klassischer Roblox-Stil) ----------
def face_img(kind, size=512):
    img = np.zeros((size, size, 4), np.float32)
    yy, xx = np.mgrid[0:size, 0:size] / size
    def ell(cx, cy, rx, ry): return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1
    def arc(cx, cy, r, w, y0, y1):
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2); return (np.abs(d - r) < w) & (yy > y0) & (yy < y1)
    def line(x0, y0, x1, y1, w):
        px, py = xx - x0, yy - y0; dx, dy = x1 - x0, y1 - y0; t = np.clip((px * dx + py * dy) / (dx * dx + dy * dy), 0, 1)
        return (px - t * dx) ** 2 + (py - t * dy) ** 2 < w * w
    B = np.array([0.02, 0.02, 0.02, 1]); W = np.array([1, 1, 1, 1]); Rd = np.array([0.8, 0.05, 0.05, 1])
    if kind in ("smile", "scratch"):
        for cx in (0.36, 0.64): img[ell(cx, 0.42, 0.045, 0.085)] = B
        img[arc(0.5, 0.42, 0.24, 0.022, 0.55, 0.72)] = B
        if kind == "scratch":
            for k in range(3): img[line(0.62 + k * 0.06, 0.28, 0.74 + k * 0.06, 0.62, 0.012)] = Rd
    elif kind == "laugh":
        for cx in (0.36, 0.64): img[arc(cx, 0.46, 0.07, 0.02, 0.3, 0.46)] = B
        m = ell(0.5, 0.58, 0.2, 0.16) & (yy > 0.58); img[m] = B; img[ell(0.5, 0.72, 0.11, 0.05) & m] = Rd
    elif kind == "shock":
        for cx in (0.35, 0.65): img[ell(cx, 0.42, 0.075, 0.1)] = B; img[ell(cx - 0.02, 0.38, 0.025, 0.03)] = W
        img[ell(0.5, 0.7, 0.07, 0.09)] = B
        for cx, s in ((0.35, 1), (0.65, -1)): img[line(cx - 0.08, 0.27 - s * 0.0, cx + 0.08, 0.27, 0.012)] = B
    elif kind == "scared":
        for cx in (0.36, 0.64): img[ell(cx, 0.44, 0.05, 0.08)] = B
        for cx, s in ((0.36, 1), (0.64, -1)): img[line(cx - 0.08, 0.3 + s * 0.04, cx + 0.08, 0.3 - s * 0.04, 0.013)] = B
        xs = np.linspace(0.36, 0.64, 200)
        for x in xs: img[ell(x, 0.68 + 0.025 * math.sin((x - 0.36) * 40), 0.012, 0.012)] = B
    elif kind == "sad":
        for cx in (0.36, 0.64): img[ell(cx, 0.44, 0.045, 0.075)] = B
        img[arc(0.5, 0.86, 0.22, 0.02, 0.6, 0.72)] = B
    img = img[::-1]
    im = bpy.data.images.new(f"rf_{kind}", size, size, alpha=True); im.pixels = img.ravel().tolist()
    m = bpy.data.materials.new(f"rf_{kind}"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = im
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"]); nt.links.new(tex.outputs["Alpha"], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = 0.4
    try: m.blend_method = "HASHED"
    except Exception: pass
    return m
_f = {}
def fmat(kind):
    if kind not in _f: _f[kind] = face_img(kind)
    return _f[kind]

# ---------- R6-Avatar ----------
YELLOW = (0.96, 0.8, 0.26); SKIN = (0.98, 0.8, 0.62)
def _cyl_head(name, r, h, rgb, parent):
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=r, depth=h, location=(0, 0, 0.42))
    o = bpy.context.active_object; o.name = name
    m = o.modifiers.new("bev", "BEVEL"); m.width = 0.13; m.segments = 6; m.limit_method = "ANGLE"
    bpy.ops.object.shade_smooth(); o.data.materials.append(plastic(rgb)); o.parent = parent
    return o

def avatar(name, loc, shirt, pants, skin=YELLOW, hair=None, hat=None, face="smile", scale=1.0, rotz=0.0, longhair=False, extra_faces=()):
    root = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(root)
    root.location = loc; root.rotation_euler = (0, 0, rotz); root.scale = (scale,) * 3
    P = {"root": root}
    hip = bpy.data.objects.new(name + "_hip", None); bpy.context.collection.objects.link(hip); hip.parent = root; hip.location = (0, 0, 0)
    P["hip"] = hip
    for side, k in ((-1, "legL"), (1, "legR")):
        piv = bpy.data.objects.new(name + "_" + k, None); bpy.context.collection.objects.link(piv); piv.parent = hip; piv.location = (side * 0.26, 0, 1.0)
        L.block(name + "_" + k + "_m", (0, 0, -0.5), (0.5, 0.5, 1.0), pants, 0.05, parent=piv)
        P[k] = piv
    L.block(name + "_torso", (0, 0, 1.5), (1.04, 0.52, 1.0), shirt, 0.05, parent=hip)
    for side, k in ((-1, "armL"), (1, "armR")):
        piv = bpy.data.objects.new(name + "_" + k, None); bpy.context.collection.objects.link(piv); piv.parent = hip; piv.location = (side * 0.78, 0, 1.92)
        L.block(name + "_" + k + "_m", (0, 0, -0.46), (0.5, 0.5, 1.0), skin if shirt is None else shirt, 0.05, parent=piv)
        L.block(name + "_" + k + "_h", (0, 0, -0.9), (0.5, 0.5, 0.2), skin, 0.05, parent=piv)
        P[k] = piv
    head = bpy.data.objects.new(name + "_headpiv", None); bpy.context.collection.objects.link(head); head.parent = hip; head.location = (0, 0, 2.0)
    _cyl_head(name + "_head", 0.36, 0.72, skin, head)
    if hair:
        L.block(name + "_hair", (0, 0.03, 0.8), (0.82, 0.82, 0.24), hair, 0.1, parent=head)
        L.block(name + "_hairB", (0, 0.3, 0.55 if not longhair else 0.3), (0.8, 0.26, 0.55 if not longhair else 1.1), hair, 0.08, parent=head)
    if hat == "cap":
        L.block(name + "_cap", (0, 0.02, 0.86), (0.82, 0.82, 0.26), (0.85, 0.15, 0.15), 0.1, parent=head)
        L.block(name + "_capb", (0, -0.5, 0.75), (0.7, 0.4, 0.06), (0.85, 0.15, 0.15), 0.03, parent=head)
    elif hat == "chef":
        L.block(name + "_chef", (0, 0, 1.0), (0.78, 0.78, 0.55), (1, 1, 1), 0.2, parent=head)
    faces = {}
    for i, kind in enumerate((face,) + tuple(extra_faces)):
        bpy.ops.mesh.primitive_plane_add(size=0.6, location=(0, -0.372 - i * 0.0005, 0.42), rotation=(math.pi / 2, 0, 0))
        fp = bpy.context.active_object; fp.name = f"{name}_face_{kind}"; fp.parent = head; fp.data.materials.append(fmat(kind))
        # leicht um den runden Kopf biegen
        sd = fp.modifiers.new("bend", "SIMPLE_DEFORM"); sd.deform_method = "BEND"; sd.deform_axis = "Z"; sd.angle = R(-70)
        faces[kind] = fp
    P["head"] = head; P["faces"] = faces
    return P

# ---------- Keyframes / Animation ----------
prefs = bpy.context.preferences.edit
def K(o, f, const=False, **kw):
    prefs.keyframe_new_interpolation_type = "CONSTANT" if const else "BEZIER"
    for k, v in kw.items():
        setattr(o, k, v); o.keyframe_insert(data_path=k, frame=f)
    prefs.keyframe_new_interpolation_type = "BEZIER"

def set_face(P, kind, f):
    for k, fp in P["faces"].items():
        K(fp, f, True, hide_render=(k != kind))
def init_face(P, kind):
    set_face(P, kind, 1)

def walk(P, f0, f1, period=16, amp=32):
    """Laufzyklus: Beine/Arme schwingen, Hüfte wippt (weich, sinusförmig)."""
    q = period // 4
    for i, f in enumerate(range(f0, f1 + 1, q)):
        s = [0, 1, 0, -1][i % 4]
        K(P["legL"], f, rotation_euler=(R(amp * s), 0, 0)); K(P["legR"], f, rotation_euler=(R(-amp * s), 0, 0))
        K(P["armL"], f, rotation_euler=(R(-amp * 0.8 * s), 0, 0)); K(P["armR"], f, rotation_euler=(R(amp * 0.8 * s), 0, 0))
        K(P["hip"], f, location=(0, 0, 0.06 * abs(s)))
    for k in ("legL", "legR", "armL", "armR"): K(P[k], f1 + q, rotation_euler=(0, 0, 0))
    K(P["hip"], f1 + q, location=(0, 0, 0))

def idle(P, f0, f1, seed=0.0, amt=1.0):
    """Atmen + leichtes Kopfwiegen."""
    for i, f in enumerate(range(f0, f1 + 1, 18)):
        a = math.sin(i * 1.3 + seed)
        K(P["head"], f, rotation_euler=(R(3 * amt * a), 0, R(6 * amt * math.sin(i * 0.7 + seed))))
        K(P["hip"], f, location=(0, 0, 0.025 * amt * (1 if i % 2 else 0)))

def laugh(P, f0, f1, amp=10):
    for i, f in enumerate(range(f0, f1 + 1, 4)):
        s = 1 if i % 2 else -0.4
        K(P["head"], f, rotation_euler=(R(amp * s), 0, R(4 * s)))
        K(P["hip"], f, location=(0, 0, 0.05 if i % 2 else 0))
        K(P["armL"], f, rotation_euler=(R(-30 - 8 * s), 0, R(-20))); K(P["armR"], f, rotation_euler=(R(-30 - 8 * s), 0, R(20)))

class Shots:
    """Kameraschnitte über Timeline-Marker; jede Einstellung bewegt sich weich (ease in/out)."""
    def __init__(self, sc, F): self.sc = sc; self.F = F; self.cams = []
    def add(self, t0, t1, loc, look, lens=35, loc2=None, look2=None, lens2=None):
        c, tg = L.camera(loc, look, lens)
        f0, f1 = self.F(t0), self.F(t1)
        K(c, f0, location=loc); K(c, f1, location=loc2 or loc)
        K(tg, f0, location=look); K(tg, f1, location=look2 or look)
        if lens2: K(c.data, f0, lens=lens); K(c.data, f1, lens=lens2)
        self.cams.append((f0, c)); return c
    def finish(self):
        self.cams.sort(key=lambda x: x[0])
        for f, c in self.cams:
            m = self.sc.timeline_markers.new(f"c{f}", frame=f); m.camera = c
        self.sc.camera = self.cams[0][1]
