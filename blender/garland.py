import bpy as b, math, random, os, sys
from math import sin, cos, pi, sqrt, atan2
from mathutils import Vector
from functools import lru_cache

R = random.Random(63)
U = R.uniform
b.ops.wm.read_factory_settings(use_empty=True)
S = b.context.scene
S.render.engine = "CYCLES"
p = b.context.preferences.addons["cycles"].preferences
p.compute_device_type = "OPTIX"
p.get_devices()
for d in p.devices:
    d.use = d.type == "OPTIX"
    print(d.name, d.use)
S.cycles.device = "GPU"
S.cycles.samples = 12
S.cycles.use_denoising = True
S.cycles.max_bounces = 4
S.cycles.diffuse_bounces = 2
S.cycles.glossy_bounces = 2
S.render.film_transparent = True
S.render.resolution_x = 1600
S.render.resolution_y = 900
S.render.resolution_percentage = 100
S.render.fps = 24
S.frame_end = 576
S.render.use_persistent_data = True
S.world = b.data.worlds.new("Winter skylight")
S.world.use_nodes = True
S.world.node_tree.nodes.get("Background").inputs[0].default_value = (
    0.083,
    0.136,
    0.328,
    1,
)
S.world.node_tree.nodes.get("Background").inputs[1].default_value = 0.32
S.view_settings.view_transform = "AgX"
S.view_settings.look = "AgX - Medium High Contrast"
S.render.image_settings.file_format = "PNG"
S.render.image_settings.color_mode = "RGBA"
D = os.getcwd() + "/"
os.makedirs("frames", exist_ok=True)


def obj(name, data=None, par=None, pos=(0, 0, 0)):
    o = b.data.objects.new(name, data)
    S.collection.objects.link(o)
    o.parent = par
    o.location = pos
    return o


def group(name, pos=(0, 0, 0), par=None):
    return obj(name, None, par, pos)


def rgb(c):
    return tuple((v / 255.0) ** 2.2 for v in bytes.fromhex(c))


@lru_cache(None)
def mat(c):
    m = b.data.materials.new(c)
    m.use_nodes = True
    n = m.node_tree.nodes.get("Principled BSDF")
    col, _, gl = c.partition(":")
    v = rgb(col)
    n.inputs["Base Color"].default_value = (*v, 1)
    n.inputs["Roughness"].default_value = 0.72 if c == ice else 0.34
    if col in ["eaa33a", "dd213f", "efab32"]:
        n.inputs["Metallic"].default_value = 0.48
    if gl:
        n.inputs["Emission Color"].default_value = (*v, 1)
        n.inputs["Emission Strength"].default_value = float(gl)
    return m


def mesh(name, verts, faces):
    m = b.data.meshes.new(name)
    m.from_pydata(verts, [], faces)
    m.update()
    return m


def put(m, g, q, c, scale=(1, 1, 1)):
    o = obj(c, m, g, q)
    o.scale = scale
    if not m.materials:
        m.materials.append(mat(c))
    o.material_slots[0].link = "OBJECT"
    o.material_slots[0].material = mat(c)
    return o


@lru_cache(None)
def shape(typ, n=20, a=1):
    if typ == "ball":
        b.ops.mesh.primitive_uv_sphere_add(segments=n, ring_count=n // 2, radius=1)
    if typ == "box":
        b.ops.mesh.primitive_cube_add(size=2)
    if typ == "cone":
        b.ops.mesh.primitive_cone_add(vertices=n, radius1=1, radius2=a, depth=2)
    o = b.context.object
    m = o.data
    if typ != "box":
        for f in m.polygons:
            f.use_smooth = len(f.vertices) <= 4
    b.data.objects.remove(o, do_unlink=True)
    return m


def ball(g, q, r, c, n=20):
    return put(
        shape("ball", n), g, q, c, (r,) * 3 if isinstance(r, (int, float)) else r
    )


def box(g, q, r, c, be=0):
    o = put(shape("box"), g, q, c, [v / 2 for v in r])
    if be:
        k = o.modifiers.new("Round", "BEVEL")
        k.width = be
        k.segments = 3
    return o


def cone(g, q, h, r, a, c, n=24):
    return put(shape("cone", n, round(a / r, 3)), g, q, c, (r, r, h * 0.5))


def rod(g, a, z, r, c, k=None):
    u, v = Vector(a), Vector(z)
    o = cone(g, (u + v) * 0.5, (v - u).length, r, k if k != None else r, c, 14)
    o.rotation_euler = (v - u).to_track_quat("Z", "Y").to_euler()
    return o


def line(g, ps, r, c):
    m = b.data.curves.new("Ribbon", "CURVE")
    m.dimensions = "3D"
    m.bevel_depth = r
    m.bevel_resolution = 2
    m.resolution_u = 5
    sp = m.splines.new("BEZIER")
    sp.bezier_points.add(len(ps) - 1)
    for p, v in zip(sp.bezier_points, ps):
        p.co = v
        p.handle_left_type = p.handle_right_type = "AUTO"
    return put(m, g, (0, 0, 0), c)


def lamp(g, q, c, w, r, typ="POINT"):
    l = b.data.lights.new("Light", typ)
    l.energy = w
    l.color = rgb(c)
    if typ == "POINT":
        l.shadow_soft_size = r
    if typ == "AREA":
        l.shape = "DISK"
        l.size = r
    return obj("Light", l, g, q)


def key(o, path, f):
    o.keyframe_insert(data_path=path, frame=f)


ice = "edf8ff"
pine = "066056"
ink = "17152b"
red = "cd1231"
br = "69332a"
gold = "eaa33a"
sun = "ffb54d:7"
white = "ffedbd:6"
colors = ["ff1234:8", "00ffab:6", "429fff:9", "ffb319:8"]
import colorsys

S.render.resolution_y = 94
S.render.fps = 12
S.frame_end = 120
S.cycles.samples = 16
S.cycles.max_bounces = 6
S.cycles.transmission_bounces = 4
S.cycles.use_denoising = True
cam = obj("Garland", b.data.cameras.new("Glass"), None, (0, -30, 0))
cam.rotation_euler.x = pi * 0.5
cam.data.type = "ORTHO"
cam.data.ortho_scale = 32
S.camera = cam
for x in [-13, -5, 4, 13]:
    a = lamp(None, (x, -3, 3), "c3dcff", 95, 4, "AREA")
    a.rotation_euler.x = 0.87
    a = lamp(None, (x, 2, -1), "ffcd81", 34, 3, "AREA")
    a.rotation_euler.x = -2


def wire(x):
    u = ((x + 16) / 8) % 1
    return 0.93 - 2.34 * u * (1 - u)


lead = "143125"
bronze = "a87e4c"
mat(lead).node_tree.nodes.get("Principled BSDF").inputs[
    "Roughness"
].default_value = 0.28
mat(bronze).node_tree.nodes.get("Principled BSDF").inputs[
    "Metallic"
].default_value = 0.73
for z in [0, pi]:
    for j in range(4):
        pts = []
        for i in range(125):
            x = -16 + j * 8 + i * 8 / 124
            pts.append((x, 0.025 * sin(x * 10 + z), wire(x) + 0.024 * cos(x * 10 + z)))
        line(None, pts, 0.025, lead)
for x in [-16, -8, 0, 8, 16]:
    for side in (-1, 1):
        for j in range(17):
            y = U(-0.19, 0.13)
            l = U(0.12, 0.49)
            z = 0.94 - 0.14 * j / 17
            a = x + side * 0.026 * j
            rod(
                None,
                (a, y, z),
                (a + side * l, y + U(-0.18, 0.18), z - U(0.08, 0.38)),
                0.036,
                R.choice(["115435", "0d7448", "0d3d2c"]),
                0.003,
            )
    for k in range(3):
        ball(None, (x + 0.12 * (k - 1), -0.22, 0.76 - 0.095 * (k % 2)), 0.084, "b21127")
data = []
for i in range(32):
    x = -15.5 + i
    z = wire(x)
    g = group("Brass socket %02d" % i, (x, 0, z))
    k = U(0.88, 1.14)
    g.scale = (k, k, k)
    cone(g, (0, 0, -0.076), 0.18, 0.098, 0.064, lead)
    for j in range(3):
        cone(g, (0, 0, -0.131 - j * 0.035), 0.023, 0.098, 0.098, bronze)
    o = ball(g, (0, 0, -0.375), (0.156, 0.156, 0.224), "edd3aa", 32)
    m = mat("edd3aa").copy()
    m.name = "Hand-blown glass"
    o.material_slots[0].material = m
    n = m.node_tree.nodes.get("Principled BSDF")
    for name, value in [
        ("Roughness", 0.15),
        ("IOR", 1.45),
        ("Transmission Weight", 0.72),
        ("Coat Weight", 0.63),
        ("Coat Roughness", 0.11),
        ("Emission Strength", 0.77),
    ]:
        n.inputs[name].default_value = value
    core = ball(g, (0, 0, -0.383), (0.043, 0.043, 0.099), "ffdda9:8")
    fm = mat("ffdda9:8").copy()
    core.material_slots[0].material = fm
    filament = fm.node_tree.nodes.get("Principled BSDF")
    line(
        g,
        [
            (-0.037, -0.056, -0.247),
            (-0.036, -0.064, -0.431),
            (0, -0.064, -0.369),
            (0.038, -0.064, -0.431),
            (0.039, -0.055, -0.247),
        ],
        0.009,
        "fff3b1:12",
    )
    l = lamp(g, (0, -0.173, -0.296), "ffaa44", 1.64, 0.108)
    data.append((g, n, filament, l, U(-0.086, 0.086), U(0.75, 1.1)))


def motion(f):
    phase = 2 * pi * f / 120
    for i, (g, n, m, l, r, k) in enumerate(data):
        g.rotation_euler.y = (
            r + 0.124 * sin(phase * 2 + i * 0.33) + 0.037 * sin(phase * 3 + 0.73 * i)
        )
        g.rotation_euler.x = 0.098 * cos(phase * 2 + i * 0.61)
        h = (f / 120 - i * 0.077 + 0.038 * sin(phase + i * 0.29)) % 1
        c = colorsys.hsv_to_rgb(h, 0.986, 1)
        bright = k * (0.77 + 0.22 * sin(phase * 3 - i * 0.78))
        n.inputs["Base Color"].default_value = (*c, 1)
        n.inputs["Emission Color"].default_value = (*c, 1)
        n.inputs["Emission Strength"].default_value = bright * 0.52
        m.inputs["Emission Color"].default_value = (*(v * 0.96 + 0.04 for v in c), 1)
        m.inputs["Emission Strength"].default_value = bright * 5.2
        l.data.color = c
        l.data.energy = bright * 1.27


def render(f):
    motion(f)
    S.render.filepath = D + "frames/bulb%03d.png" % f
    b.ops.render.render(write_still=True)


if "test" in sys.argv:
    render(0)
else:
    for f in range(120):
        render(f)
    for f in range(0, 121, 3):
        motion(f)
        for g, n, m, l, r, k in data:
            key(g, "rotation_euler", f + 1)
            key(l.data, "energy", f + 1)
            key(l.data, "color", f + 1)
            for handle in [
                n.inputs["Base Color"],
                n.inputs["Emission Color"],
                n.inputs["Emission Strength"],
                m.inputs["Emission Color"],
                m.inputs["Emission Strength"],
            ]:
                key(handle, "default_value", f + 1)
    S.frame_set(1)
    S.render.filepath = "//strand/"
    b.ops.wm.save_as_mainfile(filepath=D + "Winter Garland.blend")
