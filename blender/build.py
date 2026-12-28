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


def mat(name, color="#ffffff", tex=None, rough=.5, metal=0.0, alpha=1.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = rgb(color)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Alpha"].default_value = alpha
    if alpha < 1:
        m.surface_render_method = "BLENDED"
    if tex:
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(TEX / tex), check_existing=True)
        m.node_tree.links.new(t.outputs["Color"], p.inputs["Base Color"])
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


# ---- Glow Juice carton: a flat dieline that folds shut ----
W, H, D, T = .92, 2.0, .42, .012
box = root("Box")
inner = mat("board", "#fbeee6", rough=.8)
front = mat("box_front", tex="box_front.jpg", rough=.38)
side = mat("box_side", tex="box_side.jpg", rough=.38)
flap = mat("box_flap", "#d8304f", rough=.45)
h = H / 2


def flap_pts(w, d, c=.05):
    return [(0, 0), (w, 0), (w - c, d), (c, d)]


def down(pts):
    return [(x, -z) for x, z in reversed(pts)]


f = plate("Box_front", box, (0, 0, 0), rect(-W / 2, -h, W / 2, h), T, front, inner)
r = plate("Box_right", f, (W / 2, 0, 0), rect(0, -h, D, h), T, side, inner)
b = plate("Box_back", r, (D, 0, 0), rect(0, -h, W, h), T, front, inner)
g = plate("Box_glue", b, (W, 0, 0), [(0, -h), (.12, -h + .08), (.12, h - .08), (0, h)], T, inner, inner)
l = plate("Box_left", f, (-W / 2, 0, 0), rect(-D, -h, 0, h), T, side, inner)
turn(l, "Fold", "Z", -90, 6, 34)
turn(r, "Fold", "Z", 90, 0, 28)
turn(b, "Fold", "Z", 90, 8, 38)
turn(g, "Fold", "Z", 92, 0, 26)
for s, z, up in (("top", h, True), ("bottom", -h, False)):
    k = -1 if up else 1
    shape = (lambda p: p) if up else down
    t0 = 60 if up else 36
    for nm, par, x in (("r", r, 0), ("l", l, -D)):
        fl = plate(f"Box_{s}_dust_{nm}", par, (x, 0, z), shape(flap_pts(D, .3)), T, flap, inner)
        turn(fl, "Fold", "X", 94 * k, t0, t0 + 14)
    lid = plate(f"Box_{s}_lid", f, (-W / 2, 0, z), shape(rect(0, 0, W, D)), T, flap, inner)
    turn(lid, "Fold", "X", 90 * k, t0 + 8, t0 + 24)
    tuck = plate(f"Box_{s}_tuck", lid, (0, 0, D if up else -D), shape(flap_pts(W, .16, .08)), T, flap, inner)
    turn(tuck, "Fold", "X", 88 * k, t0 + 4, t0 + 20)

# ---- Climate Change? book: opens to its real spread ----
W, H, BT = 1.2, 1.7, .16
book = root("Book")
paper = mat("paper", "#f7f2e6", rough=.9)
green = mat("book_green", "#1c7a63", rough=.5)
plate("Book_back", book, (-W / 2, BT / 2, 0), rect(0, -H / 2, W, H / 2), .02, green, green, mat("book_back", tex="book_back.jpg", rough=.4))
cube("Book_spine", book, green, (-W / 2, 0, 0), (.02, BT + .02, H), .006)
cube("Book_pages", book, paper, (-.02, .012, 0), (W - .06, BT - .03, H - .06), 0)
plate("Book_spread", book, (-W / 2 + .01, -BT / 2 + .022, 0), rect(0, -H / 2 + .03, W - .06, H / 2 - .03), .002, mat("page_right", tex="page_right.jpg", rough=.8), paper)
# Hinged mid-spine so the open cover lies behind the pages instead of cutting through them.
cov = plate("Book_cover", book, (-W / 2, 0, 0), rect(0, -H / 2, W, H / 2), .02, mat("book_front", tex="book_front.jpg", rough=.35), green, y0=-BT / 2 - .01)
turn(cov, "Open", "Z", -180, 0, 40)
for i in range(4):
    lf = plate(f"Book_leaf{i}", book, (-W / 2 + .01, -BT / 2 + .012 + i * .002, 0), rect(0, -H / 2 + .03, W - .06, H / 2 - .03), .001, paper, paper,
               mat("page_left", tex="page_left.jpg", rough=.8) if i == 3 else None)
    turn(lf, "Open", "Z", -174 + i * 2, 8 + i * 7, 46 + i * 7)
animate(book, "Open", "location", [(0, (0, 0, 0)), (44, (W / 2, 0, 0))])

# ---- The Box That Becomes a Bag ----
bag = root("Bag")
pink, purple = mat("bag_pink", "#e8559a", rough=.4), mat("bag_purple", "#6a2fb0", rough=.3)
cube("Bag_body", bag, pink, (0, 0, -.35), (1.35, .5, 1.05), .05)
cube("Bag_lid", bag, mat("bag_lid", "#f283b5", rough=.4), (0, 0, .13), (1.41, .56, .3), .05)
for s in (-1, 1):
    ball(f"Bag_bow{s}", bag, purple, (s * .24, -.33, .05), (.25, .08, .15), (0, s * -.35, 0))
    cube(f"Bag_tail{s}", bag, purple, (s * .13, -.3, -.22), (.12, .03, .42), .012, (0, s * -.3, 0))
    cyl(f"Bag_ring{s}", bag, mat("gold", "#eab03a", rough=.3, metal=.45), (s * .72, 0, .1), .07, .05, (0, math.pi / 2, 0), .01)
ball("Bag_knot", bag, purple, (0, -.36, .05), (.09, .08, .1))
tube("Bag_strap", bag, purple, [(-.74, 0, .1), (-.86, 0, .6), (-.6, 0, 1.3), (0, 0, 1.55), (.6, 0, 1.3), (.86, 0, .6), (.74, 0, .1)], .035)

# ---- Medal ----
medal = root("Medal")
gold = mat("gold")
FLAT = (math.pi / 2, 0, 0)
cyl("Medal_disc", medal, gold, (0, 0, -.4), .58, .09, FLAT, .02, 96)
bpy.ops.mesh.primitive_torus_add(major_radius=.53, minor_radius=.045, major_segments=96, minor_segments=16)
finish(bpy.context.object, "Medal_rim", medal, gold, (0, 0, -.4), FLAT)
star = [((.34 if i % 2 == 0 else .145) * math.sin(-i * math.pi / 5), (.34 if i % 2 == 0 else .145) * math.cos(i * math.pi / 5)) for i in range(10)]
plate("Medal_star", medal, (0, -.09, -.4), star, .1, *[mat("gold_light", "#fff0b8", rough=.3, metal=.6)] * 2)
bpy.ops.mesh.primitive_torus_add(major_radius=.1, minor_radius=.025)
finish(bpy.context.object, "Medal_loop", medal, gold, (0, 0, .24), FLAT)
orange = mat("ribbon_orange", "#f0762b", rough=.75)
for s, m in ((-1, orange), (1, purple)):
    for j, (o, c) in enumerate(((0, m), (.1, paper), (.15, m))):
        w = (.1, .05, .1)[j]
        plate(f"Medal_ribbon{s}{j}", medal, (0, .02 * s, .22), [(s * .0 + (o - .125), 0), (o - .125 + w, 0), (o - .125 + w + s * .5, 1.0), (o - .125 + s * .5, 1.0)], .015, c, c)

# ---- Bottle on its podium ----
bottle = root("Bottle")
glass = mat("glass", "#3f9a2c", rough=.06)
lathe("Bottle_glass", bottle, glass, [(0, -.8), (.24, -.8), (.27, -.77), (.27, .05), (.25, .16), (.13, .42), (.1, .52), (.1, .78), (.12, .79), (.12, .83), (.1, .84)])
lathe("Bottle_label", bottle, mat("label", tex="label.jpg", rough=.6), [(.274, -.58), (.274, -.06)])
cyl("Bottle_cap", bottle, mat("cap", "#efe4b0", rough=.35), (0, 0, .92), .115, .17, bevel=.02)
mint = mat("mint", "#a9e6a8", rough=.55)
cyl("Bottle_podium", bottle, mint, (0, 0, -.88), .56, .14, bevel=.03, verts=96)
cyl("Bottle_base", bottle, mint, (0, 0, -1.03), .72, .16, bevel=.03, verts=96)

# ---- Chair ----
chair = root("Chair")
wood, metal = mat("wood", "#c98a3c", rough=.45), mat("steel", "#33383a", rough=.35, metal=.8)
cube("Chair_seat", chair, wood, (0, 0, 0), (.95, .9, .07), .03)
cube("Chair_back", chair, wood, (0, .5, .82), (.92, .06, .42), .028, (-.14, 0, 0))
for s in (-1, 1):
    tube(f"Chair_rail{s}", chair, metal, [(s * .4, .46, -1), (s * .4, .4, -.03), (s * .4, .43, .4), (s * .4, .55, 1.0)], .035, False)
    tube(f"Chair_leg{s}", chair, metal, [(s * .4, -.44, -1), (s * .4, -.38, -.05), (s * .4, .4, -.05)], .035, False)
    cube(f"Chair_brace{s}", chair, metal, (s * .4, 0, -.55), (.04, .84, .04), .01)

# ---- Calendar: January flips away to reveal November ----
W, H = 1.0, 2.0
cal = root("Calendar")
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

bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "blender/objects.blend"))
bpy.ops.export_scene.gltf(filepath=str(ROOT / "public/models/objects.glb"), export_format="GLB", export_apply=True,
                          export_animation_mode="NLA_TRACKS", export_image_format="AUTO", export_yup=True)

# Contact sheet so the models can be checked without opening Blender.
import sys
if "--preview" in sys.argv:
    for i, o in enumerate((box, book, bag, medal, bottle, chair, cal, sk)):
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
