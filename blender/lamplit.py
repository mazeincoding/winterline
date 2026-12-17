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
        for k in range(2):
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
            put(m, t, (0, 0, 0), ice if k else ("037454" if party else "0e3946"))
        if party:
            ps = []
            for i in range(49):
                a = pi * 2 * i / 48
                zz = bottom + 0.024 * cos(5 * a + j) + 0.019
                rr = r * 1.03
                q = (rr * sin(a), rr * cos(a), zz)
                ps.append(q)
                if i % 2 == 0 and i < 48:
                    c = colors[(i // 2 + j) % 4]
                    ball(t, q, 0.009, c, 12)
                    if i % 6 == 0:
                        lamp(t, q, c[:6], 12, 0.16)
                if i % 4 == 1:
                    ball(
                        t,
                        (q[0], q[1], zz - 0.026),
                        0.019 if j < 4 else 0.012,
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


for i in range(12):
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
    for i in range(42):
        x = U(-17, 17)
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
hill(0, 17, 0.32, 28, 8, 2.4)
# Viaduct
box(base, (0, 10, 1.49), (34, 1.2, 0.36), "3c405d", 0.06)
box(base, (0, 10, 1.68), (34, 1.18, 0.09), ice)
for i in range(-6, 7):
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
    box(base, (0, y, 1.77), (34, 0.07, 0.11), ink)
hill(-4, 3, -0.47, 9, 5, 1.3)
hill(5, 4, -0.79, 9, 5, 1.4)
hill(0, -7, 0.025, 33, 10, 1.15)
hill(0, -3, 0.12, 22, 6, 1.25)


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
fir(base, 14.05, -4, 0.04, 7.44, True)
fir(base, -14.9, -3, 0.03, 5.8, True)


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


gifts(12.4, -5.7)
gifts(-15.65, -4.5)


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


snowman(10.98, -5.36, 1.08)
snowman(-12.1, -4.92, 0.91)
for side in [-1, 1]:
    for j in range(3):
        x = side * (4.8 + j * 1.5)
        y = 0.2 - j * 1.36
        h = 1.6 + j * 0.19
        rod(base, (x, y, -0.15), (x, y, h), 0.055, ink)
        cone(base, (x, y, h), 0.43, 0.14, 0.19, sun, 6)
        cone(base, (x, y, h + 0.31), 0.25, 0.28, 0.02, ink, 6)
        cone(base, (x, y, h + 0.37), 0.19, 0.25, 0.02, ice, 6)
        lamp(base, (x, y - 0.2, h), "ffaf59", 102, 0.35)


def render(name, samples=12):
    S.cycles.samples = samples
    S.render.filepath = D + "frames/" + name + ".png"
    b.ops.render.render(write_still=True)


print("READY", flush=True)
for x in [-12, 11]:
    lamp(base, (x + (0.95 if x > 0 else -0.95), -6.46, 1.52), "ff9d47", 25, 0.68)
L = lamp(None, (3, 6, 14), "7398f6", 303, 13, "AREA")
aim(L, (0, -4, 0))
if "base" in sys.argv:
    render("lamplit", 32)
    quit()
deer = group("02  Nutmeg - walking reindeer", (0, -7.95, 0))
tan = "a05a32"
cream = "ffe1af"
dark = "462633"


def stag(g):
    torso = group("Torso", (0, 0, 1.46), g)
    ball(torso, (0, 0, 0), (0.93, 0.405, 0.479), tan, 32)
    ball(torso, (-0.59, 0, 0.03), (0.44, 0.419, 0.487), tan)
    ball(torso, (0.49, 0, 0.01), (0.49, 0.43, 0.53), tan)
    ball(torso, (0, 0, -0.17), (0.67, 0.366, 0.334), cream)
    for side in [-1, 1]:
        for i in range(6):
            ball(
                torso,
                (-0.76 + i * 0.17, 0.359 * side, 0.22 + 0.046 * sin(i * 4)),
                0.048,
                cream,
                12,
            )
    tail = group("Tail", (-0.87, 0, 0.16), torso)
    ball(tail, (-0.17, 0, 0.08), (0.245, 0.127, 0.115), cream).rotation_euler.y = 0.45
    neck = group("Cervical", (0.59, 0, 0.13), torso)
    rod(neck, (0, 0, 0), (0.36, 0, 0.86), 0.366, tan, 0.248)
    ball(neck, (0.32, 0, 0.31), (0.237, 0.31, 0.466), cream, 28).rotation_euler.y = 0.27
    rod(neck, (0.214, 0, 0.42), (0.28, 0, 0.57), 0.362, red, 0.35)
    for j in range(7):
        a = 2 * pi * j / 7
        ball(
            neck,
            (0.245 + 0.33 * cos(a), 0.36 * sin(a), 0.49 - 0.12 * cos(a)),
            0.067,
            gold,
        )
    ball(neck, (0.601, 0, 0.28), 0.112, gold)
    head = group("Head", (0.42, 0, 0.91), neck)
    ball(head, (0, 0, 0), (0.44, 0.387, 0.435), tan, 32)
    ball(head, (0.389, 0, -0.115), (0.38, 0.307, 0.234), cream, 28)
    ball(head, (0.69, 0, -0.066), (0.147, 0.22, 0.151), "e01622:1.55", 28)
    lamp(head, (0.84, -0.09, -0.07), "ff1c0c", 4, 0.18)
    for side in [-1, 1]:
        ball(head, (0.192, side * 0.33, 0.045), (0.117, 0.056, 0.136), ink)
        ball(head, (0.23, side * 0.383, 0.091), 0.031, white)
        ball(
            head, (-0.246, side * 0.38, 0.221), (0.143, 0.308, 0.112), tan
        ).rotation_euler.z = side * 0.51
        ball(
            head, (-0.203, side * 0.405, 0.264), (0.102, 0.25, 0.061), "e6aa85"
        ).rotation_euler.z = side * 0.51
        a = (-0.13, 0.14 * side, 0.29)
        d = (-0.24, 0.39 * side, 0.72)
        e = (-0.58, 0.51 * side, 1.055)
        rod(head, a, d, 0.077, dark, 0.061)
        rod(head, d, e, 0.065, dark, 0.038)
        for m, n in [
            (d, (-0.06, 0.43 * side, 1.05)),
            (e, (-0.59, 0.55 * side, 1.31)),
            ((-0.41, 0.45 * side, 0.89), (-0.38, 0.54 * side, 1.24)),
            (e, (-0.82, 0.57 * side, 1.15)),
        ]:
            rod(head, m, n, 0.048, dark, 0.024)
            ball(head, n, 0.028, dark, 12)
    legs = []
    for front, side, phase in [(1, -1, 0), (-1, -1, 0.22), (1, 1, 0.5), (-1, 1, 0.72)]:
        parts = [
            rod(g, (0, 0, 0), (0, 0, 1), r, c, k)
            for r, c, k in [
                (0.188, tan, 0.106),
                (0.101, tan, 0.065),
                (0.066, dark, 0.077),
            ]
        ]
        parts.extend(
            [
                ball(g, (0, 0, 0), r, c)
                for r, c in [(0.107, tan), (0.074, dark), ((0.143, 0.106, 0.094), ink)]
            ]
        )
        legs.append((front, side, phase, parts))
    return torso, tail, neck, head, legs


def pose(rig, u, f, flying=False):
    body, tail, neck, head, legs = rig
    a = u * 2 * pi
    body.location.z = 1.48 - 0.044 * cos(2 * a - 0.52)
    body.rotation_euler.x = 0.047 * cos(a)
    body.rotation_euler.y = 0.025 * sin(a * 2)
    tail.rotation_euler.y = 0.36 * sin(2 * a + 0.48)
    head.rotation_euler.y = 0.085 * sin(2 * a - 0.95)
    neck.rotation_euler.y = 0.053 * sin(2 * a + 0.4)
    head.rotation_euler.z = -0.12 + 0.05 * cos(a)
    for o in (body, tail, head, neck):
        key(o, "rotation_euler", f)
    key(body, "location", f)
    for front, side, phase, ps in legs:
        v = (u + phase) % 1
        w = max(0, (v - 0.62) / 0.38)
        stride = 2.16
        dx = (0.31 - v + w * w * (3 - 2 * w)) * stride
        lift = 0.294 * sin(pi * w) ** 1.4
        if flying:
            dx = 0.68 * sin(a + side * 0.7 + front * 0.89)
            lift = 0.29 + 0.21 * cos(a + side * 0.7 + front * 0.89)
        x = front * 0.60
        y = 0.256 * side
        top = Vector((x, y, body.location.z + 0.035 * side * cos(a)))
        hoof = Vector((x + dx, y, 0.09 + lift))
        heel = hoof + Vector((-0.069 - 0.09 * sin(w * pi), 0, 0.193))
        d = heel - top
        mid = (heel + top) * 0.5 + Vector((-d.z, 0, d.x)).normalized() * front * sqrt(
            max(0.015, 0.738**2 - d.length_squared / 4)
        )
        for o, m, n in zip(ps, [top, mid, heel], [mid, heel, hoof]):
            o.location = (m + n) * 0.5
            o.scale.z = (n - m).length / 2
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = (n - m).to_track_quat("Z", "Y")
            for k in ("location", "scale", "rotation_quaternion"):
                key(o, k, f)
        for o, pos in zip(ps[3:], [mid, heel, hoof]):
            o.location = pos
            key(o, "location", f)


rig = stag(deer)
for i in range(31):
    pose(rig, i / 30, i + 1)


def repeat(g):
    for o in g.children_recursive:
        if o.animation_data:
            for layer in o.animation_data.action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        for fc in bag.fcurves:
                            fc.modifiers.new("CYCLES")


repeat(deer)


def hide(g, v):
    for o in g.children_recursive:
        o.hide_render = v


def isolate(g, z, w, h):
    hide(base, True)
    hide(deer, True)
    hide(g, False)
    cam.location = (0, -60 * ct, 6.8 + 60 * st + (z - 6.8))
    S.render.resolution_x = w
    S.render.resolution_y = h
    cam.data.ortho_scale = w / 50
    lamp(g, (1, -4, 5), "ffc78a", 149, 4, "AREA")


if "walk" in sys.argv:
    isolate(deer, 0.24, 244, 218)
    for i in range(30):
        S.frame_set(i + 1)
        render("evening%02d" % i, 8)
    quit()
train = group("03  Midnight Express", (0, 10, 1.84))


def wheels(x, r):
    for j in [-1, 1]:
        y = j * 0.38
        rod(train, (x, y - 0.068, r), (x, y + 0.068, r), r, ink)
        rod(train, (x, y - 0.079, r), (x, y + 0.079, r), r * 0.69, red)
        rod(train, (x, y - 0.088, r), (x, y + 0.088, r), r * 0.31, gold)


for i in range(4):
    x = -2.24 - i * 1.93
    box(train, (x, 0, 0.62), (1.86, 0.8, 0.71), red if i % 2 else "08634f", 0.09)
    box(train, (x, 0, 1.04), (1.96, 0.97, 0.17), ice, 0.23)
    for j in range(5):
        box(train, (x - 0.7 + j * 0.35, -0.408, 0.737), (0.253, 0.05, 0.31), sun, 0.15)
    box(train, (x, -0.416, 0.463), (1.85, 0.052, 0.045), gold)
    for k in (-0.62, 0.62):
        wheels(x + k, 0.18)
box(train, (0, 0, 0.36), (2.62, 0.92, 0.21), red, 0.17)
rod(train, (-0.58, 0, 0.78), (1.11, 0, 0.78), 0.364, "11493a")
for x in [-0.39, 0.14, 0.77, 1.12]:
    rod(train, (x, 0, 0.78), (x + 0.074, 0, 0.78), 0.389, gold)
box(train, (-0.84, 0, 0.91), (0.89, 0.859, 1.25), red, 0.08)
box(train, (-0.84, 0, 1.54), (1.14, 1.06, 0.144), ink, 0.26)
box(train, (-0.84, -0.437, 1.12), (0.54, 0.048, 0.53), sun, 0.12)
cone(train, (0.78, 0, 1.35), 0.52, 0.113, 0.205, ink)
cone(train, (0.78, 0, 1.63), 0.092, 0.236, 0.236, gold)
ball(train, (1.18, -0.07, 0.883), 0.15, white)
lamp(train, (1.37, -0.3, 0.89), "ffbb55", 16, 0.19)
for x in [-0.93, -0.31, 0.31, 0.94]:
    wheels(x, 0.31)
rod(train, (-1, -0.507, 0.26), (1, -0.507, 0.26), 0.042, gold)
fly = group("04  The Christmas flight", (0, 1, 11.38))
santa = group("Santa Claus", (0, 0, 0), fly)
box(santa, (0, 0, 0), (1.66, 0.86, 0.54), red, 0.34)
box(santa, (-0.66, 0, 0.31), (0.28, 0.92, 0.85), red, 0.34)
for side in [-1, 1]:
    y = side * 0.45
    line(
        santa,
        [
            (-0.95, y, -0.55),
            (0.8, y, -0.55),
            (1.26, y, -0.36),
            (1.08, y, -0.16),
            (0.94, y, -0.26),
        ],
        0.044,
        gold,
    )
    line(
        santa,
        [(-0.85, y, 0.69), (-0.45, y, 0.28), (0.65, y, 0.27), (0.9, y, 0.45)],
        0.05,
        gold,
    )
    for x in [-0.57, 0.51]:
        rod(santa, (x, y, -0.5), (x, y, -0.24), 0.049, gold)
ball(santa, (-0.78, 0, 0.81), (0.47, 0.48, 0.56), "925032")
ball(santa, (0, 0, 0.57), (0.49, 0.441, 0.572), red)
ball(santa, (0.13, 0, 1.201), 0.372, "f09f68")
ball(santa, (0.343, 0, 1), (0.296, 0.376, 0.326), ice)
ball(santa, (0.481, -0.119, 1.23), 0.116, "f48763")
ball(santa, (0.33, -0.279, 1.32), 0.041, ink)
cone(santa, (0.06, 0, 1.676), 0.61, 0.39, 0.04, red).rotation_euler.y = -0.45
ball(santa, (-0.122, 0, 1.95), 0.118, ice)
ball(santa, (0.14, 0, 1.47), (0.411, 0.417, 0.098), ice)
rod(santa, (0.03, -0.35, 0.86), (0.59, -0.399, 0.69), 0.148, red)
ball(santa, (0.62, -0.4, 0.69), 0.129, "114129")
for j in range(3):
    g = group("Flying stag", (2.17 + j * 1.87, 0, -0.52 + 0.2 * j), fly)
    g.scale = (0.49,) * 3
    rig2 = stag(g)
    for i in range(25):
        pose(rig2, (i + j * 5) / 24, i + 1, True)
    line(
        fly,
        [
            (0.62, -0.42, 0.69),
            (1.24, -0.35, 0.32),
            (2.64, -0.24, 0.54),
            (4.5, -0.24, 0.74),
            (6.42, -0.24, 0.94),
        ],
        0.018,
        gold,
    ) if j == 0 else None
repeat(fly)
if "parts" in sys.argv:
    hide(fly, True)
    isolate(train, 4.76, 582, 115)
    cam.location.x = -3.91
    render("eveningTrain", 18)
    hide(train, True)
    hide(fly, False)
    cam.location.x = 2.84
    isolate(fly, 12.24, 462, 172)
    cam.location.x = 2.84
    for i in range(24):
        S.frame_set(i + 1)
        render("flight%02d" % i, 8)
    quit()
if "mask" in sys.argv:
    hide(fly, True)
    hide(train, True)
    hide(deer, True)
    b.context.view_layer.update()
    for o in base.children_recursive:
        if o.type == "MESH" and (
            o.matrix_world.translation.y > 9.2 or o.name.startswith("Ridge")
        ):
            o.hide_render = True
    render("front", 3)
    quit()


# Native animation timeline
S.frame_end = 720


def travel(o, frames):
    for f, q in frames:
        o.location = q
        key(o, "location", f)
    for l in o.animation_data.action.layers:
        for stp in l.strips:
            for bag in stp.channelbags:
                for fc in bag.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = "LINEAR"


travel(deer, [(1, (-8.204 - 16, -7.95, 0)), (721, (27.636, -7.95, 0))])
# Start the walk on the same foot at the frame where the stag enters
travel(train, [(1, (-17.58, 10, 1.84)), (721, (76.02, 10, 1.84))])
travel(
    fly,
    [
        (
            i + 1,
            (
                -66.52 + i * 0.122,
                1,
                11.86 - 0.43 * sin((i - 351) * 0.033) - 0.12 * sin((i - 351) * 0.091),
            ),
        )
        for i in range(0, 721, 4)
    ],
)
sky = group("05  Midnight sky")
# Emissive cyclorama
m = b.data.materials.new("Solstice")
m.use_nodes = True
nt = m.node_tree
nt.nodes.clear()


def node(typ):
    return nt.nodes.new(typ)


c = node("ShaderNodeTexCoord")
sep = node("ShaderNodeSeparateXYZ")
ramp = node("ShaderNodeValToRGB")
em = node("ShaderNodeEmission")
out = node("ShaderNodeOutputMaterial")
for a, z in [
    (c.outputs["Generated"], sep.inputs[0]),
    (sep.outputs["Z"], ramp.inputs[0]),
    (ramp.outputs[0], em.inputs[0]),
    (em.outputs[0], out.inputs[0]),
]:
    nt.links.new(a, z)
stops = ramp.color_ramp.elements
stops[0].position = 0.35
stops[1].position = 0.86
stops.new(0.54)
for f, cs in [
    (1, ["32a9bc", "184a83", "060e2c"]),
    (241, ["ef8952", "811e49", "230c2d"]),
    (481, ["55e9c2", "015669", "031028"]),
    (721, ["32a9bc", "184a83", "060e2c"]),
]:
    for stop, col in zip(stops, cs):
        stop.color = (*rgb(col), 1)
        stop.keyframe_insert(data_path="color", frame=f)
back = box(sky, (0, 32, 0.8), (45, 0.08, 18), ink)
back.material_slots[0].material = m
ball(sky, (10.3, 25, 7.44), 1.08, "ffedc8:3", 52)
for i in range(195):
    ball(sky, (U(-17, 17), 26, U(1.72, 10.6)), U(0.008, 0.028), white, 8)
gar = group("06  Chasing lights")


def coord(i):
    return (-16 + i * 0.643, -10, 17.66 - 0.346 * abs(sin(i * pi / 10)))


line(gar, [coord(i) for i in range(51)], 0.034, "162835")
for j in range(50):
    x, y, z = coord(j)
    h = group("Lamp socket", (x, y, z), gar)
    cone(h, (0, 0, -0.116), 0.225, 0.083, 0.061, br)
    o = ball(h, (0, 0, -0.296), (0.088, 0.09, 0.157), white)
    m = mat(white).copy()
    o.material_slots[0].material = m
    n = m.node_tree.nodes.get("Principled BSDF")
    light = lamp(h, (0, -0.15, -0.32), "ffcb6b", 2, 0.16) if j % 3 == 0 else None
    for i in range(-1, 13):
        f = 1 + i * 60 + (j % 8) * 6
        v = rgb(colors[(j + i) % 4][:6])
        for inp in ["Base Color", "Emission Color"]:
            n.inputs[inp].default_value = (*v, 1)
            n.inputs[inp].keyframe_insert(data_path="default_value", frame=f)
        if light:
            light.data.color = v
            key(light.data, "color", f)
    for f in range(1, 722, 24):
        h.rotation_euler.y = 0.15 * sin(f * pi / 72 + j * 0.3)
        key(h, "rotation_euler", f)
flurries = group("07  Snowfall")
for j in range(650):
    x, y = U(-18, 20), U(-13, 15)
    f = R.randint(0, 225)
    period = R.choice([144, 180, 240, 360])
    o = ball(flurries, (0, 0, 0), U(0.009, 0.038), "eafaff:1.1", 8)
    travel(o, [(1 - f, (x, y, 18)), (1 - f + period, (x - 3, y, -4))])
repeat(flurries)
S.frame_set(226)
S.cycles.samples = 32
S.render.filepath = "//render/valley_"
for name, frame in [
    ("Blue hour", 1),
    ("Nutmeg enters", 83),
    ("The midnight express", 169),
    ("Cranberry sky", 241),
    ("Flight", 351),
    ("Northern lights", 481),
]:
    S.timeline_markers.new(name, frame=frame)
b.ops.wm.save_as_mainfile(filepath=D + "Blue Hour.blend")
