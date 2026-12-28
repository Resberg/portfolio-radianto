"""Model, animate and export every 3D object on the site.
Run: blender -b --factory-startup -P blender/build.py"""
import math
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parent.parent
TEX = ROOT / "blender/tex"
FPS = 30
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = FPS


def rgb(h):
    """#rrggbb -> linear RGBA"""
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [*[x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c], 1]


def mat(name, color="#ffffff", tex=None, rough=.5, metal=0.0, alpha=1.0, emit=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = rgb(color)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Alpha"].default_value = alpha
    if emit:
        p.inputs["Emission Color"].default_value = rgb(color)
        p.inputs["Emission Strength"].default_value = emit
    if alpha < 1:
        m.surface_render_method = "BLENDED"
    if tex:
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(TEX / tex), check_existing=True)
        m.node_tree.links.new(t.outputs["Color"], p.inputs["Base Color"])
        if emit:
            m.node_tree.links.new(t.outputs["Color"], p.inputs["Emission Color"])
        if tex.endswith(".png"):  # cut-out: rounding the alpha exports as glTF MASK
            r = m.node_tree.nodes.new("ShaderNodeMath")
            r.operation = "ROUND"
            m.node_tree.links.new(t.outputs["Alpha"], r.inputs[0])
            m.node_tree.links.new(r.outputs[0], p.inputs["Alpha"])
    return m


def link(ob, parent, loc=(0, 0, 0)):
    scene.collection.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    return ob


def root(name):
    return link(bpy.data.objects.new(name, None), None)


def plate(name, parent, loc, pts, t, front, inner, back=None, y0=0):
    """Sheet in the XZ plane facing -Y, origin on its hinge. pts is a CCW outline seen from the front."""
    n = len(pts)
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, y0, z) for x, z in pts] + [(x, y0 + t, z) for x, z in pts], [],
                   [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
                   + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)])
    for m in (front, back or inner, inner):
        me.materials.append(m)
    xs, zs = [p[0] for p in pts], [p[1] for p in pts]
    uv = me.uv_layers.new()
    for f in me.polygons:
        f.material_index = min(f.index, 2)
        for li in f.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            u = (v.x - min(xs)) / (max(xs) - min(xs))
            uv.data[li].uv = (1 - u if f.index == 1 else u, (v.z - min(zs)) / (max(zs) - min(zs)))
    return link(bpy.data.objects.new(name, me), parent, loc)


def rect(x0, z0, x1, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def finish(ob, name, parent, material, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), bevel=0):
    """Name, parent, shade and bevel the object an operator just added."""
    ob.name = name
    ob.parent = parent
    ob.location, ob.rotation_euler, ob.scale = loc, rot, scale
    ob.data.materials.clear()
    ob.data.materials.append(material)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    if bevel:
        b = ob.modifiers.new("bevel", "BEVEL")
        b.width, b.segments = bevel, 3
    return ob


def cube(name, parent, m, loc, size, bevel=.02, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1)
    return finish(bpy.context.object, name, parent, m, loc, rot, size, bevel)


def cyl(name, parent, m, loc, r, depth, rot=(0, 0, 0), bevel=0, verts=48, r2=None):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    return finish(bpy.context.object, name, parent, m, loc, rot, bevel=bevel)


def ball(name, parent, m, loc, scale, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1)
    return finish(bpy.context.object, name, parent, m, loc, rot, scale)


def tube(name, parent, m, pts, r, smooth=True):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = "3D", r, 4, 10
    s = cu.splines.new("NURBS" if smooth else "POLY")
    s.points.add(len(pts) - 1)
    for p, co in zip(s.points, pts):
        p.co = (*co, 1)
    if smooth:
        s.use_endpoint_u, s.order_u = True, 4
    cu.materials.append(m)
    return link(bpy.data.objects.new(name, cu), parent)


def lathe(name, parent, m, profile, seg=48):
    vs = [(r * math.cos(a), r * math.sin(a), z) for r, z in profile
          for a in (2 * math.pi * i / seg for i in range(seg))]
    fs = [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i)
          for j in range(len(profile) - 1) for i in range(seg)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    me.materials.append(m)
    uv = me.uv_layers.new()
    for f in me.polygons:
        f.use_smooth = True
        i, j = f.index % seg, f.index // seg
        for li, (du, dv) in zip(f.loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[li].uv = ((i + du) / seg, (j + dv) / (len(profile) - 1))
    return link(bpy.data.objects.new(name, me), parent)


def animate(ob, clip, path, keys):
    """keys: [(frame, value)]. Tracks sharing a name are exported as one glTF clip."""
    for f, v in keys:
        setattr(ob, path, v)
        ob.keyframe_insert(path, frame=f)
    ad = ob.animation_data
    act = ad.action
    slot = ad.action_slot
    ad.action = None
    tr = ad.nla_tracks.new()
    tr.name = clip
    st = tr.strips.new(clip, 0, act)
    st.action_slot = slot


def turn(ob, clip, axis, deg, start, end):
    r = [0, 0, 0]
    r["XYZ".index(axis)] = math.radians(deg)
    keys = [(start, (0, 0, 0)), (end, tuple(r))]
    if start > 0:
        keys.insert(0, (0, (0, 0, 0)))
    animate(ob, clip, "rotation_euler", keys)


# ---- Glow Juice carton: Radianto's print-ready dieline, folded. Outlines are pixels of blender/source/glow-faw.webp. ----
SHEET = (1258, 1280)
PX, CX, CZ = 2 / 731, 1000, 664.5  # units per pixel; center of the front panel
T = .007
box = root("Box")
inner = mat("board", "#fbeee6", rough=.8)
art = mat("box_faw", tex="box_faw.png", rough=.36)


def panel(name, parent, hinge, pts, axis, deg, start, end, lift=0, inside=None):
    """Part of the sheet, turning around `hinge` (pixels). pts is clockwise in pixels."""
    hx, hy = hinge
    px, py = parent["hinge"] if parent else (CX, CZ)
    local = [((x - hx) * PX, (hy - y) * PX) for x, y in reversed(pts)]
    ob = plate(name, parent or box, ((hx - px) * PX, 0, (py - hy) * PX + lift), local, T, art, inner, inside)
    ob["hinge"] = hinge
    uv = ob.data.uv_layers[0]
    for f in ob.data.polygons:
        for li in f.loop_indices:
            v = ob.data.vertices[ob.data.loops[li].vertex_index].co
            uv.data[li].uv = ((hx + v.x / PX) / SHEET[0], 1 - (hy - v.z / PX) / SHEET[1])
    if deg:
        turn(ob, "Fold", axis, deg, start, end)
    return ob


def wall(x0, x1):
    return ((x0, 299), (x1, 299), (x1, 1030), (x0, 1030))


f = panel("Box_front", None, (CX, CZ), wall(825, 1174), None, 0, 0, 0, inside=mat("box_inside", tex="box_inside.png", rough=.8))
girl = panel("Box_girl", f, (825, CZ), wall(588, 825), "Z", -90, 0, 28)
back = panel("Box_back", girl, (588, CZ), wall(238, 588), "Z", -90, 4, 34)
how = panel("Box_how", back, (238, CZ), wall(1, 238), "Z", -90, 8, 38)
panel("Box_glue", f, (1174, CZ), ((1174, 302), (1255, 427), (1255, 906), (1174, 1027)), "Z", 94, 0, 26)
# Bottom, then the sachet drops in, then the top closes.
for nm, par, x0, x1, deg, t0, lift in (("how", how, 3, 236, 92, 36, T), ("girl", girl, 590, 823, 92, 36, T), ("back", back, 240, 586, 91, 40, T * .5), ("front", f, 827, 1172, 90, 44, 0)):
    y1 = 1156 if nm in ("how", "girl") else 1262
    panel(f"Box_bottom_{nm}", par, (x0, 1030), ((x0, 1030), (x1, 1030), (x1, y1), (x0, y1)), "X", deg, t0, t0 + 14, lift)
panel("Box_top_how", how, (5, 299), ((5, 299), (5, 272), (16, 260), (40, 187), (48, 176), (60, 174), (233, 174), (233, 299)), "X", -93, 62, 74, -T)
panel("Box_top_girl", girl, (592, 299), ((592, 299), (592, 174), (766, 174), (778, 178), (786, 188), (810, 260), (821, 272), (821, 299)), "X", -93, 62, 74, -T)
lid = panel("Box_top_lid", back, (240, 299), ((240, 299), (240, 68), (586, 68), (586, 299)), "X", -90, 68, 84)
panel("Box_top_tuck", lid, (246, 68), ((246, 68), (246, 38), (252, 18), (264, 6), (282, 2), (544, 2), (562, 6), (574, 18), (580, 38), (580, 68)), "X", -88, 64, 80)
sachet = plate("Box_sachet", box, (0, .2, 0), rect(-.4, -.93, .4, .72), .05, mat("sachet", tex="sachet.jpg", rough=.3), mat("sachet_back", "#f3b3c9", rough=.4))
for fr, k in ((0, 0), (44, 0), (48, 1)):  # hidden while the sheet is flat
    sachet.scale = (k, k, k)
    sachet.keyframe_insert("scale", frame=fr)
animate(sachet, "Fold", "location", [(0, (0, .2, 1.9)), (46, (0, .2, 1.9)), (62, (0, .2, 0))])

# ---- Climate Change? book, wrapped in the print cover: opens to its real spread ----
W, H, BT = 1.2, 1.7, .16
book = root("Book")
paper = mat("paper", "#f7f2e6", rough=.9)
green = mat("book_green", "#1c7a63", rough=.5)
plate("Book_back", book, (-W / 2, BT / 2, 0), rect(0, -H / 2, W, H / 2), .02, green, green, mat("book_back", tex="book_back.jpg", rough=.35))
spine = plate("Book_spine", book, (-W / 2, BT / 2 + .02, 0), rect(0, -H / 2, BT + .05, H / 2), .012, mat("book_spine", tex="book_spine.jpg", rough=.35), green)
spine.rotation_euler = (0, 0, math.radians(-90))
cube("Book_pages", book, paper, (-.02, .01, 0), (W - .06, BT - .01, H - .06), 0)
cov = plate("Book_cover", book, (-W / 2, 0, 0), rect(0, -H / 2, W, H / 2), .02, mat("book_front", tex="book_front.jpg", rough=.35), green, y0=-BT / 2 - .03)
plate("Book_spread", book, (-W / 2 + .01, -BT / 2 + .0125, 0), rect(0, -H / 2 + .03, W - .06, H / 2 - .03), .002, mat("page_right", tex="page_right.jpg", rough=.8), paper)
turn(cov, "Open", "Z", -180, 0, 40)  # hinged mid-spine, so the open cover lies behind the pages
# One action per object: the exporter keeps a single "Open" track for each, so location keys go in before the turn.
for fr, y in ((0, BT / 2 + .02), (40, BT / 2 + .05)):  # spine swings flat behind both covers
    spine.location = (-W / 2 + fr * .0025, y, 0)
    spine.keyframe_insert("location", frame=fr)
animate(spine, "Open", "rotation_euler", [(0, spine.rotation_euler[:]), (40, (0, 0, -math.pi))])
for i in range(4):
    lf = plate(f"Book_leaf{i}", book, (-W / 2 + .01, -BT / 2 + .0035 + i * .002, 0), rect(0, -H / 2 + .03, W - .06, H / 2 - .03), .001, paper, paper,
               mat("page_left", tex="page_left.jpg", rough=.8) if i == 3 else None)
    for fr, k in ((0, i), (8 + i * 7, i), (46 + i * 7, 3 - i)):  # the stack order flips with the pages
        lf.location.y = -BT / 2 + .0035 + k * .002
        lf.keyframe_insert("location", frame=fr)
    turn(lf, "Open", "Z", -174 + i * 2, 8 + i * 7, 46 + i * 7)
animate(book, "Open", "location", [(0, (0, 0, 0)), (44, (W / 2, 0, 0))])

# ---- The Box That Becomes a Bag: 22.4 x 23.8 x 4.8 cm in the construction drawing ----
bag = root("Bag")
BW, BH, BD = 1.4, 1.48, .34
purple, gold = mat("bag_purple", "#6a2fb0", rough=.3), mat("gold", "#eab03a", rough=.3, metal=.45)
pink, red = mat("bag_pink", "#ee6aa8", rough=.4), mat("bag_red", "#ee4460", rough=.4)
leaf, dark = mat("bag_leaf", "#8cc63f", rough=.5), mat("bag_dark", "#4a1530", rough=.5)
cube("Bag_core", bag, mat("bag_side", "#e893bd", rough=.45), (0, .01, 0), (BW, BD - .02, BH), .012)
plate("Bag_front", bag, (0, -BD / 2 - .012, 0), rect(-BW / 2, -BH / 2, BW / 2, BH / 2), .012, mat("bag_body", tex="bag_body.jpg", rough=.42), pink)


def scallop(w, top, bottom, k=0):
    """Flap outline: straight top, five round lobes that hang lower towards the middle."""
    pts = [(w / 2, top), (-w / 2, top)]
    lobe = w / 5
    for i in range(5):
        cx, cz = -w / 2 + lobe * (i + .5), bottom + (.2, .09, 0, .09, .2)[i]
        pts += [(cx + (lobe / 2 + k) * math.cos(a), cz + (lobe / 2 + k) * math.sin(a)) for a in (math.pi + math.pi * n / 10 for n in range(11))]
    return pts


plate("Bag_trim", bag, (0, -BD / 2 - .024, 0), scallop(BW, BH / 2, .06, .025), .012, gold, gold)
plate("Bag_flap", bag, (0, -BD / 2 - .036, 0), scallop(BW, BH / 2, .1), .012, mat("bag_flap", tex="bag_flap.jpg", rough=.36), purple)
cube("Bag_lid", bag, mat("bag_lid", "#e8437f", rough=.4), (0, 0, BH / 2 + .008), (BW, BD + .06, .016), .005)
for s in (-1, 1):
    ball(f"Bag_bow{s}", bag, purple, (s * .2, -BD / 2 - .11, -.06), (.2, .065, .12), (0, s * -.35, 0))
    cube(f"Bag_tail{s}", bag, purple, (s * .1, -BD / 2 - .07, -.24), (.09, .025, .3), .01, (0, s * -.3, 0))
    cyl(f"Bag_ring{s}", bag, gold, (s * (BW / 2 + .015), 0, .55), .06, .04, (0, math.pi / 2, 0), .01)
ball("Bag_knot", bag, purple, (0, -BD / 2 - .13, -.06), (.07, .06, .08))
Y = -BD / 2 - .09
cube("Bag_strawberry", bag, pink, (-.37, Y, -.5), (.34, .12, .32), .02)
cube("Bag_pomelo", bag, red, (.37, Y, -.5), (.4, .12, .32), .04)
for s in (-1, 1):
    cyl(f"Bag_ear_p{s}", bag, pink, (-.37 + s * .11, Y, -.31), .07, .12, (0, 0, 0), verts=24, r2=.01)
    cyl(f"Bag_ear_r{s}", bag, red, (.37 + s * .15, Y, -.31), .08, .13, (0, 0, 0), verts=24, r2=.01)
    ball(f"Bag_eye_p{s}", bag, mat("bag_eye", "#fbdf83", rough=.4), (-.37 + s * .08, Y - .062, -.5), (.035, .012, .05))
    cube(f"Bag_eye_r{s}", bag, dark, (.37 + s * .09, Y - .063, -.48), (.1, .01, .016), .004, (0, s * .12, 0))
ball("Bag_leaf", bag, leaf, (-.37, Y, -.33), (.09, .06, .035))
for i in range(4):
    ball(f"Bag_grass{i}", bag, leaf, (.22 + i * .1, Y - .02, -.65), (.06, .07, .05))
tube("Bag_strap", bag, purple, [(-BW / 2 - .02, 0, .55), (-.9, 0, 1.0), (-.6, 0, 1.6), (0, 0, 1.8), (.6, 0, 1.6), (.9, 0, 1.0), (BW / 2 + .02, 0, .55)], .03)

# ---- Calendar: January flips away to reveal November ----
W, H = 1.0, 2.0
cal = root("Calendar")
metal = mat("steel", "#33383a", rough=.35, metal=.8)
plate("Cal_board", cal, (0, .04, 1), rect(-W / 2, -H, W / 2, 0), .03, paper, paper)
plate("Cal_nov", cal, (0, .03, 1), rect(-W / 2 + .01, -H + .01, W / 2 - .01, -.0), .004, mat("cal_nov", tex="177.jpg", rough=.7), paper)
jan = plate("Cal_jan", cal, (0, 0, 1.03), rect(-W / 2 + .01, -H - .02, W / 2 - .01, -.03), .004, mat("cal_jan", tex="176.jpg", rough=.5), paper)
turn(jan, "Flip", "X", -352, 0, 50)
for i in range(12):
    bpy.ops.mesh.primitive_torus_add(major_radius=.05, minor_radius=.009, major_segments=20, minor_segments=8)
    finish(bpy.context.object, f"Cal_ring{i}", cal, metal, (-.44 + i * .08, .03, 1.02), (0, math.pi / 2, 0))

# ---- Sketch sheet and pencil ----
sk = root("Sketch")
plate("Sketch_paper", sk, (0, .1, 0), rect(-.8, -.77, .8, .77), .015, mat("sketch", tex="183.jpg", rough=.85), paper)
tilt = link(bpy.data.objects.new("Pencil", None), sk, (.35, -.16, .1))
tilt.rotation_euler = (.12, .6, 0)
cyl("Pencil_body", tilt, mat("pencil", "#b8573c", rough=.35), (0, 0, .15), .075, 1.3, verts=6)
cyl("Pencil_wood", tilt, mat("rawwood", "#e6c193", rough=.7), (0, 0, -.6), .02, .2, verts=24, r2=.075)
cyl("Pencil_lead", tilt, metal, (0, 0, -.72), .001, .05, verts=16, r2=.02)
cyl("Pencil_ferrule", tilt, gold, (0, 0, .85), .078, .12)
cyl("Pencil_eraser", tilt, mat("eraser", "#ef9aa6", rough=.8), (0, 0, .97), .072, .14, bevel=.025)

# ---- Pasa Rame entrance gate, laid out on the pixels of the concept drawing ----
gate = root("Gate")


def gx(x):
    return (x - 655) / 400


def gz(y):
    return (620 - y) / 400


def outline(*pts):
    """Clockwise pixel outline from the drawing -> counterclockwise plate outline."""
    return [(gx(x), gz(y)) for x, y in reversed(pts)]


bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1)
_seed = bpy.context.object
bpy.ops.object.shade_smooth()
_balls = {}


def blob(name, parent, m, loc, scale):
    """Scaled ball. Balls of one material share a mesh, which keeps the GLB small."""
    if m.name not in _balls:
        _balls[m.name] = _seed.data.copy()
        _balls[m.name].materials.append(m)
    o = link(bpy.data.objects.new(name, _balls[m.name]), parent, loc)
    o.scale = scale
    return o


def gblob(name, m, x, y, rx, ry, d, depth):
    return blob(name, gate, m, (gx(x), d, gz(y)), (rx / 400, depth, ry / 400))


def box_px(name, m, x0, y0, x1, y1, d, depth, bevel=.01):
    return cube(name, gate, m, (gx((x0 + x1) / 2), d, gz((y0 + y1) / 2)), ((x1 - x0) / 400, depth, (y1 - y0) / 400), bevel)


gblue, gpurple = mat("gate_blue", "#3aa5d8", rough=.6), mat("gate_purple", "#7a1f95", rough=.5)
gorange, gyellow = mat("gate_orange", "#e8741c", rough=.4), mat("gate_yellow", "#f7cf4e", rough=.2)
cloud, gpink = mat("gate_cloud", "#fbfbff", rough=1), mat("gate_pink", "#e83f7c", rough=.5)
grass, white = mat("gate_grass", "#86c993", rough=.8), mat("gate_white", "#ffffff", rough=.5)
for i, (x, y, rx, ry) in enumerate(((655, 300, 200, 130), (450, 330, 110, 85), (330, 360, 80, 65), (865, 330, 110, 85), (980, 360, 80, 65), (655, 480, 330, 62), (480, 470, 130, 65), (840, 470, 130, 65))):
    gblob(f"Gate_back{i}", cloud, x, y, rx, ry, .12, .16)
for s in (-1, 1):
    for i, (x, y, r) in enumerate(((355, 405, 78), (415, 478, 62), (290, 440, 62), (330, 490, 72), (380, 500, 60))):
        gblob(f"Gate_cloud{s}{i}", cloud, 655 + s * x, y, r, r * .85, -.06, .2)
    c = 655 + s * 366
    box_px(f"Gate_pillar{s}", gblue, c - 60, 520, c + 60, 1090, 0, .26)
    for y in (932, 991):
        box_px(f"Gate_band{s}{y}", gpurple, c - 62, y - 20, c + 62, y + 20, 0, .27, .004)
    cyl(f"Gate_disc{s}", gate, gorange, (gx(655 + s * 195), -.09, gz(482)), .1, .05, (math.pi / 2, 0, 0), .01)
    # Mascot
    m = 655 + s * 340
    gblob(f"Gate_head{s}", gpink, m, 893, 66, 64, -.3, .14)
    gblob(f"Gate_cheek{s}", gpink, m, 925, 75, 42, -.3, .14)
    gblob(f"Gate_body{s}", gpink, m, 1010, 40, 72, -.28, .09)
    for q in (-1, 1):
        gblob(f"Gate_eye{s}{q}", white, m + q * 29, 882, 14, 24, -.425, .02)
        gblob(f"Gate_grass{s}{q}", grass, m + q * 48, 1082, 46, 24, -.3, .12)
        tube(f"Gate_arm{s}{q}", gate, gpink, [(gx(m + q * 25), -.28, gz(975)), (gx(m + q * 50), -.3, gz(985)), (gx(m + q * 78), -.34, gz(1025))], .04, False)
        gblob(f"Gate_hand{s}{q}", gpink, m + q * 78, 1025, 18, 18, -.34, .045)
        gblob(f"Gate_leg{s}{q}", gpink, m + q * 20, 1062, 18, 28, -.28, .06)
    tube(f"Gate_smile{s}", gate, white, [(gx(m - 26), -.425, gz(922)), (gx(m - 12), -.445, gz(942)), (gx(m + 12), -.445, gz(942)), (gx(m + 26), -.425, gz(922))], .011)
plate("Gate_wing", gate, (0, -.12, 0), outline((183, 350), (1130, 345), (1060, 385), (800, 445), (520, 445), (250, 385)), .08, gpurple, gpurple)
gblob("Gate_plane", gorange, 658, 440, 140, 86, -.14, .3)
gblob("Gate_nose", gorange, 658, 395, 100, 88, -.14, .24)
gblob("Gate_glass", gyellow, 658, 372, 88, 52, -.2, .22)
gblob("Gate_roof", gorange, 658, 326, 52, 28, -.18, .16)
prop = link(bpy.data.objects.new("Gate_prop", None), gate, (gx(658), -.5, gz(418)))
for q in (-1, 1):
    blob(f"Gate_blade{q}", prop, gpurple, (0, 0, q * .14), (.036, .014, .15))
cyl("Gate_hub", prop, gorange, (0, -.01, 0), .03, .07, (math.pi / 2, 0, 0), .008)
bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
turn(prop, "Spin", "Y", 360, 0, 60)
bpy.context.preferences.edit.keyframe_new_interpolation_type = "BEZIER"
LOGO = ((428, 170), (440, 152), (500, 148), (660, 158), (815, 165), (836, 182), (842, 232), (826, 250), (820, 305), (808, 322), (690, 303), (622, 299), (520, 318), (494, 319), (478, 266), (452, 260))
logo = mat("gate_logo", tex="gate_logo.jpg", rough=.6)
plate("Gate_logo", gate, (0, -.24, 0), outline(*LOGO), .03, logo, white)
box_px("Gate_board", gpurple, 926, 574, 1101, 689, -.16, .04)
small = plate("Gate_logo_small", gate, (gx(1015), -.2, gz(580)), [(gx(x) * .31 + .015, (gz(y) - gz(235)) * .31) for x, y in reversed(LOGO)], .015, logo, white)
plate("Gate_departures", gate, (0, -.18, 0), outline((225, 586), (388, 586), (388, 623), (225, 623)), .04, mat("gate_departures", tex="gate_departures.jpg", rough=.6), gpurple)
plate("Gate_checkin", gate, (0, -.18, 0), outline((226, 697), (365, 697), (418, 750), (358, 799), (226, 797)), .04, mat("gate_checkin", tex="gate_checkin.jpg", rough=.6), gpurple)
plate("Gate_free", gate, (0, -.18, 0), outline((938, 705), (1091, 705), (1091, 801), (938, 801)), .04, mat("gate_free", tex="gate_free.jpg", rough=.6), gpurple)
bpy.data.objects.remove(_seed)


# ---- Phone: the page draws the Medal Recap carousel on its screen ----
def round_rect(w, h, r, n=8):
    return [(sx * (w / 2 - r) + r * math.cos(a), sz * (h / 2 - r) + r * math.sin(a))
            for q, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)))
            for a in ((q + i / n) * math.pi / 2 for i in range(n + 1))]


phone = root("Phone")
case, black = mat("phone_case", "#5b3fd6", rough=.3, metal=.3), mat("black", "#0b0c0f", rough=.25)
plate("Phone_body", phone, (0, -.05, 0), round_rect(1.0, 1.9, .13), .1, black, case)
plate("Phone_screen", phone, (0, -.054, 0), round_rect(.93, 1.83, .1), .003, mat("phone_screen", "#0c0f14", rough=.4), black)
for z, d in ((.45, .2), (.12, .32)):
    cube(f"Phone_button{z}", phone, case, (.505, 0, z), (.02, .035, d), .006)
plate("Phone_camera", phone, (.27, .045, .68), round_rect(.36, .36, .09), .035, case, case)
for x, z in ((.19, .76), (.35, .76), (.27, .61)):
    cyl(f"Phone_lens{x}", phone, black, (x, .085, z), .06, .03, (math.pi / 2, 0, 0), .008)

# ---- Monitor showing the bottle render ----
mon = root("Monitor")
plate("Monitor_body", mon, (0, -.04, .3), round_rect(2.06, 1.2, .05), .07, black, black, metal)
plate("Monitor_screen", mon, (0, -.044, .3), rect(-.98, -.551, .98, .551), .003, mat("monitor_screen", tex="monitor.jpg", rough=.35), black)
cube("Monitor_neck", mon, metal, (0, .08, -.38), (.16, .06, .72), .015)
cube("Monitor_foot", mon, metal, (0, .04, -.74), (.75, .46, .035), .015)

# ---- Computer desk, after Radianto's render (178): the parts land on the desk, then the screen and LED strip switch on ----
desk = root("Desk")
wood = mat("desk_wood", "#c27a35", rough=.55)
shell, edge = mat("desk_shell", "#34373e", rough=.45, metal=.3), mat("desk_edge", "#7c818c", rough=.4, metal=.4)
keys_, off = mat("desk_keys", "#3a3e47", rough=.5), mat("desk_off", "#14161b", rough=.2)
top = plate("Desk_top", desk, (0, 0, 0), round_rect(3.3, 1.8, .16), .15, wood, wood)
top.rotation_euler = (math.radians(-90), 0, 0)
for sx in (-1, 1):
    for sy in (-1, 1):
        cyl(f"Desk_leg{sx}{sy}", desk, black, (sx * 1.4, sy * .66, -.75), .06, 1.2)


def part(name, loc, start):
    """Group that drops onto the desk from frame `start`."""
    g = link(bpy.data.objects.new(name, None), desk)
    for fr, dz in ((0, .8), (start, .8), (start + 16, 0)):
        g.location = (loc[0], loc[1], loc[2] + dz)
        g.keyframe_insert("location", frame=fr)
    animate(g, "Boot", "scale", [(0, (.001,) * 3), (start, (.001,) * 3), (start + 9, (1, 1, 1))])  # never 0: the exporter cannot place children of a parent without size
    return g


def switch_on(ob):
    """Flickers like a lamp, then stays on."""
    animate(ob, "Boot", "scale", [(f, (k, k, k)) for f, k in ((0, 0), (52, 0), (53, 1), (56, 1), (57, 0), (60, 0), (61, 1), (72, 1))])


pad = part("Desk_pad", (-.3, -.33, 0), 2)
cube("Desk_mat", pad, mat("desk_mat", "#5b616c", rough=.9), (0, 0, .008), (2.0, .92, .016), .006)
scr = part("Desk_monitor", (-.45, .3, 0), 8)
plate("Desk_panel", scr, (0, -.03, .82), round_rect(1.62, .95, .03), .06, black, black)
plate("Desk_screen_off", scr, (0, -.033, .82), rect(-.77, -.433, .77, .433), .002, off, off)
switch_on(plate("Desk_screen_on", scr, (0, -.037, .82), rect(-.77, -.433, .77, .433), .002, mat("desk_screen", "#000000", tex="desk_screen.jpg", emit=.8), black))
cube("Desk_neck", scr, black, (0, .05, .24), (.15, .05, .46), .01)
foot = plate("Desk_foot", scr, (0, 0, .016), [(-.42, -.3), (.42, -.3), (.14, .16), (-.14, .16)], .025, shell, black)
foot.rotation_euler = (math.radians(-90), 0, 0)

case_ = part("Desk_case", (1.12, .22, 0), 16)
CW, CD, CH = .62, 1.1, 1.35
for n, at, size in (("right", (CW / 2 - .015, 0, CH / 2), (.03, CD, CH)), ("back", (0, CD / 2 - .015, CH / 2), (CW, .03, CH)), ("top", (0, 0, CH - .015), (CW, CD, .03)),
                    ("bottom", (0, 0, .02), (CW, CD, .04)), ("front", (0, -CD / 2 + .015, CH / 2), (CW, .03, CH))):
    cube(f"Desk_case_{n}", case_, shell, at, size, .005)
for n, at, size in (("a", (-CW / 2, -CD / 2 + .03, CH / 2), (.02, .05, CH)), ("b", (-CW / 2, 0, CH - .04), (.02, CD, .05)),
                    ("board1", (.02, .06, .28), (.5, .85, .05)), ("board2", (.02, .1, .46), (.5, .75, .05)), ("board3", (.02, .16, .64), (.5, .6, .05))):
    cube(f"Desk_case_{n}", case_, edge, at, size, .005)
F = -CD / 2 - .004
switch_on(plate("Desk_glow", case_, (0, F, CH / 2), rect(-CW / 2 + .005, -CH / 2 + .005, CW / 2 - .005, CH / 2 - .005), .002, mat("desk_glow", "#000000", tex="desk_glow.jpg", emit=1), black))
bend = (.044, F - .012, .566)
switch_on(tube("Desk_led_pink", case_, mat("led_pink", "#ff9df2", emit=1.6), [(-.216, F - .012, 1.256), bend], .014, smooth=False))
switch_on(tube("Desk_led_green", case_, mat("led_green", "#a6ffa0", emit=1.6), [bend, (-.062, F - .012, .03)], .014, smooth=False))

kb = part("Desk_keyboard", (-.42, -.45, .016), 26)
cube("Desk_kb_body", kb, black, (0, 0, .03), (1.2, .4, .06), .015)
for row in range(4):
    cube(f"Desk_kb_row{row}", kb, keys_, (0, .132 - row * .088, .064), (1.12, .07, .02), .006)
for col in range(1, 14):  # gaps that split the rows into keys
    cube(f"Desk_kb_gap{col}", kb, black, (-.56 + col * .08, 0, .066), (.012, .36, .024), 0)
mouse = part("Desk_mouse", (.5, -.4, .016), 34)
ball("Desk_mouse_body", mouse, black, (0, 0, .03), (.075, .12, .05))
ball("Desk_mouse_wheel", mouse, edge, (0, -.06, .068), (.01, .025, .012))

bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "blender/objects.blend"))
bpy.ops.export_scene.gltf(filepath=str(ROOT / "public/models/objects.glb"), export_format="GLB", export_apply=True,
                          export_animation_mode="NLA_TRACKS", export_image_format="WEBP", export_image_quality=86, export_yup=True)

# Contact sheet so the models can be checked without opening Blender.
import sys
if "--preview" in sys.argv:
    for i, o in enumerate((box, book, bag, cal, sk, gate, phone, mon, desk)):
        o.location = ((i % 4) * 2.6, 0, -(i // 4) * 2.9)
        if o.animation_data:
            for t in o.animation_data.nla_tracks:
                t.mute = True
        o.rotation_euler = (0, 0, .45)
    cam = link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam")), None, (3.9, -20, -.8))
    cam.rotation_euler = (math.radians(87), 0, 0)
    cam.data.lens = 60
    scene.camera = cam
    sun = link(bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")), None)
    sun.rotation_euler, sun.data.energy = (.7, .3, 0), 3
    scene.world = bpy.data.worlds.new("w")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.8, .78, .74, 1)
    scene.render.resolution_x, scene.render.resolution_y = 1600, 960
    for fr in (0, 45, 90):
        scene.frame_set(fr)
        scene.render.filepath = str(ROOT / f"blender/preview_{fr}.png")
        bpy.ops.render.render(write_still=True)
