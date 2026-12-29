"""Bygger garaget procedurellt i Blender och renderar stillbilder.

Kör:
  /Applications/Blender.app/Contents/MacOS/Blender -b -P garage/blender/build_garage.py -- --samples 256 --cams main

Yttermått, fönster, port och pilastrar följer planritningen (garage 3,85 x 9,60 m).
Takhöjd och inredningens placering är uppskattade från referensbilderna (bilder/).
Koordinater: x = bredd (vänster vägg x=0), y = djup (garageport y=0), z = höjd. Meter.
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Euler

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default
SAMPLES = int(arg("--samples", 200))
CAMS = [c for c in arg("--cams", "main,door,bench").split(",") if c]
EXPORT = "--export" in argv
VISION = "--vision" in argv        # bygg visionen (vision.py) i stället för nuläget
SCALE = int(arg("--scale", 100))
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "renders")

random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
col = scene.collection

# ---------------------------------------------------------------- mått
W, L, H = 3.85, 9.6, 2.25      # bredd, djup, takhöjd
T = 0.4                        # väggtjocklek
PY, PZ = 4.56, (0.0 if VISION else 0.06)   # betongdelen är 4,56 m (uppmätt), resten parkett; i visionen är underlaget avjämnat och samma trägolv lagt tillbaka i nivå med betongen             # parkettpodiets start och höjd

# ---------------------------------------------------------------- material
def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    return m, nt, b

def tex_coord(nt, scale=1.0):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]

def add_bump(nt, b, height_socket, strength=0.3, dist=0.01):
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = strength
    bp.inputs["Distance"].default_value = dist
    nt.links.new(height_socket, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])

def ramp(nt, fac, stops):
    r = nt.nodes.new("ShaderNodeValToRGB")
    els = r.color_ramp.elements
    while len(els) < len(stops):
        els.new(0.5)
    for e, (p, c) in zip(els, stops):
        e.position = p
        e.color = (*c, 1)
    nt.links.new(fac, r.inputs["Fac"])
    return r.outputs["Color"]

def noise(nt, vec, scale, detail=6, rough=0.6):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    nt.links.new(vec, n.inputs["Vector"])
    return n.outputs["Fac"]

def simple(name, color, rough=0.5, metallic=0.0, bump=0.0, bump_scale=60, vary=0.0):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
    if bump or vary:
        v = tex_coord(nt)
        n = noise(nt, v, bump_scale)
        if bump:
            add_bump(nt, b, n, bump, 0.004)
        if vary:
            dark = tuple(c * (1 - vary) for c in color)
            light = tuple(min(1, c * (1 + vary)) for c in color)
            n2 = noise(nt, v, 3.0, 4)
            nt.links.new(ramp(nt, n2, [(0.3, dark), (0.7, light)]), b.inputs["Base Color"])
    return m

def plaster_mat():
    m, nt, b = new_mat("BlaPuts")
    v = tex_coord(nt)
    big = noise(nt, v, 7.0, 10, 0.7)
    b.inputs["Base Color"].default_value = (0.13, 0.33, 0.60, 1)
    colr = ramp(nt, big, [(0.35, (0.09, 0.25, 0.50)), (0.55, (0.13, 0.33, 0.60)), (0.75, (0.36, 0.52, 0.70))])
    nt.links.new(colr, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    fine = noise(nt, v, 28, 10, 0.75)
    mix = nt.nodes.new("ShaderNodeMath"); mix.operation = "ADD"
    nt.links.new(big, mix.inputs[0]); nt.links.new(fine, mix.inputs[1])
    add_bump(nt, b, mix.outputs[0], 0.9, 0.012)
    return m

def concrete_mat(name="Betong", base=(0.36, 0.33, 0.28)):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*base, 1)
    v = tex_coord(nt)
    n1 = noise(nt, v, 1.3, 8, 0.7)
    dark = tuple(c * 0.6 for c in base); light = tuple(min(1, c * 1.35) for c in base)
    nt.links.new(ramp(nt, n1, [(0.3, dark), (0.5, base), (0.75, light)]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9
    add_bump(nt, b, noise(nt, v, 90, 6, 0.7), 0.5, 0.003)
    return m

def pine_mat(name="Furu", base=(0.76, 0.58, 0.33)):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*base, 1)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (14, 14, 1.2)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    n1 = noise(nt, mp.outputs["Vector"], 4.0, 5, 0.6)
    dark = tuple(c * 0.72 for c in base); light = tuple(min(1, c * 1.15) for c in base)
    nt.links.new(ramp(nt, n1, [(0.35, dark), (0.5, base), (0.7, light)]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.6
    add_bump(nt, b, n1, 0.15, 0.002)
    return m

def parquet_mat():
    m, nt, b = new_mat("Parkett")
    b.inputs["Base Color"].default_value = (0.68, 0.46, 0.21, 1)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(90))
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.0015
    br.inputs["Brick Width"].default_value = 0.75
    br.inputs["Row Height"].default_value = 0.068
    br.inputs["Color1"].default_value = (0.62, 0.40, 0.17, 1)
    br.inputs["Color2"].default_value = (0.74, 0.52, 0.25, 1)
    br.inputs["Mortar"].default_value = (0.25, 0.15, 0.06, 1)
    br.offset = 0.37
    nt.links.new(mp.outputs["Vector"], br.inputs["Vector"])
    sc = nt.nodes.new("ShaderNodeMapping"); sc.inputs["Scale"].default_value = (2, 40, 2)
    nt.links.new(tc.outputs["Object"], sc.inputs["Vector"])
    g = noise(nt, sc.outputs["Vector"], 3, 6, 0.6)
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
    mx.inputs["Factor"].default_value = 0.55
    nt.links.new(br.outputs["Color"], mx.inputs["A"])
    nt.links.new(ramp(nt, g, [(0.3, (0.6, 0.6, 0.6)), (0.7, (1, 1, 1))]), mx.inputs["B"])
    nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    wear = noise(nt, tex_coord(nt), 1.5, 6, 0.7)
    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value = 0.22; rr.inputs["To Max"].default_value = 0.5
    nt.links.new(wear, rr.inputs["Value"]); nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
    add_bump(nt, b, br.outputs["Fac"], -0.25, 0.002)
    return m

def ceiling_mat():
    m, nt, b = new_mat("Takskivor")
    b.inputs["Base Color"].default_value = (0.72, 0.64, 0.48, 1)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.004
    br.inputs["Brick Width"].default_value = 2.4
    br.inputs["Row Height"].default_value = 1.2
    br.inputs["Color1"].default_value = (0.74, 0.66, 0.50, 1)
    br.inputs["Color2"].default_value = (0.70, 0.62, 0.46, 1)
    br.inputs["Mortar"].default_value = (0.16, 0.12, 0.08, 1)
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    add_bump(nt, b, br.outputs["Fac"], -0.4, 0.004)
    return m

def emit_mat(name, color, strength):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = strength
    return m

def glass_mat():
    m, nt, b = new_mat("Glas")
    out = nt.nodes["Material Output"]
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    gl = nt.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.02
    mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs["Fac"].default_value = 0.08
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m

M = dict(
    plaster=plaster_mat(), concrete=concrete_mat(), niche=concrete_mat("NischBetong", (0.30, 0.31, 0.33)),
    pine=pine_mat(), pine_dark=pine_mat("FuruMork", (0.45, 0.31, 0.17)), pallet=pine_mat("Pall", (0.42, 0.34, 0.24)),
    parquet=parquet_mat(), ceiling=ceiling_mat(), glass=glass_mat(),
    white=simple("VitLack", (0.85, 0.84, 0.80), 0.4), door=simple("Port", (0.88, 0.87, 0.82), 0.35),
    galv=simple("Galvat", (0.62, 0.64, 0.66), 0.35, 1.0, vary=0.15), steel_dark=simple("MorkStal", (0.05, 0.05, 0.05), 0.5, 0.8),
    black=simple("SvartPlast", (0.02, 0.02, 0.02), 0.45), rubber=simple("Gummi", (0.015, 0.015, 0.015), 0.8),
    grey=simple("GraPlast", (0.42, 0.43, 0.42), 0.5), ltgrey=simple("LjusGra", (0.68, 0.68, 0.66), 0.5),
    teal=simple("Makita", (0.0, 0.33, 0.37), 0.45), yellow=simple("DeWalt", (0.95, 0.72, 0.02), 0.45),
    blue=simple("Scheppach", (0.03, 0.14, 0.55), 0.4), green=simple("FestoolGron", (0.15, 0.75, 0.2), 0.4),
    red=simple("Rod", (0.7, 0.05, 0.04), 0.4), orange=simple("Orange", (0.9, 0.3, 0.03), 0.5),
    terracotta=simple("Terrakotta", (0.62, 0.30, 0.17), 0.85), fabric=simple("ParasollTyg", (0.50, 0.40, 0.33), 0.95, bump=0.3, bump_scale=300),
    carpet=simple("Matta", (0.33, 0.28, 0.20), 1.0, bump=1.0, bump_scale=160, vary=0.35),
    bark=simple("Bark", (0.20, 0.15, 0.10), 0.95, bump=1.0, bump_scale=40, vary=0.4),
    endgrain=simple("Andtra", (0.78, 0.60, 0.36), 0.75, vary=0.2),
    alu=simple("Alu", (0.8, 0.8, 0.8), 0.25, 1.0), dogbed=simple("Hundbadd", (0.33, 0.32, 0.30), 0.6),
    blanket=simple("Filt", (0.22, 0.23, 0.26), 1.0, bump=0.6, bump_scale=200),
    foam=simple("Fogskum", (0.72, 0.58, 0.18), 0.9, bump=1.0, bump_scale=50),
    lamp=emit_mat("Lysror", (1.0, 0.78, 0.45), 26.0), lamp_body=simple("Armatur", (0.9, 0.9, 0.88), 0.4),
    hose=simple("Slang", (0.10, 0.14, 0.11), 0.5), paper=simple("Papper", (0.8, 0.78, 0.72), 0.8),
)
if VISION:      # nya ytskikt: ljusa släta väggar, vitmålat tak, vita lister, neutralt LED-ljus
    M["plaster"] = simple("VisionVagg", (0.80, 0.79, 0.74), 0.8, bump=0.25, bump_scale=25)
    M["fond"] = simple("VisionFondvagg", (0.80, 0.79, 0.74), 0.8, bump=0.25, bump_scale=25)   # bakväggen har eget material så att appen kan byta det
    M["ceiling"] = simple("VisionTak", (0.90, 0.90, 0.88), 0.7)
    M["foam"] = M["white"]
    M["lamp"] = emit_mat("LysrorLED", (1.0, 0.92, 0.80), 12.0)
PAINT = [simple(f"Burk{i}", c, 0.35, m) for i, (c, m) in enumerate([
    ((0.9, 0.9, 0.9), 0), ((0.05, 0.12, 0.4), 0), ((0.7, 0.7, 0.72), 1), ((0.75, 0.1, 0.1), 0), ((0.1, 0.3, 0.6), 0), ((0.85, 0.8, 0.6), 0)])]

# ---------------------------------------------------------------- geometrihjälp
def _finish(bm, name, mat, loc, rot, parent, smooth=False, bevel=0.0):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    ob.location = loc
    if rot is not None:
        if len(rot) == 4:
            ob.rotation_mode = "QUATERNION"; ob.rotation_quaternion = rot
        else:
            ob.rotation_euler = Euler(rot)
    if parent: ob.parent = parent
    if mat is not None: me.materials.append(mat)
    if bevel:
        md = ob.modifiers.new("Bevel", "BEVEL"); md.width = bevel; md.segments = 2
        md.limit_method = "ANGLE"
    return ob

def box(name, loc, size, mat, rot=None, parent=None, bevel=0.004):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    return _finish(bm, name, mat, loc, rot, parent, bevel=min(bevel, min(size) * 0.3))

def bb(name, x0, x1, y0, y1, z0, z1, mat, **kw):
    """Låda från min/max-hörn."""
    return box(name, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), mat, **kw)

def cyl(name, loc, r1, depth, mat, r2=None, rot=None, parent=None, seg=32, cap_mat=None, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r1 if r2 is None else r2, depth=depth)
    if cap_mat is not None:
        for f in bm.faces:
            f.material_index = 1 if abs(f.normal.z) > 0.9 else 0
    for f in bm.faces:
        f.smooth = abs(f.normal.z) < 0.9
    ob = _finish(bm, name, mat, loc, rot, parent, bevel=bevel)
    if cap_mat is not None: ob.data.materials.append(cap_mat)
    return ob

def tube(name, p1, p2, r, mat, parent=None, seg=12):
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return cyl(name, (p1 + p2) / 2, r, d.length, mat, rot=tuple(q), parent=parent, seg=seg)

def torus(name, loc, R, r, mat, rot=None, parent=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=48, minor_segments=10, location=loc)
    ob = bpy.context.active_object; ob.name = name
    if rot: ob.rotation_euler = Euler(rot)
    ob.data.materials.append(mat)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    if parent: ob.parent = parent
    return ob

def empty(name, loc, rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    col.objects.link(e); e.location = loc; e.rotation_euler = Euler(rot)
    return e

def curve(name, pts, r, mat):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = r; cu.bevel_resolution = 4; cu.resolution_u = 16
    sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts): p.co = (*c, 1)
    sp.use_endpoint_u = True; sp.order_u = 4
    ob = bpy.data.objects.new(name, cu); col.objects.link(ob); cu.materials.append(mat)
    return ob

def wall(name, axis, f0, f1, a0, a1, openings, mat):
    """Vägg längs 'axis' (x/y) mellan a0..a1, tjocklek f0..f1 i andra axeln. openings: (b0,b1,z0,z1)."""
    def seg(b0, b1, z0, z1, i):
        if b1 - b0 < 1e-4 or z1 - z0 < 1e-4: return
        if axis == "y": bb(f"{name}_{i}", f0, f1, b0, b1, z0, z1, mat, bevel=0)
        else: bb(f"{name}_{i}", b0, b1, f0, f1, z0, z1, mat, bevel=0)
    cur = a0; i = 0
    for (b0, b1, z0, z1) in sorted(openings):
        seg(cur, b0, 0, H, i); seg(b0, b1, 0, z0, i + 1); seg(b0, b1, z1, H, i + 2)
        cur = b1; i += 3
    seg(cur, a1, 0, H, i)

def window(name, axis, face, out, b0, b1, z0, z1, frame=M["pine_dark"]):
    """Fönster i en öppning. face = innerväggens läge, out = +1/-1 riktning utåt."""
    d0, d1 = face + out * 0.10, face + out * 0.18
    fw = 0.045
    def piece(n, bb0, bb1, zz0, zz1, mat, da=d0, db=d1):
        lo, hi = min(da, db), max(da, db)
        if axis == "y": bb(n, lo, hi, bb0, bb1, zz0, zz1, mat)
        else: bb(n, bb0, bb1, lo, hi, zz0, zz1, mat)
    piece(name + "_karmV", b0, b0 + fw, z0, z1, frame); piece(name + "_karmH", b1 - fw, b1, z0, z1, frame)
    piece(name + "_karmN", b0, b1, z0, z0 + fw, frame); piece(name + "_karmO", b0, b1, z1 - fw, z1, frame)
    iw = 0.035
    for n, a, b_, c, d in [("bV", b0 + fw, b0 + fw + iw, z0 + fw, z1 - fw), ("bH", b1 - fw - iw, b1 - fw, z0 + fw, z1 - fw),
                           ("bN", b0 + fw, b1 - fw, z0 + fw, z0 + fw + iw), ("bO", b0 + fw, b1 - fw, z1 - fw - iw, z1 - fw)]:
        piece(f"{name}_{n}", a, b_, c, d, M["white"], face + out * 0.12, face + out * 0.16)
    piece(name + "_glas", b0 + fw, b1 - fw, z0 + fw, z1 - fw, M["glass"], face + out * 0.137, face + out * 0.143)
    # fönsterbräda
    piece(name + "_brada", b0 - 0.03, b1 + 0.03, z0 - 0.025, z0, frame, face - out * 0.03, face + out * 0.10)


def mark():
    return set(col.objects)
def shift(before, rules, default=(0.0, 0.0)):
    """Flytta sektionens nya objekt. rules: (namnprefix, dx, dy), första träff gäller."""
    for ob in set(col.objects) - before:
        if ob.parent: continue
        dx, dy = default
        for pre, rx, ry in rules:
            if ob.name.startswith(pre): dx, dy = rx, ry; break
        ob.location.x += dx; ob.location.y += dy

# ---------------------------------------------------------------- stomme
floor = bb("Betonggolv", -T, W + T, -T - 3, L + T, -0.2, 0, M["concrete"], bevel=0)
bb("Tak", -T, W + T, -T, L + T, H, H + 0.12, M["ceiling"], bevel=0)
WIN_L1, WIN_L2 = (2.45, 3.63, 1.15, 1.75), (4.83, 6.01, 1.15, 1.75)
WIN_B = (1.35, 2.65, 1.32, 1.82)
NICHE = (0.12, 0.92, 0.0, 2.0 if VISION else 1.75)   # i visionen blir vednischen en dörröppning
DOOR = (0.45, 3.05, 0.0, 2.02)
wall("VaggV", "y", -T, 0, -T, L + T, [WIN_L1, WIN_L2], M["plaster"])
wall("VaggH", "y", W, W + T, -T, L + T, [NICHE], M["plaster"])
wall("VaggBak", "x", L, L + T, 0, W, [WIN_B], M.get("fond", M["plaster"]))
wall("VaggFram", "x", -T, 0, 0, W, [DOOR], M["plaster"])
bb("NischBak", W + 0.36, W + 0.5, NICHE[0] - 0.1, NICHE[1] + 0.1, 0, 2.0, M["niche"], bevel=0)
window("FonsterV1", "y", 0, -1, *WIN_L1)
window("FonsterV2", "y", 0, -1, *WIN_L2)
window("FonsterBak", "x", L, 1, *WIN_B, frame=M["pine"])
# pilastrar på högerväggen
for i, (a, b_) in enumerate([(0.96, 1.65), (4.98, 5.34), (7.74, 8.10)]):   # pilastrar enligt planritningen
    bb(f"Pilaster{i+1}", W - 0.27, W, a, b_, 0, H, M["plaster"], bevel=0.01)
# fogskum/list mellan vägg och tak i verkstadsdelen
for n, a in [("ListV", (0, 0.025, PY, L)), ("ListH", (W - 0.025, W, PY, L)), ("ListB", (0, W, L - 0.025, L))]:
    bb(n, a[0], a[1], a[2], a[3], H - 0.035, H, M["foam"], bevel=0.008)
# parkettpodie
if VISION:      # samma trägolv lagt tillbaka, i nivå med betongen, med en låg övergångslist
    bb("Parkett", 0, W, PY, L, 0, 0.004, M["parquet"], bevel=0)
    bb("ParkettKant", 0, W, PY - 0.03, PY + 0.01, 0, 0.007, M["pine_dark"], bevel=0.002)
else:
    bb("Parkett", 0, W, PY, L, 0, PZ, M["parquet"], bevel=0.003)
    bb("ParkettKant", 0, W, PY - 0.02, PY, 0, PZ + 0.004, M["pine_dark"])

# ---------------------------------------------------------------- belysning
def fixture(name, x, y, length):
    bb(name + "_sockel", x - length / 2, x + length / 2, y - 0.09, y + 0.09, H - 0.03, H, M["lamp_body"])
    bb(name + "_kupa", x - length / 2 + 0.01, x + length / 2 - 0.01, y - 0.08, y + 0.08, H - 0.075, H - 0.03, M["lamp"], bevel=0.01)
fixture("Lysror1", 1.9, 6.45, 1.5)
fixture("Lysror2", 2.0, 8.75, 1.2)
fixture("Lysror3", 1.85, 2.0, 1.2)

world = bpy.data.worlds.new("Himmel"); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.35, 0.55, 1.0, 1)
bg.inputs["Strength"].default_value = 1.6

# ---------------------------------------------------------------- garageport
dx0, dx1 = DOOR[0], DOOR[1]
bb("Port_bakstycke", dx0 - 0.05, dx1 + 0.05, -0.1, -0.05, 0, 2.06, M["door"], bevel=0)
for i in range(4):
    z0 = i * 0.505
    bb(f"Port_sektion{i}", dx0, dx1, -0.06, -0.015, z0 + 0.004, z0 + 0.501, M["door"], bevel=0.006)
    for k in range(1, 4):   # präglade spår
        bb(f"Port_spar{i}_{k}", dx0, dx1, -0.016, -0.013, z0 + k * 0.125 - 0.002, z0 + k * 0.125 + 0.002, M["ltgrey"], bevel=0)
for sx, n in [(dx0 - 0.045, "V"), (dx1 + 0.045, "H")]:
    xx = min(max(sx, 0.03), W - 0.03)
    bb(f"Skena_vert{n}", xx - 0.03, xx + 0.03, 0.01, 0.07, 0, 1.75, M["galv"])
    R = 0.3
    prev = None
    for k in range(9):       # båge
        a = math.radians(k * 90 / 8)
        p = (xx, 0.04 + R - R * math.cos(a), 1.75 + R * math.sin(a))
        if prev: tube(f"Skena_bage{n}{k}", prev, p, 0.028, M["galv"])
        prev = p
    bb(f"Skena_horis{n}", xx - 0.03, xx + 0.03, 0.34, 3.3, 2.02, 2.085, M["galv"])
    bb(f"Skena_horis2{n}", xx - 0.03, xx + 0.03, 0.05, 3.3, 2.12, 2.17, M["galv"])
    tube(f"Skena_pendel{n}", (xx, 3.2, 2.05), (xx, 3.2, H), 0.012, M["galv"])
    for z in (0.5, 1.0, 1.5):
        bb(f"Port_gangjarn{n}{z}", xx - 0.04, xx + 0.04, -0.012, 0.012, z - 0.04, z + 0.04, M["galv"])
bb("Halskena_tvars", dx0 - 0.1, min(dx1 + 0.1, W - 0.01), 3.18, 3.22, 1.985, 2.02, M["steel_dark"])
OX = (dx0 + dx1) / 2
bb("Motorskena", OX - 0.02, OX + 0.02, 0.05, 3.6, 2.12, 2.15, M["galv"])
bb("Portmotor", OX - 0.15, OX + 0.15, 3.5, 3.95, 2.04, 2.19, M["ltgrey"], bevel=0.05)
bb("Portmotor_lampa", OX - 0.1, OX + 0.1, 3.6, 3.8, 2.025, 2.04, M["white"], bevel=0.01)
for y in (1.4, 3.45):
    tube(f"Motorpendel{y}", (OX, y, 2.15), (OX, y, H), 0.01, M["galv"])

# ---------------------------------------------------------------- ved i nischen
_inredning = mark()            # allt härifrån till kamerorna är nulägets inredning
def logs():
    y = NICHE[0] + 0.06
    z = 0.06
    row = 0
    while z < 1.15:
        y = NICHE[0] + 0.05 + random.uniform(0, 0.04)
        rmax = 0
        while y < NICHE[1] - 0.05:
            r = random.uniform(0.035, 0.065)
            top = 1.15 - 0.25 * abs(y - (NICHE[0] + NICHE[1]) / 2) + random.uniform(-0.1, 0.05)
            if z + r < top:
                ln = random.uniform(0.28, 0.36)
                cyl("Ved", (W + 0.03 + ln / 2 + random.uniform(0, 0.04), y + r, z + r), r, ln, M["bark"],
                    rot=(random.uniform(-0.06, 0.06), math.pi / 2 + random.uniform(-0.06, 0.06), 0), seg=random.choice([3, 4, 5, 10, 12]), cap_mat=M["endgrain"])
            y += 2 * r * 0.97; rmax = max(rmax, r)
        z += 2 * rmax * 0.83; row += 1
logs()

# ---------------------------------------------------------------- höger framdel: parasoll, matta, cykel, färghylla
ux, uy = W - 0.62, 1.4
tube("Parasoll_stang", (ux, uy, 0), (ux + 0.03, uy, 2.0), 0.02, M["steel_dark"])
cyl("Parasoll_tyg_o", (ux + 0.025, uy, 1.62), 0.07, 0.7, M["fabric"], r2=0.05, seg=14)
cyl("Parasoll_tyg_n", (ux + 0.02, uy, 1.02), 0.2, 0.5, M["fabric"], r2=0.075, seg=14)
tube("Matta", (W - 0.35, 2.75, 0.14), (W - 0.12, 2.15, 1.95), 0.15, M["carpet"], seg=24)
for i, (px, py) in enumerate([(W - 0.85, 1.25), (W - 1.05, 1.5), (W - 0.8, 1.7), (W - 1.1, 1.15)]):
    cyl(f"Viktskiva{i}", (px, py, 0.02 + 0.0 * i), 0.11, 0.03, M["rubber"])
bb("Sack", W - 0.5, W - 0.2, 1.75, 2.1, 0, 0.42, M["paper"], rot=(0, -0.25, 0), bevel=0.04)
# furubrädor med klossar lutade mot väggen
for i, y in enumerate((2.9, 3.3)):
    box(f"Lutbrada{i}", (W - 0.14, y, 0.62), (0.03, 0.2, 1.25), M["pine"], rot=(0, -0.12, 0))
    for dz in (0.35, 1.18):
        box(f"Lutkloss{i}{dz}", (W - 0.14 - 0.075 + (dz - 0.62) * 0.12, y, dz), (0.09, 0.07, 0.045), M["pine"], rot=(0, -0.12, 0))

def bike(x, y0):
    g = empty("Cykel", (x, y0, 0), (0.07, 0, 0))   # lutar lätt mot väggen
    g.rotation_euler = Euler((0, -0.07, 0))
    P = lambda y, z: (0, y, z)
    fr, bl, ch = M["black"], M["black"], M["alu"]
    rw, fw = P(0.35, 0.345), P(1.42, 0.345)
    for n, c in (("bak", rw), ("fram", fw)):
        torus(f"Cykel_dack_{n}", c, 0.33, 0.02, M["rubber"], rot=(0, math.pi / 2, 0), parent=g)
        torus(f"Cykel_falg_{n}", c, 0.305, 0.009, ch, rot=(0, math.pi / 2, 0), parent=g)
        cyl(f"Cykel_nav_{n}", c, 0.02, 0.08, ch, rot=(0, math.pi / 2, 0), parent=g, seg=12)
        for k in range(18):
            a = k * math.tau / 18
            tube(f"Cykel_eker_{n}{k}", (0.012 * (-1) ** k, c[1], c[2]), (0, c[1] + 0.3 * math.cos(a), c[2] + 0.3 * math.sin(a)), 0.0012, ch, parent=g, seg=4)
        # stänkskärm
        prev = None
        for k in range(11):
            a = math.radians(-15 + k * 21)
            p = (0, c[1] + 0.365 * math.cos(a), c[2] + 0.365 * math.sin(a))
            if prev: tube(f"Cykel_skarm_{n}{k}", prev, p, 0.014, bl, parent=g, seg=6)
            prev = p
    bbk, seat, ht, hb = P(0.80, 0.30), P(0.66, 0.90), P(1.25, 0.98), P(1.29, 0.72)
    for n, a, b_, r in [("sadelror", bbk, seat, 0.016), ("underror", bbk, hb, 0.02), ("overror", P(0.72, 0.62), hb, 0.016),
                        ("styrror", hb, ht, 0.02), ("gaffel", hb, fw, 0.013), ("kedjestag", bbk, rw, 0.011), ("sadelstag", P(0.69, 0.78), rw, 0.009),
                        ("styrstam", ht, P(1.2, 1.12), 0.012), ("sadelstolpe", seat, P(0.63, 1.0), 0.012)]:
        tube("Cykel_" + n, a, b_, r, fr, parent=g)
    tube("Cykel_styre", (-0.27, 1.17, 1.13), (0.27, 1.17, 1.13), 0.011, ch, parent=g)
    for s in (-1, 1):
        tube(f"Cykel_handtag{s}", (s * 0.2, 1.17, 1.13), (s * 0.29, 1.13, 1.13), 0.016, M["rubber"], parent=g)
        tube(f"Cykel_vev{s}", (s * 0.06, 0.80, 0.30), (s * 0.06, 0.80 + s * 0.12, 0.30 - s * 0.12), 0.008, ch, parent=g)
        box(f"Cykel_pedal{s}", (s * 0.1, 0.80 + s * 0.12, 0.30 - s * 0.12), (0.08, 0.06, 0.02), M["black"], parent=g)
    box("Cykel_sadel", (0, 0.6, 1.02), (0.15, 0.26, 0.05), M["black"], parent=g, bevel=0.02)
    cyl("Cykel_drev", (0.05, 0.80, 0.30), 0.09, 0.004, ch, rot=(0, math.pi / 2, 0), parent=g)
    bb("Cykel_pakethallare", -0.07, 0.07, 0.02, 0.5, 0.71, 0.72, M["black"], parent=g)
    tube("Cykel_pakstod", (0, 0.1, 0.71), rw, 0.005, M["black"], parent=g)
    tube("Cykel_stod", (-0.05, 0.6, 0.28), (-0.2, 0.55, 0.0), 0.007, ch, parent=g)
bike(W - 0.52, 2.4)

def paint_shelf(y0, y1):
    x0, x1 = W - 0.33, W - 0.03
    for y in (y0, (y0 + y1) / 2 - 0.012, (y0 + y1) / 2 + 0.012, y1):
        for x in (x0, x1):
            bb("Farghylla_ben", x - 0.012, x + 0.012, y - 0.012, y + 0.012, 0, 1.75, M["black"], bevel=0.002)
    for z in (0.12, 0.5, 0.9, 1.3, 1.7):
        bb("Farghylla_plan", x0, x1, y0, y1, z, z + 0.02, M["black"], bevel=0.002)
        y = y0 + 0.08
        while y < y1 - 0.08:
            r = random.uniform(0.045, 0.085) if z > 0.2 else random.uniform(0.09, 0.13)
            h = random.uniform(0.09, 0.2) if z > 0.2 else random.uniform(0.2, 0.28)
            if random.random() < 0.85:
                cyl("Burk", (random.uniform(x0 + r + 0.01, x1 - r - 0.01), y + r, z + 0.02 + h / 2), r, h, random.choice(PAINT), seg=24, bevel=0.004)
                if random.random() < 0.3 and z > 0.2:
                    cyl("Burk", (x0 + r + 0.02, y + r, z + 0.02 + h + 0.05), r * 0.8, 0.1, random.choice(PAINT), seg=24, bevel=0.004)
            y += 2 * r + random.uniform(0.01, 0.05)
    bb("Farghylla_tråg", x0 + 0.02, x0 + 0.06, y0 + 0.1, y0 + 0.4, 1.72, 2.05, M["ltgrey"], rot=(0, 0.2, 0))
paint_shelf(3.5, 4.48)

# ---------------------------------------------------------------- vänster framdel: trädgårdsredskap
bb("Grasklippare", 0.1, 0.6, 0.5, 1.2, 0.08, 0.38, M["red"], bevel=0.05)
for (x, y) in [(0.1, 0.55), (0.6, 0.55), (0.1, 1.15), (0.6, 1.15)]:
    cyl("Klippare_hjul", (x, y, 0.09), 0.09, 0.04, M["rubber"], rot=(0, math.pi / 2, 0))
tube("Klippare_handtag1", (0.15, 0.6, 0.35), (0.12, 0.25, 1.15), 0.012, M["steel_dark"])
tube("Klippare_handtag2", (0.55, 0.6, 0.35), (0.5, 0.25, 1.15), 0.012, M["steel_dark"])
tube("Klippare_handtag3", (0.12, 0.25, 1.15), (0.5, 0.25, 1.15), 0.012, M["steel_dark"])
for i, (y, m) in enumerate([(1.45, M["pine"]), (1.6, M["yellow"]), (1.72, M["pine"])]):
    tube(f"Redskap{i}", (0.35, y, 0), (0.04, y + 0.05, 1.6), 0.015, m)
bb("Hogtryck", 0.12, 0.45, 1.85, 2.2, 0.05, 0.75, M["grey"], bevel=0.06)
bb("Hogtryck_topp", 0.15, 0.42, 1.88, 2.17, 0.75, 0.85, M["yellow"], bevel=0.03)
bb("Dammsugare2", 0.15, 0.5, 2.45, 2.85, 0.05, 0.55, M["blue"], bevel=0.08)

# ---------------------------------------------------------------- Festool-dammsugare + slang på betonggolvet
vx, vy = 1.2, 3.6
bb("Festool_under", vx - 0.2, vx + 0.2, vy - 0.3, vy + 0.3, 0.08, 0.36, M["ltgrey"], bevel=0.03)
bb("Festool_over", vx - 0.19, vx + 0.19, vy - 0.28, vy + 0.28, 0.36, 0.52, M["black"], bevel=0.04)
bb("Festool_handtag", vx - 0.04, vx + 0.04, vy - 0.2, vy + 0.2, 0.52, 0.56, M["black"], bevel=0.015)
for s in (-1, 1):
    bb(f"Festool_las{s}", vx + s * 0.19, vx + s * 0.2, vy - 0.05, vy + 0.05, 0.4, 0.46, M["green"])
    cyl(f"Festool_hjul{s}", (vx + s * 0.21, vy - 0.2, 0.09), 0.09, 0.04, M["black"], rot=(0, math.pi / 2, 0))
hp = [(vx + 0.05, vy + 0.3, 0.2), (vx + 0.3, vy + 0.5, 0.05), (vx + 0.9, vy + 0.35, 0.03), (vx + 1.3, vy - 0.1, 0.03), (vx + 1.0, vy - 0.6, 0.03),
      (vx + 0.4, vy - 0.65, 0.03), (vx + 0.25, vy - 0.2, 0.03), (vx + 0.7, vy + 0.1, 0.03), (vx + 1.1, vy - 0.25, 0.06), (vx + 0.7, vy - 0.45, 0.05)]
curve("Festool_slang", hp, 0.022, M["hose"])
curve("Kabel", [(W - 0.3, PY + 0.3, 0.7), (W - 0.5, PY - 0.2, 0.02), (3.0, 4.3, 0.01), (2.6, 3.8, 0.01), (2.2, 4.1, 0.01), (vx + 0.2, vy, 0.1)], 0.004, M["black"])

# ---------------------------------------------------------------- arbetsbänk vänster
_m = mark()
def bench(name, x0, x1, y0, y1, h, shelf_z=0.38, legs=(0.045, 0.095)):
    z0 = PZ
    for x in (x0 + 0.03, x1 - 0.03):
        n = max(2, round((y1 - y0) / 1.3) + 1)
        for k in range(n):
            y = y0 + 0.05 + k * (y1 - y0 - 0.1) / (n - 1)
            box(name + "_ben", (x, y, z0 + (h - 0.04) / 2), (legs[0], legs[1], h - 0.04), M["pine"])
        bb(name + "_sarg", x - 0.022, x + 0.022, y0, y1, z0 + h - 0.135, z0 + h - 0.04, M["pine"])
        bb(name + "_sarg_n", x - 0.022, x + 0.022, y0, y1, z0 + shelf_z - 0.095, z0 + shelf_z, M["pine"])
    bb(name + "_skiva", x0 - 0.01, x1 + 0.02, y0 - 0.02, y1 + 0.02, z0 + h - 0.04, z0 + h, M["pine"])
    for k in range(4):
        y = y0 + 0.1 + k * (y1 - y0 - 0.2) / 3
        bb(name + "_regel", x0, x1, y - 0.022, y + 0.022, z0 + shelf_z, z0 + shelf_z + 0.045, M["pine"])
BH = 0.92
bench("Bank", 0.02, 0.78, 3.55, 7.35, BH)   # börjar vid parkettkanten (sektionen flyttas +1.05)
bench("Bank2", 0.02, 0.62, 7.4, 8.32, 0.86)
boardmats = [M["pine"], M["pine"], M["white"], M["pine_dark"], M["ltgrey"]]
for i in range(34):   # virkeshög under bänken
    ln = random.uniform(1.4, 2.7); w = random.choice([0.07, 0.095, 0.12, 0.145, 0.2]); t = random.choice([0.016, 0.022, 0.045])
    lvl = random.random() < 0.55
    z = PZ + (0.45 + random.uniform(0, 0.28) if lvl else 0.02 + random.uniform(0, 0.22))
    x = random.uniform(0.15, 0.7) + (0 if lvl else random.uniform(0, 0.3))
    box("Virke", (x, random.uniform(4.95, 6.2), z), (w, ln, t), random.choice(boardmats),
        rot=(random.uniform(-0.03, 0.03), random.uniform(-0.08, 0.08), random.uniform(-0.12, 0.12)), bevel=0.002)
bz = PZ + BH
# hyvel (blå), bandslip/slipmaskin, kap- och gersåg, småsaker
bb("Hyvel_kropp", 0.12, 0.6, 6.45, 6.95, bz, bz + 0.3, M["blue"], bevel=0.03)
bb("Hyvel_bord", 0.08, 0.64, 6.3, 7.1, bz + 0.3, bz + 0.34, M["ltgrey"])
bb("Hyvel_anhall", 0.1, 0.13, 6.35, 7.05, bz + 0.34, bz + 0.47, M["ltgrey"])
bb("Slip_fot", 0.25, 0.45, 4.6, 4.85, bz, bz + 0.03, M["steel_dark"])
cyl("Slip_motor", (0.35, 4.72, bz + 0.12), 0.07, 0.2, M["blue"], rot=(math.pi / 2, 0, 0))
cyl("Slip_skiva", (0.35, 4.59, bz + 0.12), 0.09, 0.03, M["grey"], rot=(math.pi / 2, 0, 0))
box("Slip_band", (0.4, 4.9, bz + 0.2), (0.09, 0.05, 0.4), M["steel_dark"], rot=(0.5, 0, 0))
bb("Elhyvel", 0.3, 0.42, 4.05, 4.3, bz, bz + 0.12, M["grey"], bevel=0.03)
cyl("Mugg", (0.6, 3.8, bz + 0.05), 0.04, 0.1, M["black"])
cyl("Burk_rod", (0.5, 3.95, bz + 0.07), 0.04, 0.14, M["red"], cap_mat=M["white"])
box("Sag", (0.55, 4.4, bz + 0.005), (0.1, 0.5, 0.004), M["steel_dark"], rot=(0, 0, 0.3))
for i, y in enumerate((6.0, 6.15)):
    bb(f"Skruvdragare{i}_batt", 0.2, 0.28, y, y + 0.11, bz, bz + 0.06, M["black"])
    bb(f"Skruvdragare{i}_grepp", 0.22, 0.26, y + 0.03, y + 0.08, bz + 0.06, bz + 0.18, M["teal"])
    bb(f"Skruvdragare{i}_topp", 0.2, 0.28, y - 0.03, y + 0.12, bz + 0.18, bz + 0.25, M["teal"], bevel=0.015)
for i in range(60):   # spån och skräp
    box("Span", (random.uniform(0.1, 0.75), random.uniform(3.7, 7.2), bz + 0.003), (random.uniform(0.01, 0.04), random.uniform(0.004, 0.012), 0.002),
        M["pine"], rot=(0, 0, random.uniform(0, 3)), bevel=0)
bz2 = PZ + 0.86
bb("Kapsag_bas", 0.12, 0.55, 7.5, 7.95, bz2, bz2 + 0.06, M["ltgrey"])
cyl("Kapsag_klinga", (0.36, 7.72, bz2 + 0.27), 0.13, 0.05, M["grey"], rot=(0, math.pi / 2, 0.3))
bb("Kapsag_motor", 0.2, 0.33, 7.62, 7.82, bz2 + 0.3, bz2 + 0.45, M["black"], bevel=0.03)
tube("Kapsag_arm", (0.2, 7.9, bz2 + 0.05), (0.3, 7.75, bz2 + 0.4), 0.025, M["grey"])
# vägghylla över bänken med brädstaplar
bb("Vagghylla", 0.0, 0.3, 3.75, 5.5, 1.3, 1.325, M["pine_dark"])
for y in (3.95, 4.65, 5.35):
    tube("Vagghylla_konsol", (0.01, y, 1.05), (0.28, y, 1.3), 0.008, M["galv"])
for (y, n, ln) in [(4.1, 5, 0.5), (4.7, 14, 0.42), (5.2, 20, 0.45)]:
    for k in range(n):
        box("Stapelbrada", (0.16 + random.uniform(-0.02, 0.02), y + random.uniform(-0.02, 0.02), 1.325 + 0.011 + k * 0.022),
            (0.22, ln, 0.02), random.choice([M["pine"], M["white"], M["pine"]]), rot=(0, 0, random.uniform(-0.05, 0.05)), bevel=0.002)
cyl("Slangrulle", (0.06, 3.9, 1.55), 0.17, 0.08, M["hose"], rot=(0, math.pi / 2, 0))
# lister uppe vid taket
for k in range(5):
    box("Taklist", (0.08 + k * 0.03, 5.2 + k * 0.1, 2.08 + k * 0.012), (0.03, 2.4, 0.012), M["pine"], rot=(0, 0, random.uniform(-0.03, 0.03)))
# tvingar på bakväggen
for k in range(6):
    x = 0.45 + k * 0.075
    bb("Tving_skena", x, x + 0.012, L - 0.05, L - 0.03, 1.2 - (k % 3) * 0.25, 1.78, M["galv"])
    bb("Tving_back", x - 0.01, x + 0.022, L - 0.12, L - 0.02, 1.72, 1.78, M["orange"] if k % 2 else M["black"])

shift(_m, [("Tving", 0, 0)], (0, 1.05))

# ---------------------------------------------------------------- bakvägg: byrå, cykelkärra, Makita-lådor, hylla med krukor
_m = mark()
bb("Byra_sockel", 1.5, 2.0, L - 0.5, L - 0.03, PZ, PZ + 0.5, M["pine"])
bb("Byra", 1.52, 1.98, L - 0.46, L - 0.04, PZ + 0.5, PZ + 1.02, M["white"], bevel=0.008)
for z in (0.63, 0.88):
    bb("Byra_lada", 1.54, 1.96, L - 0.47, L - 0.46, PZ + z - 0.1, PZ + z + 0.1, M["white"], bevel=0.006)
    cyl("Byra_knopp", (1.75, L - 0.485, PZ + z), 0.015, 0.03, M["black"], rot=(math.pi / 2, 0, 0))
bb("Karra", 1.55, 2.2, 7.3, 7.85, PZ + 0.2, PZ + 0.78, M["black"], bevel=0.03)
for x in (1.52, 2.23):
    torus("Karra_hjul", (x, 7.55, PZ + 0.25), 0.23, 0.02, M["rubber"], rot=(0, math.pi / 2, 0))
tube("Karra_drag", (1.9, 7.3, PZ + 0.75), (2.35, 7.5, PZ + 1.4), 0.012, M["steel_dark"])
cyl("Bordsskiva_rund", (1.38, 7.7, PZ + 0.45), 0.42, 0.03, M["steel_dark"], rot=(0, math.pi / 2 - 0.15, 0), seg=48)
bb("Vitskap", 2.5, 2.95, L - 0.45, L - 0.03, PZ, PZ + 0.72, M["white"], bevel=0.006)
for k in range(3):
    bb(f"Systainer{k}", 2.53, 2.92, L - 0.42, L - 0.1, PZ + 0.72 + k * 0.16, PZ + 0.87 + k * 0.16, M["teal"], bevel=0.012)
    bb(f"Systainer_las{k}", 2.68, 2.77, L - 0.425, L - 0.42, PZ + 0.77 + k * 0.16, PZ + 0.83 + k * 0.16, M["black"])
bb("Krukhylla", 2.35, 3.45, L - 0.2, L, 1.14, 1.16, M["pine"])
for (x, r, h, m) in [(3.38, 0.07, 0.13, M["white"]), (3.36, 0.06, 0.1, M["terracotta"]), (3.15, 0.09, 0.03, M["terracotta"]), (3.0, 0.07, 0.07, M["blue"])]:
    cyl("Kruka", (x, L - 0.1, 1.16 + h / 2 + (0.13 if m is M["terracotta"] and h == 0.1 else 0)), r * 0.75, h, m, r2=r)
cyl("Burk_fonster", (2.95, L + 0.05, WIN_B[2] + 0.04), 0.03, 0.08, M["galv"])

shift(_m, [("Byra", -0.45, 0), ("Karra", -0.35, 1.2), ("Bordsskiva", -0.35, 1.2), ("Vitskap", -0.3, 0), ("Systainer", -0.3, 0),
           ("Kruk", -0.5, 0), ("Kruka", -0.5, 0), ("Burk_fonster", -0.9, 0)])

# ---------------------------------------------------------------- höger bakdel: bänk, skåp, hylla, pallar, virke
_m = mark()
bb("Brunskap", 2.95, 3.5, 7.5, 8.0, PZ, PZ + 0.85, simple("Kartongbrun", (0.5, 0.36, 0.22), 0.7), bevel=0.006)
bb("Verktygsvaska", 3.0, 3.45, 7.55, 7.9, PZ + 0.85, PZ + 1.05, M["black"], bevel=0.04)
bb("Hogskap", 3.3, 3.62, L - 0.4, L - 0.03, PZ, PZ + 1.55, M["pine_dark"])
def table(name, x0, x1, y0, y1, h, leg=0.07, top=0.04, mat=M["pine"]):
    for x in (x0 + leg / 2, x1 - leg / 2):
        for y in (y0 + leg / 2, y1 - leg / 2):
            box(name + "_ben", (x, y, PZ + (h - top) / 2), (leg, leg, h - top), mat)
        bb(name + "_sarg", x - 0.02, x + 0.02, y0, y1, PZ + h - top - 0.09, PZ + h - top, mat)
        bb(name + "_stag", x - 0.02, x + 0.02, y0, y1, PZ + 0.18, PZ + 0.25, mat)
    for y in (y0 + 0.02, y1 - 0.02):
        bb(name + "_sarg2", x0, x1, y - 0.02, y + 0.02, PZ + h - top - 0.09, PZ + h - top, mat)
    bb(name + "_skiva", x0 - 0.01, x1 + 0.01, y0 - 0.01, y1 + 0.01, PZ + h - top, PZ + h, mat)
table("Hogerbank", 3.3, 4.0, 6.7, 7.45, 0.92, mat=M["pine_dark"])
bb("Makitavaska", 3.4, 3.9, 6.75, 7.1, PZ + 0.92, PZ + 1.07, M["teal"], bevel=0.02)
bb("Vitback", 3.45, 3.85, 6.8, 7.2, PZ + 0.02, PZ + 0.22, M["white"], bevel=0.02)
# DeWalt-bordssåg på furustativ
table("Sagstativ", 2.75, 3.4, 5.75, 6.4, 0.55, leg=0.07)
sz = PZ + 0.55
bb("Bordssag_ram", 2.78, 3.37, 5.8, 6.35, sz + 0.02, sz + 0.3, M["steel_dark"], bevel=0.01)
bb("Bordssag_kropp", 2.82, 3.33, 5.78, 6.3, sz + 0.05, sz + 0.27, M["yellow"], bevel=0.02)
bb("Bordssag_bord", 2.76, 3.39, 5.76, 6.38, sz + 0.3, sz + 0.33, M["alu"], bevel=0.003)
bb("Bordssag_anhall", 3.25, 3.3, 5.74, 6.4, sz + 0.33, sz + 0.39, M["alu"])
bb("Bordssag_klingskydd", 3.04, 3.07, 5.95, 6.2, sz + 0.33, sz + 0.4, M["ltgrey"])
bb("Bordssag_knapp", 2.86, 2.92, 5.775, 5.78, sz + 0.1, sz + 0.2, M["red"])
cyl("Bordssag_ratt", (3.1, 5.77, sz + 0.14), 0.05, 0.02, M["black"], rot=(math.pi / 2, 0, 0))
# soptunna, hundbädd, viktskiva
cyl("Soptunna", (2.2, 5.45, PZ + 0.35), 0.2, 0.7, M["black"], r2=0.265, seg=40)
torus("Soptunna_kant", (2.2, 5.45, PZ + 0.7), 0.268, 0.014, M["black"])
cyl("Viktskiva_golv", (2.6, 5.8, PZ + 0.015), 0.16, 0.03, M["rubber"])
bb("Hundbadd", 2.85, 3.6, 4.7, 5.25, PZ, PZ + 0.16, M["dogbed"], bevel=0.05)
bb("Hundbadd_inner", 2.93, 3.52, 4.78, 5.17, PZ + 0.1, PZ + 0.17, simple("BaddInner", (0.2, 0.2, 0.19), 0.8), bevel=0.02)
bb("Hundfilt", 3.0, 3.5, 4.82, 5.12, PZ + 0.14, PZ + 0.22, M["blanket"], rot=(0.05, 0.03, 0.2), bevel=0.035)
# trähylla på högerväggen
sx0, sx1, sy0, sy1 = W - 0.42, W - 0.03, 7.3 - 1.1 + 1.15, 8.25 - 1.1 + 1.15
for x in (sx0, sx1):
    for y in (sy0, sy1):
        bb("Trahylla_ben", x - 0.02, x + 0.02, y - 0.02, y + 0.02, PZ, PZ + 1.85, M["pine_dark"])
for z in (0.35, 0.75, 1.1, 1.45, 1.83):
    bb("Trahylla_plan", sx0, sx1, sy0, sy1, PZ + z, PZ + z + 0.02, M["pine_dark"])
    y = sy0 + 0.05
    while y < sy1 - 0.2:
        w = random.uniform(0.15, 0.3); h = random.uniform(0.07, 0.2)
        if PZ + z + h < H - 0.1:
            bb("Hyllsak", sx0 + 0.04, sx1 - 0.04, y, y + w, PZ + z + 0.02, PZ + z + 0.02 + h,
               random.choice([M["black"], M["black"], M["yellow"], M["teal"], M["grey"], M["green"], M["paper"]]), bevel=0.012)
        y += w + random.uniform(0.02, 0.08)
bb("Elcentral", W - 0.1, W - 0.01, 6.9, 7.2, 1.45, 1.75, M["white"], bevel=0.01)
# plastad vit profilplåt, pallar och virke lutade mot högerväggen
box("Profilplat", (W - 0.42, 5.75, PZ + 0.95), (0.025, 0.9, 1.9), M["white"], rot=(0, -0.22, 0), bevel=0.002)
def pallet(name, x, y, rot):
    g = empty(name, (x, y, PZ), rot)
    for k in range(7):
        box(name + "_slat", (0, -0.5 + k * 0.166, 0.75), (0.02, 0.095, 1.5), M["pallet"], parent=g)
    for z in (0.08, 0.75, 1.42):
        box(name + "_regel", (0.045, 0, z), (0.07, 1.1, 0.09), M["pallet"], parent=g)
pallet("Pall1", W - 0.72, 5.0, (0, -0.2, 0.05))
pallet("Pall2", W - 0.52, 4.95, (0, -0.16, 0.0))
for i in range(16):
    hgt = random.uniform(1.4, 2.1); y = random.uniform(4.4, 5.6)
    box("Lutvirke", (W - 0.2 - random.uniform(0, 0.12), y, PZ + hgt / 2), (random.choice([0.02, 0.045]), random.choice([0.07, 0.095, 0.12]), hgt),
        random.choice([M["pine"], M["pallet"], M["pine_dark"]]), rot=(random.uniform(-0.06, 0.06), -random.uniform(0.04, 0.1), 0), bevel=0.002)
for k in range(4):
    box("Taklist_h", (W - 0.1 - k * 0.035, 5.6, 2.02 + k * 0.01), (0.03, 2.6, 0.012), M["white"] if k % 2 else M["pine"], rot=(0, 0, 0.01 * k))

shift(_m, [("Hogskap", -0.25, 0), ("Trahylla", 0, 0), ("Hyllsak", 0, 0)] +
       [(n, -0.55, 1.1) for n in ("Brunskap", "Verktygsvaska", "Hogerbank", "Makitavaska", "Vitback", "Sagstativ", "Bordssag", "Soptunna", "Viktskiva_golv", "Hund")],
      (0, 1.1))

# ---------------------------------------------------------------- skräp på golven
for i in range(90):
    on_parquet = random.random() < 0.6
    p = (random.uniform(0.9, 3.0), random.uniform(4.8, 8.6), PZ + 0.002) if on_parquet else (random.uniform(0.3, 3.5), random.uniform(0.4, 4.45), 0.002)
    box("Skrap", p, (random.uniform(0.01, 0.07), random.uniform(0.003, 0.012), 0.003), random.choice([M["pine"], M["bark"], M["pine_dark"]]),
        rot=(0, 0, random.uniform(0, 3.1)), bevel=0)
bb("Plastpase", 2.85, 3.4, 3.9, 4.3, 0, 0.1, M["white"], rot=(0, 0, 0.3), bevel=0.04)
cyl("Burk_golv", (2.8, 4.15, 0.033), 0.033, 0.12, M["green"], rot=(math.pi / 2, 0, 0.6), cap_mat=M["alu"])
for i, (x, y, r) in enumerate([(2.7, 3.6, 0.4), (2.85, 3.4, -0.5)]):
    box(f"Aluprofil{i}", (x, y, 0.02), (0.04, 0.5, 0.04), M["alu"], rot=(0, 0, r))

if VISION:
    for ob in list(set(col.objects) - _inredning) + [o for o in col.objects if o.name.startswith("Lysror")]:
        bpy.data.objects.remove(ob, do_unlink=True)
    exec(compile(open(os.path.join(HERE, "vision.py")).read(), "vision.py", "exec"))

# ---------------------------------------------------------------- kameror
def cam(name, loc, target, lens=24, portrait=True):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = 0.05
    ob = bpy.data.objects.new(name, cd); col.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    ob["portrait"] = portrait
    return ob
cams = {
    "main": cam("Kam_verkstad", (1.9, 2.9, 1.5), (1.95, 9.3, 1.05), 22),
    "door": cam("Kam_vedhorna", (1.3, 3.2, 1.45), (3.7, 0.5, 1.0), 22),
    "bench": cam("Kam_bank", (2.9, 6.3, 1.6), (0.2, 7.4, 0.8), 22),
    "office": cam("Kam_kontor", (3.0, 6.3, 1.6), (1.5, 9.5, 0.85), 20),
    "shelf": cam("Kam_lagerhylla", (3.0, 2.7, 1.25), (0.0, 1.7, 0.75), 20),
    "wall": cam("Kam_cykelvagg", (0.6, 3.6, 1.4), (3.85, 3.3, 1.0), 20),
}

# ---------------------------------------------------------------- render
scene.render.engine = "CYCLES"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"; prefs.get_devices()
    for d in prefs.devices: d.use = True
    scene.cycles.device = "GPU"
except Exception as e:
    print("GPU ej tillgänglig, kör CPU:", e)
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 8
scene.cycles.caustics_reflective = False; scene.cycles.caustics_refractive = False
scene.view_settings.exposure = float(arg("--exposure", 0.0))
scene.render.resolution_percentage = SCALE
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 92
scene.camera = cams["main"]

os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "..", "garage_vision.blend" if VISION else "garage.blend"))
for c in CAMS:
    if c not in cams: continue
    scene.camera = cams[c]
    scene.render.resolution_x, scene.render.resolution_y = (1200, 1600) if cams[c]["portrait"] else (1600, 1200)
    scene.render.filepath = os.path.join(OUT, f"garage_{'vision_' if VISION else ''}{c}.jpg")
    bpy.ops.render.render(write_still=True)
    print("RENDERAD", scene.render.filepath)

# ---------------------------------------------------------------- export till webben (three.js)
if EXPORT:
    # Procedurella noder följer inte med i glTF: koppla loss dem så att plana basfärger exporteras.
    for m in bpy.data.materials:
        if not m.node_tree: continue
        b = m.node_tree.nodes.get("Principled BSDF")
        if not b: continue
        for sock in ("Base Color", "Normal", "Roughness"):
            for l in list(b.inputs[sock].links): m.node_tree.links.remove(l)
    for o in scene.objects:      # dörrarna exporteras stängda; appen vrider dem runt gångjärnen
        if o.name.startswith("Dorrnav"): o.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    geo = [o for o in scene.objects if o.type in {"MESH", "CURVE"}]
    for o in geo: o.select_set(True)
    bpy.context.view_layer.objects.active = geo[0]
    bpy.ops.object.convert(target="MESH")          # applicerar modifierare, kurvor blir mesh
    # Allt slås ihop till ett objekt, utom mellanväggens utformningar (MV1_, MV2_ ...) som blir ett objekt var.
    groups = {}
    for o in scene.objects:
        if o.type != "MESH": continue
        o.hide_render = False
        key = "Garage"
        if o.name[:2] in ("MV", "MD") and o.name[2].isdigit():
            key = ("Mellanvagg_" if o.name[1] == "V" else "Dorr_") + o.name[2]
        groups.setdefault(key, []).append(o)
    joined = []
    for key, obs in groups.items():
        bpy.ops.object.select_all(action="DESELECT")
        for o in obs: o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        if len(obs) > 1: bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        ob.name = key
        me = ob.data
        # Lådprojicerade UV i meter (världskoordinater) så att kaklade texturer kan läggas på i three.js.
        uv = me.uv_layers.new(name="UVMap") if not me.uv_layers else me.uv_layers[0]
        mw = ob.matrix_world; nm = mw.to_3x3()
        for poly in me.polygons:
            n = nm @ poly.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            for li in poly.loop_indices:
                co = mw @ me.vertices[me.loops[li].vertex_index].co
                uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)
        joined.append(ob)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in joined: ob.select_set(True)
    glb = os.path.join(HERE, "..", "..", "public", "garage", "vision.glb" if VISION else "garage.glb")
    os.makedirs(os.path.dirname(glb), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_apply=True,
                              export_cameras=False, export_lights=False, export_yup=True)
    print("EXPORTERAD", glb)
