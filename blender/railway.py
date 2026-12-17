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


def turret(x, y, h, r, idx):
    g = group("Lantern Court", (x, y, 0), base)
    c = ["ac3935", "e7a65a", "b24937", "bc4842"][idx % 4]
    roof = ["dc1634", "05816f", "db1d34", "284874"][idx % 4]
    cone(g, (0, 0, h * 0.5), h, r, r * 0.9, c, 16)
    for j in range(3):
        z = h - 0.28 - j * 1.25
        cone(g, (0, 0, z), 0.113, r * 1.085, r * 1.07, gold, 16)
        cone(g, (0, 0, z + 0.086), 0.064, r * 1.1, r * 1.1, ice, 16)
        for k in range(7):
            a = (k - 3) * pi / 7.6
            q = group(
                "Arched window", (r * 0.948 * sin(a), -r * 0.948 * cos(a), z - 0.577), g
            )
            q.rotation_euler.z = a
            box(q, (0, 0, 0), (0.195 * r, 0.117, 0.55), sun, 0.18)
            ball(q, (0, 0, 0.25), (0.098 * r, 0.067, 0.154), white, 12)
            rod(q, (0, -0.076, -0.26), (0, -0.076, 0.25), 0.014, br)
            ball(q, (0, -0.066, 0.52), 0.052, white, 10)
    for j in range(12):
        a = j * pi / 6
        rod(
            g,
            (r * 0.949 * sin(a), -r * 0.949 * cos(a), 0.25),
            (r * 0.95 * sin(a), -r * 0.95 * cos(a), h),
            0.047,
            gold,
        )
    cone(g, (0, 0, h), 0.34, r * 1.13, r * 0.78, gold, 24)
    if idx % 3 == 0:
        cone(g, (0, 0, h + 1.54 * r), 3 * r, r * 1.18, 0.025, roof, 16)
        for j in range(4):
            cone(
                g,
                (0, 0, h + r * (j * 0.56 + 0.24)),
                0.096,
                r * (1.15 - 0.218 * j),
                r * (1.12 - 0.218 * j),
                gold,
            )
        z = h + 3 * r
    else:
        z = h + 2.35 * r
        prof = [
            (0, 0.78),
            (0.3, 1.04),
            (0.58, 1.12),
            (0.84, 1.08),
            (1.15, 0.88),
            (1.53, 0.47),
            (1.72, 0.27),
            (2.09, 0.075),
            (2.35, 0.04),
        ]
        for i in range(len(prof) - 1):
            (l, u), (t, v) = prof[i : i + 2]
            cone(g, (0, 0, h + r * (t + l) / 2), (t - l) * r, u * r, v * r, roof, 32)
        for j in range(14):
            a = j * pi / 7
            line(
                g,
                [
                    (r * v * sin(a + l * 0.49), -r * v * cos(a + l * 0.49), h + r * l)
                    for l, v in prof
                ],
                0.034,
                gold,
            )
    ball(g, (0, 0, z), 0.118, gold)
    star(g, 0, 0, z + 0.235, 0.191, white)
    lamp(g, (0, -r * 1.6, h - 0.95), "ff7a28", 65, 0.65)


def shard(x, y, h, r, ang):
    g = group("Crystal", (x, y, -0.55), base)
    g.rotation_euler.y = ang
    g.rotation_euler.z = U(-0.2, 0.2)
    vs = []
    fs = []
    for z, w in [(0, 1.2), (0.84, 0.81), (1, 0.008)]:
        for i in range(6):
            a = i * pi / 3
            vs.append((sin(a) * w * r, cos(a) * w * r, h * z))
    for j in (0, 6):
        for i in range(6):
            k = (i + 1) % 6
            fs.append((j + i, j + i + 6, j + k + 6, j + k))
    m = mesh("Glacial prism", vs, fs)
    for color in [
        "155084",
        "188998",
        "54d0de",
        "2468a1",
        "4279bc",
        "174376",
        "a6fffa:0.6",
        "59ecff:0.6",
        "b5e9ff:0.65",
    ]:
        m.materials.append(mat(color))
    for i, f in enumerate(m.polygons):
        f.material_index = (i + int(x * 5)) % 6 if i < 6 else 6 + i % 3
    obj("Ice", m, g)
    for i in (2, 3, 4):
        line(g, [vs[i], vs[i + 6], vs[i + 12]], 0.014, "75ffff:1.55")


base.name = "01 Distant peaks and the railway"
far = base
for i in range(27):
    x = i * 3.35 - 18
    y = 20 + U(-1, 1)
    h = U(1.7, 3.8)
    vs = []
    fs = []
    n = 24
    skew = U(-1.3, 1.3)
    rough = [U(0.68, 1.35) for _ in range(n)]
    for j, (r, ht) in enumerate(
        [(5, -2), (3.1, -0.4), (1.6, 0.47), (0.85, 0.76), (0.001, 1)]
    ):
        for k in range(n):
            a = 2 * pi * k / n
            rad = r * rough[k]
            vs.append(
                (
                    x + skew * ht + rad * cos(a),
                    y + rad * sin(a),
                    h * ht + U(-0.19, 0.19) * r * 0.61,
                )
            )
            if j:
                u = j * n + k
                v = j * n + (k + 1) % n
                fs.extend([(u - n, v - n, u), (v - n, v, u)])
    m = mesh("Alpine ridge", vs, fs)
    for c in ["345386", "48679a", "7795be", "aac8e1"]:
        m.materials.append(mat(c))
    for f in m.polygons:
        f.material_index = (
            R.choice([0, 1])
            if f.index < 2 * n * 2 + R.randint(-3, 4)
            else R.choice([1, 2, 2, 3, 3])
        )
    obj("Ridge", m, base)
for j in range(2):
    for i in range(107):
        x = U(-18, 66)
        y = 14 + j * 2
        h = U(1.1, 2.7)
        z = U(-0.7, 0.05)
        for k in range(3):
            cone(
                base,
                (x, y, z + h * (0.25 + 0.23 * k)),
                h * 0.53,
                h * (0.22 - 0.045 * k),
                0,
                ["123655", "194567"][j],
                9,
            )
            cone(
                base,
                (x, y, z + h * (0.31 + 0.23 * k)),
                h * 0.48,
                h * (0.19 - 0.045 * k),
                0,
                "5a7fa2",
                9,
            )
R.seed(233)
hill(24, 17, 0.32, 70, 8, 2.4)
# Viaduct
box(base, (24, 10, 1.49), (85, 1.2, 0.36), "3c405d", 0.06)
box(base, (24, 10, 1.68), (85, 1.18, 0.09), ice)
for i in range(-7, 26):
    x = 2.65 * i
    box(base, (x, 10, -1.42), (0.56, 1, 5.58), "37415f", 0.09)
    box(base, (x, 10, 0.23), (0.76, 1.15, 0.22), "787392", 0.08)
    for j in range(13):
        a = (j + 0.5) * pi / 13
        o = box(
            base,
            (x + 1.325 + 1.18 * cos(a), 10, 0.2 + 1.18 * sin(a)),
            (0.36, 1.07, 0.31),
            "595978" if j % 2 else "4c506e",
            0.035,
        )
        o.rotation_euler.y = -a
    for j in range(8):
        ball(base, (x + 0.33 * j, 9.37, 1.48 - 0.2 * sin(j * pi / 8)), 0.035, sun, 12)
    lamp(base, (x, 9.23, 1.29), "ff973a", 22, 0.42)
for y in [9.72, 10.28]:
    box(base, (24, y, 1.77), (85, 0.07, 0.11), ink)

villages = base = group("02 The four hamlets")
hill(48, 3, -0.88, 93, 6, 2.1)
hill(-4, 3, -0.47, 9, 5, 1.3)
hill(5, 4, -0.79, 9, 5, 1.4)
R.seed(233)
for side in [-1, 1]:
    hill(14 * side, 5, 1.77, 10.7, 6, 2.65)
    hill(12 * side, 1, 0.69, 9, 5, 1.6)
    for i in range(4):
        house(
            side * (6.85 + i * 2.65),
            4.8 + 0.6 * (i % 2),
            1.08 + 0.21 * min(i, 3),
            [0.76, 0.96, 0.8, 1.12][i],
            U(-0.51, 0.51),
        )
    for i in range(3):
        house(side * (8.1 + i * 3.5), 1.15, 0.49, 0.79, U(-0.36, 0.36))
    for x, y, z, h in [
        (5.9, 3, 0.44, 2.8),
        (7.2, 0.1, 0.19, 2.1),
        (10, 1, 0.46, 3.4),
        (13.2, 2, 0.56, 2.7),
        (15.5, 1, 0.53, 4),
        (12, 6, 1.6, 4.4),
        (9.8, 6, 1.4, 3.9),
        (5, 4, 0.28, 2.4),
    ]:
        fir(base, side * x, y, z, h * U(0.85, 1.15))
for side in [-1, 1]:
    for i in range(8):
        x = side * (2.45 + i * 0.63)
        y = 2.2 + sin(i) * 0.56
        fir(base, x, y, -0.55 if i < 4 else -0.2, U(0.78, 1.72))
    for j in range(2):
        x = side * (8.4 + j * 5.2)
        box(base, (x, 6.1, 3.65), (1.02, 1.02, 3.6), "9c5952", 0.08)
        cone(base, (x, 6.1, 6), 2.3, 0.99, 0, "183d52", 4).rotation_euler.z = pi / 4
        cone(base, (x, 6.1, 6.18), 2.1, 0.91, 0, ice, 4).rotation_euler.z = pi / 4
        ball(base, (x, 5.57, 4.52), (0.32, 0.08, 0.32), sun)
        line(
            base, [(x, 5.45, 4.75), (x, 5.45, 4.52), (x + 0.155, 5.45, 4.56)], 0.032, br
        )
        star(base, x, 6.1, 7.36, 0.21, white)


def chaletlights(x, y, h):
    rod(base, (x, y, -0.15), (x, y, h), 0.055, ink)
    cone(base, (x, y, h), 0.43, 0.14, 0.19, sun, 6)
    cone(base, (x, y, h + 0.31), 0.25, 0.28, 0.02, ink, 6)
    cone(base, (x, y, h + 0.37), 0.19, 0.25, 0.02, ice, 6)
    lamp(base, (x, y - 0.2, h), "ffaf59", 92, 0.35)


# Slopes between settlements
for c in [17.5, 47.8, 80.8, 110]:
    hill(c, 4.6, 1.43, 7.8, 6, 2.4)
    for j in range(10):
        fir(base, c + U(-3.9, 3.9), U(2.9, 6.1), 0.64, U(2.1, 5.1))
for pos in [18, 46, 79, 107]:
    house(pos, 2.3, 0.51, 0.84, -0.23)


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


# Cinnamon Court
hill(32, 3.5, 0.36, 15, 7, 1.4)
for j, (x, h, r) in enumerate(
    [
        (21, 5, 1.24),
        (23.9, 6.3, 1.53),
        (26.5, 3.66, 1.17),
        (37.9, 4.7, 1.1),
        (40.8, 6.42, 1.48),
        (43.6, 4.8, 1.12),
    ]
):
    turret(x, 6, h, r, j)
    wash(x, 2, h * 0.7, "ff2419", 190, 1.45)
for i, x in enumerate([20.3, 23.3, 26.4, 37.5, 40.5, 43.55]):
    stall(x, 0.22, -0.22 if i < 3 else 0.22, "db0320")
for x in [27.9, 36.1]:
    rod(base, (x, 3.5, 0), (x, 3.5, 5.1), 0.098, red)
    star(base, x, 3.5, 5.32, 0.37, sun)
    for i in range(15):
        cone(base, (x, 3.5, 0.28 + i * 0.32), 0.15, 0.105, 0.105, ice)
bunting(27.9, 3.5, 4.99, 8.2, 1.15, [sun, "ff1524:9", white])
bunting(24, 2.7, 5.7, 4, 1.18, [white, "ff161f:10"])
bunting(36.1, 2.7, 5.1, 4.8, 1.05, [white, "ff161f:10"])
for x in [23, 25, 27, 37, 39, 41]:
    wash(x, -1, 1.35, "ff3018", 74, 0.72)
# Glasswater inlet
hill(64, 2, -0.61, 18, 8, 2.3)
box(base, (64, 2, -0.42), (26, 9, 0.18), "26768c", 0.06)
for x in [53, 73.4]:
    hill(x, 3, 0.94, 5, 5, 1.68)
for j in range(27):
    x = U(49, 56.5) if j % 2 else U(70, 78)
    shard(x, U(4, 7.2), U(2.7, 7.85), U(0.41, 0.97), U(-0.45, 0.45))
    if j % 3 == 0:
        wash(x, 2, 1.78, "00ebff", 180, 1.12)
for x in [52, 55, 72.4, 76]:
    house(x, 1.96, 0.79, 0.78, 0.28)


def lighthouse(x, y):
    g = group("North beacon", (x, y, 0.12), base)
    for j in range(7):
        cone(
            g,
            (0, 0, 0.52 + j),
            1.02,
            1.18 - 0.078 * j,
            1.102 - 0.078 * j,
            ice if j % 2 == 0 else "be142c",
            32,
        )
    cone(g, (0, 0, 7.02), 0.23, 1.06, 1.06, ink)
    cone(g, (0, 0, 7.18), 0.098, 1.09, 1.09, ice)
    cone(g, (0, 0, 7.87), 1.3, 0.587, 0.587, white, 12)
    for j in range(8):
        a = j * pi / 4
        rod(
            g,
            (0.62 * sin(a), 0.62 * cos(a), 7.18),
            (0.62 * sin(a), 0.62 * cos(a), 8.56),
            0.052,
            ink,
        )
    cone(g, (0, 0, 8.78), 0.81, 0.94, 0.13, ink)
    cone(g, (0, 0, 8.86), 0.79, 0.88, 0.12, ice)
    ball(g, (0, 0, 9.28), 0.139, gold)
    for j in range(3):
        box(g, (0, -1.11 + j * 0.151, 1.52 + j * 2), (0.26, 0.083, 0.46), sun, 0.23)
    lamp(g, (0, -0.91, 7.85), "ffe8a6", 166, 0.48)


lighthouse(56.24, 1.63)
for j in range(17):
    x = 58 + 0.76 * j
    box(base, (x, 3.7, -0.015), (0.734, 1, 0.16), br)
    if j % 4 == 0:
        rod(base, (x, 3.1, -0.38), (x, 3.1, 0.48), 0.078, br)
        ball(base, (x, 3.1, 0.48), 0.125, "70faff:5")


def boat(x, y, k):
    g = group("Icebound sloop", (x, y, -0.19), base)
    g.scale = (k,) * 3
    box(g, (0, 0, 0.18), (3.1, 1, 0.6), "1e4058", 0.36)
    box(g, (0, 0, 0.47), (3.2, 1.05, 0.134), ice, 0.28)
    rod(g, (0, 0, 0.41), (0, 0, 3.84), 0.044, br)
    for side in (-1, 1):
        put(
            mesh(
                "Sail",
                [
                    (side * 0.08, 0, 0.74),
                    (side * 1.45, 0, 0.74),
                    (side * 0.09, 0, 3.65 if side > 0 else 3.13),
                ],
                [(0, 1, 2)],
            ),
            g,
            (0, 0, 0),
            "63cef2" if side > 0 else "fff2bb",
        )
    for i in range(9):
        ball(g, (-1.3 + i * 0.328, -0.51, 0.39), 0.057, sun, 12)


boat(68.2, 0.95, 1.29)
boat(64.6, 2.3, 0.61)
for i in range(16):
    ball(base, (U(56, 71), U(-1, 4), -0.32), (U(0.25, 1.05), 0.36, 0.09), ice)
# Starfall observatory
hill(96, 4, 0.72, 15, 7, 1.8)


def planetarium(x, y, r):
    g = group("Brass observatory", (x, y, 0.28), base)
    cone(g, (0, 0, r * 0.66), 1.36 * r, r, r, "55417a", 32)
    for z in [1.32, 0.22, 0.33, 1.18]:
        cone(g, (0, 0, z * r), 0.145, 1.07 * r, 1.07 * r, gold)
    ball(g, (0, 0, 1.33 * r), (r, r, 0.97 * r), "bc711e", 40)
    for i in range(12):
        a = i * pi / 6
        line(
            g,
            [
                (
                    sin(a) * r * cos(k * pi / 16),
                    cos(a) * r * cos(k * pi / 16),
                    1.33 * r + r * sin(k * pi / 16),
                )
                for k in range(9)
            ],
            0.041,
            gold,
        )
        w = group("Fanlight", (sin(a) * r, -cos(a) * r, 0.78 * r), g)
        w.rotation_euler.z = a
        box(w, (0, 0, 0), (0.24 * r, 0.13, 0.47 * r), sun, 0.32)
        ball(w, (0, 0, 0.21 * r), (0.12 * r, 0.087, 0.12 * r), white)
    side = -1 if x > 96 else 1
    v = Vector((0.79 * side, -0.23, 0.69))
    origin = Vector((0, 0, 1.63 * r))
    rod(g, origin, origin + v * r * 1.84, 0.216 * r, ink, 0.31 * r)
    for u in (1, 1.48, 1.78):
        rod(g, origin + v * r * u, origin + v * r * (u + 0.092), 0.336 * r, gold)
    rod(g, origin + v * r * 1.85, origin + v * r * 1.88, 0.27 * r, "86edff:3")
    wash(x, y - 2.5, 2.3, "ffae36", 132, 1.18)


for x, r in [(84.8, 1.62), (88.1, 2.4), (104.3, 2.79), (108.44, 1.86)]:
    planetarium(x, 4.6, r)
for x in [83, 86, 89.8, 102.2, 105, 109]:
    house(x, 1.2, 0.43, 0.93, 0.24 * sin(x))
for i in range(8):
    x = 91.4 + i * 1.25
    star(base, x, 5, 4.8 + 1.85 * cos((i - 3.5) * 0.48), 0.21 + 0.12 * (i % 2), white)
for x in [86, 88, 103, 106]:
    wash(x, -0.38, 1.8, "ffa12a", 142, 1.3)
for c in [17, 47, 80, 110]:
    for j in range(4):
        fir(base, c + U(-1.5, 1.5), 0.67, 0.31, U(1.65, 3.25))
near = base = group("03 Snow path")
hill(60, -7, 0.025, 192, 10, 1.15)
hill(60, -3, 0.12, 186, 6, 1.25)
for side in [-1, 1]:
    for j in range(3):
        chaletlights(side * (4.8 + j * 1.5), 0.2 - j * 1.36, 1.6 + j * 0.19)
fir(base, 14.05, -4, 0.04, 7.44, True)
fir(base, -14.9, -3, 0.03, 5.8, True)
gifts(12.4, -5.7)
gifts(-15.65, -4.5)
snowman(10.98, -5.36, 1.08)
snowman(-12.1, -4.92, 0.91)
for x in [-12, 11]:
    wash(x + (0.95 if x > 0 else -0.95), -6.46, 1.52, "ff9d47", 25, 0.68)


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


colors = ["f23526:7", "ffbd41:9", "ef0625:8", white]
fir(base, 52.4, -3.45, 0.04, 6.98, True)
for x, h, k in [
    (27.3, 5.72, 1),
    (29.15, 3.47, 1),
    (48.56, 4.63, -1),
    (46.99, 2.42, -1),
]:
    cane(x, -4.23, h, k)
sled(30.58, -5.38)
gifts(49.7, -5.38)
for x in (28, 33, 45, 51):
    wash(x, -4.9, 1.86, "ff1d22", 105, 0.81)
for x in [34.5, 45.4]:
    chaletlights(x, -0.75, 2)
for i in range(2):
    x = 68 + i * 22
    for j in range(5):
        shard(x + U(-1.7, 1.7), -2.9, U(1.7, 5.13), U(0.31, 0.65), U(-0.33, 0.33))
    wash(x, -4.2, 1.2, "25faff", 116, 0.6)
for x in [70, 73, 87, 90]:
    wash(x, -2.16, 1.29, "3cdfff", 59, 0.75)


def penguin(x, y, k):
    g = group("Penguin", (x, y, 0.04), base)
    g.scale = (k,) * 3
    g.rotation_euler.z = 0.43 if x < 80 else -0.48
    navy = "111934"
    ball(g, (0, 0, 0.86), (0.61, 0.53, 0.81), navy)
    ball(g, (0, -0.179, 0.75), (0.539, 0.462, 0.65), ice)
    ball(g, (0, 0, 1.63), 0.565, navy)
    for i in [-1, 1]:
        ball(g, (i * 0.158, -0.333, 1.57), (0.293, 0.231, 0.341), ice)
        ball(g, (i * 0.228, -0.547, 1.63), (0.079, 0.045, 0.089), ink)
        ball(g, (i * 0.224, -0.591, 1.65), 0.023, white)
        ball(g, (i * 0.235, -0.151, 0.114), (0.23, 0.36, 0.106), "eb7120")
        ball(g, (i * 0.61, 0, 1), (0.12, 0.215, 0.461), navy).rotation_euler.y = i * (
            -0.62 if i > 0 else -0.27
        )
    ball(g, (0, -0.586, 1.5), (0.153, 0.139, 0.07), "ff8624")
    ball(g, (0, 0, 1.296), (0.601, 0.58, 0.103), red)
    ball(g, (0, 0, 2), (0.521, 0.48, 0.316), red)
    ball(g, (0, 0, 1.935), (0.579, 0.55, 0.084), ice)
    ball(g, (0, 0, 2.36), 0.138, ice)


penguin(70.7, -5.55, 1.22)
penguin(72.26, -5.22, 0.77)
penguin(89, -5.24, 0.99)
for i in range(10):
    x = 73 + i * 1.57
    rod(base, (x, -0.44, -0.13), (x, -0.44, 0.69), 0.087, br)
    ball(base, (x, -0.44, 0.72), 0.102, "79ffff:4")
    if i < 9:
        line(
            base,
            [(x, -0.44, 0.59), (x + 0.78, -0.44, 0.33), (x + 1.57, -0.44, 0.59)],
            0.037,
            br,
        )
colors = ["ffad2e:8", white, "ffc72b:7", "fff3ac:6"]
fir(base, 106.98, -3, 0.05, 6.51, True)
gifts(105.4, -5.33)


def armillary(x, y):
    g = group("Armillary sphere", (x, y, 0.06), base)
    cone(g, (0, 0, 0.33), 0.65, 0.87, 0.61, br)
    cone(g, (0, 0, 0.72), 0.17, 0.82, 0.82, gold)
    rod(g, (0, 0, 0.78), (0, 0, 2), 0.145, gold)
    b0 = group("Solar clock", (0, 0, 3.03), g)
    ball(b0, (0, 0, 0), 0.489, "ffbc44:5", 32)
    lamp(g, (0, -0.77, 3.05), "ff9d27", 177, 0.69)
    for j in range(4):
        r = 1.94 - 0.223 * j
        hoop = line(
            b0,
            [(r * cos(a * pi / 24), 0, r * sin(a * pi / 24)) for a in range(49)],
            0.061 if not j else 0.045,
            gold,
        )
        hoop.rotation_euler = (j * 0.77, 0.41 * j, 0.48 * j)
    for j in range(12):
        a = j * pi / 6
        star(b0, 1.94 * sin(a), -0.022, 1.94 * cos(a), 0.105, sun)
    star(g, 0, 0, 5.52, 0.41, white)


armillary(131.81, -3.56)
for x in [110.42, 113.78, 125, 128.29]:
    chaletlights(x, -1.69, 2.14)
    wash(x, -3.32, 1.38, "ff910e", 43, 0.86)
for x in [18.83, 20.8, 59, 61.4, 98.4, 101.74, 136]:
    hill(x, -2.27, 0.64, 4, 3.6, 0.89)
    fir(base, x, -3.16, 0.19, U(3.1, 5.39))
    fir(base, x + 1.6, -2.16, 0.21, U(1.98, 3.67))
for x in [17, 22, 57, 62, 97, 102]:
    chaletlights(x, -4, 2.45)
L = lamp(None, (3, 6, 14), "7398f6", 303, 13, "AREA")
aim(L, (0, -4, 0))
for i in [1, 2, 3]:
    x = 36 * i
    L = lamp(None, (x, -14, 12), "92baff", 195, 15, "AREA")
    aim(L, (x, -2, 0))
    L = lamp(None, (x, 6, 14), "7383f6", 345, 13, "AREA")
    aim(L, (x, 2, 0))
layers = [(far, 80, "range"), (villages, 128, "town"), (near, 152, "trail")]
S.cycles.samples = 12
if "plates" in sys.argv:
    for g, width, name in layers:
        for root, _, _ in layers:
            for ob in root.children_recursive:
                ob.hide_render = root != g
        S.render.resolution_x = width * 50
        cam.data.ortho_scale = width
        cam.location.x = width / 2 - 16
        S.render.filepath = D + "frames/" + name + ".png"
        print("RENDER", name, flush=True)
        b.ops.render.render(write_still=True)
