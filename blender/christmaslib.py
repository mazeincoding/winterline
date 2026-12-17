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
S.world.node_tree.nodes.get("Background").inputs[1].default_value = 0.226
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
ct = 0.9781476
st = 0.20791169
cam = obj(
    "Valley camera",
    b.data.cameras.new("Orthographic"),
    None,
    (0, -60 * ct, 6.8 + 60 * st),
)
cam.rotation_euler.x = math.radians(78)
cam.data.type = "ORTHO"
cam.data.ortho_scale = 32
S.camera = cam


def aim(o, t):
    o.rotation_euler = (Vector(t) - o.location).to_track_quat("-Z", "Y").to_euler()


L = lamp(None, (-15, 8, 3.8), "ffaf82", 0.68, 0, "SUN")
aim(L, (0, 0, 0))
L.data.angle = 0.082
L = lamp(None, (-6, -18, 14), "859fff", 226, 15, "AREA")
aim(L, (0, 0, 1))
L = lamp(None, (13, -13, 7), "ffb788", 49, 6, "AREA")
aim(L, (11, -5, 2))
base = group("01  Starlight Valley")


def star(g, x, y, z, r, c):
    vs = [(x, y - 0.16 * r, z), (x, y + 0.16 * r, z)] + [
        (
            x + sin(i * pi / 5) * r * (0.45 if i % 2 else 1),
            y,
            z + cos(i * pi / 5) * r * (0.45 if i % 2 else 1),
        )
        for i in range(10)
    ]
    put(
        mesh(
            "Star",
            vs,
            [(j, 2 + i, 2 + (i + 1) % 10) for j in (0, 1) for i in range(10)],
        ),
        g,
        (0, 0, 0),
        c,
    )


def fir(g, x, y, z, h, party=False):
    t = group("White spruce", (x, y, z), g)
    t.scale = (h,) * 3
    cone(t, (0, 0, 0.2), 0.4, 0.046, 0.024, br)
    for j in range(6):
        r = 0.29 - j * 0.038
        bottom = 0.115 + j * 0.136
        for k in range(1 if party else 2):
            vs = []
            fs = []
            n = 60
            for l, (rr, zz) in enumerate(
                [
                    (0, 0.02),
                    (0.9, -0.002),
                    (1, 0.013),
                    (0.76, 0.077),
                    (0.4, 0.166),
                    (0.04, 0.26),
                ]
            ):
                for i in range(n):
                    a = i * pi * 2 / n
                    w = sin(10 * a + j) + 0.45 * sin(5 * a + 2 * j)
                    v = r * rr * (1 + 0.055 * w) * (0.97 if k else 1)
                    vs.append(
                        (
                            v * sin(a),
                            v * cos(a),
                            bottom
                            + zz
                            + 0.035 * k
                            + 0.014 * w * rr
                            - 0.006 * k * sin(20 * a),
                        )
                    )
                    if l:
                        u = l * n + i
                        v = l * n + (i + 1) % n
                        fs.append((u - n, v - n, v, u))
            m = mesh("Snow laden bough", vs, fs)
            for f in m.polygons:
                f.use_smooth = True
            put(m, t, (0, 0, 0), ice if k else ("048449" if party else "0e3946"))
        if party:
            for i in range(23):
                a = 2 * pi * i / 23 + j * 0.36
                u = Vector((sin(a), cos(a), 0))
                p = u * (r * 0.54) + Vector((0, 0, bottom + 0.096))
                end = u * (r * 1.013) + Vector(
                    (0, 0, bottom + 0.004 + 0.016 * sin(i * 1.9))
                )
                branch = ball(
                    t,
                    (p + end) / 2,
                    (0.023, 0.022, (p - end).length * 0.576),
                    ["07613b", "0e8750", "078757", "057247"][i % 4],
                    12,
                )
                branch.rotation_euler = (end - p).to_track_quat("Z", "Y").to_euler()
            ps = []
            for i in range(49):
                a = pi * 2 * i / 48
                zz = bottom + 0.024 * cos(5 * a + j) + 0.019
                rr = r * 1.074
                q = (rr * sin(a), rr * cos(a), zz)
                ps.append(q)
                if i % 2 == 0 and i < 48:
                    c = colors[(i // 2 + j) % 4]
                    ball(t, q, 0.0105, c, 12)
                    if i % 6 == 0:
                        lamp(t, q, c[:6], 12, 0.16)
                if i % 4 == 1:
                    ball(
                        t,
                        (q[0], q[1], zz - 0.026),
                        0.021 if j < 4 else 0.014,
                        R.choice(["dd213f", "efab32", "21a5ca"]),
                        16,
                    )
            line(t, ps, 0.002, gold)
    if party:
        star(t, 0, 0, 1.08, 0.067, white)
        lamp(t, (0, -0.04, 1.08), "ffb638", 54, 0.3)
    return t


def hill(x, y, z, rx, ry, h):
    ball(base, (x, y, z - h), (rx, ry, h), ice, 56)


def house(x, y, z, k, rot):
    g = group("Chalet", (x, y, z), base)
    g.scale = (k,) * 3
    g.rotation_euler.z = rot
    box(
        g,
        (0, 0, 0.72),
        (2.18, 1.78, 1.8),
        R.choice(["8c3235", "85422f", "a65732", "5c3947"]),
        0.045,
    )
    for j in range(7):
        box(g, (0, -0.91, 0.12 + 0.213 * j), (2.22, 0.07, 0.034), br)
    for side in (-1, 1):
        for j in range(2):
            o = box(
                g,
                (side * 0.65, 0, 2.06 + j * 0.12),
                (1.85, 2.4, 0.23),
                ice if j else "472238",
                0.115,
            )
            o.rotation_euler.y = side * 0.73
        line(g, [(side * 0.64, -1.23, 1.54), (side * 0.64, -1.24, 2.15)], 0.06, br)
        for j in range(7):
            ball(g, (side * 0.195 * j, -1.22, 2.52 - 0.175 * j), 0.045, sun, 12)
        for a in range(3):
            for j in range(2):
                box(
                    g,
                    (side * 0.69 + (j - 0.5) * 0.165, -0.951, 0.65 + a * 0.19),
                    (0.135, 0.06, 0.153),
                    sun,
                )
        box(g, (side * 0.69, -1, 0.49), (0.51, 0.21, 0.08), ice, 0.16)
        for j in range(2):
            box(g, (1.1, (j - 0.5) * 0.68, 0.88), (0.08, 0.38, 0.55), sun)
        lamp(g, (side * 0.67, -1.16, 0.85), "ff932f", 12, 0.45)
    box(g, (0, -0.97, 0.58), (0.53, 0.13, 1.15), "214042", 0.09)
    for j in range(9):
        box(g, (0, -0.91, 1.63 + j * 0.104), (2.13 - 0.23 * j, 0.11, 0.11), br)
    ball(g, (0, -1.01, 1.96), (0.22, 0.04, 0.22), sun)
    box(g, (0.71, 0.4, 2.36), (0.34, 0.36, 1.2), br, 0.08)
    box(g, (0.71, 0.4, 2.99), (0.42, 0.42, 0.15), ice, 0.22)
    lamp(g, (0, -1.6, 0.38), "ff8a30", 24, 0.6)


def gifts(x, y):
    for i in range(5):
        k = U(0.48, 0.91)
        g = group("Wrapped gift", (x + i * 0.68, y + U(-0.5, 0.4), 0.04), base)
        g.rotation_euler.z = U(-0.32, 0.32)
        c = R.choice([red, "057d94", "006a49", "a52350"])
        box(g, (0, 0, k * 0.5), (k, k, k), c, 0.09)
        box(g, (0, 0, k * 0.9), (k * 1.09, k * 1.09, 0.18 * k), c, 0.07)
        for j in range(2):
            box(
                g, (0, 0, k * 0.5), (0.12, k * 1.1, k * 1.02), gold, 0.03
            ).rotation_euler.z = pi / 2 * j
            a = 1 - 2 * j
            line(
                g,
                [
                    (0, 0, k),
                    (a * 0.22, 0.02, k + 0.16),
                    (a * 0.24, 0, k + 0.04),
                    (0, 0, k),
                ],
                0.038,
                gold,
            )


def snowman(x, y, k):
    g = group("Snow friend", (x, y, 0.03), base)
    g.scale = (k,) * 3
    g.rotation_euler.z = -0.29 if x > 0 else 0.38
    for z, r in [(0.74, 0.87), (1.72, 0.69), (2.65, 0.62)]:
        ball(g, (0, 0, z), r, ice, 40)
    for i in [-1, 1]:
        ball(g, (i * 0.22, -0.564, 2.73), (0.073, 0.051, 0.095), ink)
        ball(g, (i * 0.22 - 0.018, -0.61, 2.76), 0.018, white)
        ball(g, (i * 0.357, -0.49, 2.57), (0.108, 0.047, 0.061), "ff7582")
        a = (i * 0.52, 0, 1.75)
        e = (i * 1.14, -0.12, 2.15)
        rod(g, a, e, 0.063, br, 0.044)
        for j in [-1, 0, 1]:
            rod(g, e, (i * (1.3 + 0.14 * j), -0.14, 2.39 - 0.11 * j), 0.038, br, 0.019)
    for j in range(-3, 4):
        ball(g, (j * 0.077, -0.57, 2.397 + 0.011 * j * j), 0.028, ink, 12)
    rod(g, (0, -0.55, 2.6), (0.07, -1.04, 2.55), 0.108, "ff7813", 0.012)
    for i in range(3):
        ball(g, (0, -0.68, 1.32 + i * 0.265), 0.079, ink)
    ball(g, (0, 0, 2.17), (0.69, 0.69, 0.16), red)
    box(g, (0.31, -0.64, 1.82), (0.24, 0.14, 0.76), red, 0.25).rotation_euler.y = -0.2
    for j in range(2):
        box(g, (0.36, -0.72, 1.54 + j * 0.1), (0.24, 0.035, 0.038), gold)
    h = group("Bobble hat", (0, 0, 3.04), g)
    h.rotation_euler.y = 0.15
    cone(h, (0, 0, 0.29), 0.72, 0.57, 0.17, red)
    ball(h, (0, 0, 0.66), 0.189, ice)
    for i in range(22):
        ball(
            h,
            (0.50 * sin(i * 0.286), 0.50 * cos(i * 0.286), 0.015),
            (0.116, 0.116, 0.135),
            ice,
            12,
        )
    star(h, 0, -0.44, 0.28, 0.112, white)


def chaletlights(x, y, h):
    rod(base, (x, y, -0.15), (x, y, h), 0.055, ink)
    cone(base, (x, y, h), 0.43, 0.14, 0.19, sun, 6)
    cone(base, (x, y, h + 0.31), 0.25, 0.28, 0.02, ink, 6)
    cone(base, (x, y, h + 0.37), 0.19, 0.25, 0.02, ice, 6)
    lamp(base, (x, y - 0.2, h), "ffaf59", 92, 0.35)


def bunting(x, y, z, length, drop, pal):
    ps = []
    for j in range(21):
        u = j / 20
        v = z - drop * (1 - (2 * u - 1) ** 2)
        ps.append((x + length * u, y, v))
        ball(base, (x + length * u, y, v - 0.05), 0.072, pal[j % len(pal)], 12)
    line(base, ps, 0.022, br)


def stall(x, y, rot, canopy):
    g = group("Spice stall", (x, y, 0.17), base)
    g.rotation_euler.z = rot
    box(g, (0, 0, 0.59), (2.62, 1.43, 1.24), "813035", 0.04)
    for k in (-1, 1):
        rod(g, (k * 1.17, -0.55, 1), (k * 1.17, -0.55, 2.26), 0.072, gold)
    for j in range(12):
        u = (j - 5.5) * 0.24
        c = canopy if j % 2 else ice
        for k in (-1, 1):
            box(g, (u, 0.58 * k, 2.52), (0.245, 1.36, 0.1), c).rotation_euler.x = (
                -k * 0.48
            )
        ball(g, (u, -1.15, 2.20), (0.121, 0.07, 0.155), c, 12)
        ball(g, (u, -0.85, 2.02), 0.044, sun, 10)
        ball(g, (u * 0.82, -0.4, 1.31), 0.128, [gold, red, "097751"][j % 3], 12)
    box(g, (0, -0.55, 1.19), (2.78, 0.57, 0.10), gold)
    star(g, 0, -0.76, 0.66, 0.42, gold)
    lamp(g, (0, -1.24, 1.72), "ff9c3e", 41, 0.43)


def wash(x, y, z, c, power, r):
    lamp(base, (x, y, z), c, power, r)


def cane(x, y, h, side):
    g = group("Peppermint arch", (x, y, 0.04), base)
    g.scale = (h / 4,) * 3
    pts = [(0, 0, i * 0.16) for i in range(21)]
    for i in range(1, 17):
        a = i * pi / 16
        pts.append((side * 0.691 * (1 - cos(a)), 0, 3.2 + 0.691 * sin(a)))
    pts.extend([(side * 1.382, 0, 3.04), (side * 1.382, 0, 2.88)])
    for j, (a, b1) in enumerate(zip(pts, pts[1:])):
        rod(g, a, b1, 0.168, "ed1536" if j % 4 < 2 else ice)
        if j > 18:
            ball(g, a, 0.166, "ed1536" if j % 4 < 2 else ice, 12)
    ball(g, (side * 1.382, 0, 2.61), 0.206, sun)
    lamp(g, (side * 1.382, -0.08, 2.49), "ffaf46", 49, 0.4)


def sled(x, y):
    g = group("Parcel sleigh", (x, y, 0.055), base)
    g.rotation_euler.z = 0.22
    for k in (-1, 1):
        line(
            g,
            [
                (-1.35, k * 0.5, 0.06),
                (0.95, k * 0.5, 0.06),
                (1.6, k * 0.5, 0.35),
                (1.42, k * 0.5, 0.55),
            ],
            0.056,
            gold,
        )
        for u in (-0.81, 0.78):
            rod(g, (u, k * 0.5, 0.06), (u, k * 0.5, 0.52), 0.06, br)
    box(g, (0, 0, 0.54), (2.62, 1.13, 0.23), red, 0.15)
    box(g, (-1.19, 0, 1.04), (0.24, 1.12, 1.22), red, 0.23)
    gifts(x - 1, y - 0.16)
