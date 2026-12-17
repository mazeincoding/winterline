import os, sys, math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from christmaslib import *
import christmaslib as lib

pink = "ff1178:5"
aqua = "04edff:5"
amber = "ffa300:5"
rasp = "be0b4d"
violet = "431659"
# Individual faceted lamps in batches so every bulb gets its own highlight.
bulbs = {}


def led(g, p, r, c):
    vs, fs = bulbs.setdefault((g, c), ([], []))
    j = len(vs)
    x, y, z = p
    vs.extend(
        [
            (x + r, y, z),
            (x, y + r, z),
            (x - r, y, z),
            (x, y - r, z),
            (x, y, z + r),
            (x, y, z - r),
        ]
    )
    for k in range(4):
        fs.extend([(j + 4, j + k, j + (k + 1) % 4), (j + 5, j + (k + 1) % 4, j + k)])


def finish():
    for (g, c), (v, f) in bulbs.items():
        put(mesh("Fairy lights", v, f), g, (0, 0, 0), c)


def fleck(g, p, r, c, light, n=110, angle=0):
    o = ball(g, p, r, c, 28)
    o.rotation_euler.y = angle
    for i in range(n):
        a = i * 2.39996
        u = (i + 0.5) / n
        z = 1 - u * 2
        x = r[0] * cos(a) * sqrt(1 - z * z)
        y = r[1] * sin(a) * sqrt(1 - z * z)
        z *= r[2]
        pt = (
            p[0] + x * cos(angle) + z * sin(angle),
            p[1] + y,
            p[2] + z * cos(angle) - x * sin(angle),
        )
        led(g, pt, U(0.019, 0.046), light if i % 18 else white)
    return o


def claus(x, y):
    g = group("Santa light sculpture", (x, y, 0.17), base)
    g.rotation_euler.z = 0.39
    ruby = "b20518"
    flame = "ff0803:3.1"
    fur = "ffe5bd"
    warm = "ffb442:3.4"

    def suit(p, r, n=360, a=0):
        fleck(g, p, r, ruby, flame, n, a)

    def trim(p, r, n=150, a=0):
        fleck(g, p, r, fur, warm, n, a)

    box(g, (0, 0, 0.03), (5.4, 3.43, 0.2), gold, 0.12)
    box(g, (0, -1.69, 0.06), (5.33, 0.07, 0.07), white)
    suit((0, 0, 1.94), (1.92, 1.33, 1.91), 1610)
    for i in [-1, 1]:
        suit((i * 1.14, -0.96, 1.07), (0.88, 0.77, 0.94), 490)
        trim((i * 1.14, -1.38, 1.08), (0.743, 0.535, 0.862), 420)
        for j in range(15):
            a = 2 * pi * j / 15
            ball(
                g,
                (i * 1.14 + 0.68 * cos(a), -1.6, 1.08 + 0.73 * sin(a)),
                0.103,
                fur,
                12,
            )
    belt = cone(g, (0, 0, 1.89), 0.48, 1.97, 1.96, ink, 48)
    belt.scale.y *= 0.704
    box(g, (0, -1.43, 1.9), (1.12, 0.166, 0.665), gold, 0.13)
    box(g, (0, -1.525, 1.9), (0.807, 0.079, 0.436), ink, 0.09)
    for j in range(22):
        for i in [-1, 1]:
            led(g, ((j - 10.5) / 21, -1.536, 1.9 + i * 0.279), 0.037, warm)
    trim((0, -1.215, 2.77), (0.246, 0.125, 0.671), 129)
    global shoulder, mitten
    parent = g
    shoulder = group("Shoulder pivot", (-1.25, 0, 2.77), parent)
    g = group("Illuminated sleeve", (1.25, 0, -2.77), shoulder)
    suit((-1.76, 0.03, 3.35), (0.544, 0.595, 1.17), 430, -0.69)
    trim((-2.34, -0.03, 4.05), (0.637, 0.607, 0.276), 178, -0.69)
    mitten = group("Wrist pivot", (-2.34, -0.03, 4.05), g)
    g = group("Illuminated mitten", (2.34, 0.03, -4.05), mitten)
    trim((-2.69, -0.023, 4.49), (0.51, 0.542, 0.664), 261, -0.55)
    trim((-2.16, -0.25, 4.58), (0.24, 0.273, 0.337), 89, -0.11)
    g = parent
    suit((1.66, -0.48, 2.75), (0.615, 0.635, 0.977), 388, 0.42)
    trim((1.47, -1.03, 2.53), (0.611, 0.443, 0.39), 169)
    trim((1.29, -1.339, 2.43), (0.562, 0.438, 0.46), 191)
    trim((0, -0.238, 4.12), (1.643, 1.32, 1.482), 1001)
    ball(g, (0, -0.915, 4.727), (1.272, 0.866, 1.015), "ffb778", 40)
    for i in [-1, 1]:
        line(
            g,
            [
                (i * 0.276, -1.809, 4.872),
                (i * 0.50, -1.802, 5.044),
                (i * 0.779, -1.701, 4.867),
            ],
            0.064,
            "381317",
        )
        line(
            g,
            [
                (i * 0.32, -1.74, 5.17),
                (i * 0.556, -1.688, 5.25),
                (i * 0.792, -1.56, 5.152),
            ],
            0.078,
            fur,
        )
        ball(g, (i * 0.914, -1.56, 4.588), (0.234, 0.119, 0.122), "fd4032:.55")
        trim((i * 0.486, -1.773, 4.285), (0.659, 0.235, 0.212), 114, -i * 0.18)
        trim((i * 1.032, -1.649, 4.422), (0.258, 0.149, 0.106), 55, -i * 0.67)
    for j in range(9):
        a = j * pi / 8
        trim(
            (1.24 * cos(a), -1.272 + 0.24 * abs(cos(a)), 4.36 - 1.02 * sin(a)),
            (0.362, 0.385, 0.393),
            79,
        )
    line(
        g,
        [(-0.332, -1.623, 4.08), (0, -1.62, 3.886), (0.323, -1.628, 4.08)],
        0.054,
        "471221",
    )
    fleck(g, (0, -1.906, 4.61), (0.267, 0.225, 0.203), "f30e08:.7", flame, 67)
    suit((0.044, -0.08, 5.612), (1.67, 1.36, 0.98), 880, 0.057)
    suit((1.523, -0.092, 5.59), (0.532, 0.658, 1.011), 361, -0.84)
    for i in range(28):
        a = i * 2 * pi / 28
        trim(
            (1.508 * sin(a), -0.166 + 1.452 * cos(a), 5.31 - 0.23 * sin(a)),
            (0.293, 0.318, 0.315),
            47,
        )
    trim((2.112, -0.139, 4.924), (0.56, 0.56, 0.58), 398)
    lamp(g, (-0.05, -2.36, 4.92), "ffbc55", 4, 0.68)
    lamp(g, (0, -1.986, 0.43), "ff9c27", 24, 0.88)
    lamp(g, (-2.01, -0.38, 1.29), "ff290e", 30, 0.88)


def lightcane(x, y, h, sign):
    cane(x, y, h, sign)
    g = group("Wrapped cane", (x, y, 0.05), base)
    g.scale = (h / 4,) * 3
    for j in range(95):
        t = j * 0.063
        if t < 3.2:
            u = 0
            z = t
            a = 0
        elif t < 5.37:
            a = (t - 3.2) / 0.691
            u = sign * 0.691 * (1 - cos(a))
            z = 3.2 + 0.691 * sin(a)
        else:
            a = pi
            u = sign * 1.382
            z = 2.88 + 5.69 - t
        if t > 5.69:
            break
        for k in [-1, 1]:
            led(
                g,
                (u + 0.086 * k * cos(a), -0.159, z - 0.086 * sign * k * sin(a)),
                0.026,
                white if int(t / 0.32) % 2 else "ff2506:9",
            )


def bench(x, y, r):
    g = group("Bench", (x, y, 0.13), base)
    g.rotation_euler.z = r
    for i in [-1, 1]:
        for j in [-1, 1]:
            rod(g, (i * 1.11, j * 0.28, 0), (i * 1.11, j * 0.28, 0.69), 0.056, ink)
        rod(g, (i * 1.11, 0.28, 0.7), (i * 1.11, 0.48, 1.43), 0.055, ink)
    for j in range(4):
        box(g, (0, (j - 1.5) * 0.198, 0.685), (2.71, 0.183, 0.09), "84382a", 0.128)
        box(
            g,
            (0, 0.32 + j * 0.041, 0.885 + j * 0.163),
            (2.71, 0.103, 0.139),
            "9b421e",
            0.128,
        )
    box(g, (0, 0.461, 1.436), (2.8, 0.213, 0.069), ice, 0.25)


def festoon(x, xx, y, h, sag):
    ps = []
    for j in range(41):
        t = j / 40
        z = h - 4 * sag * (1 - t) * t
        u = x + (xx - x) * t
        ps.append((u, y, z))
        if j % 2 == 1:
            rod(base, (u, y, z), (u, y, z - 0.237), 0.041, ink)
            c = ["fb0006:3", "00fc26:3", "ff8c03:3", "004aff:3", "e4004e:3"][j // 2 % 5]
            ball(base, (u, y, z - 0.32), 0.157, c, 20)
            if j % 6 == 1:
                lamp(base, (u, y - 0.088, z - 0.31), c[:6], 9, 0.225)
    line(base, ps, 0.037, ink)
    for u in (x, xx):
        rod(base, (u, y, 0), (u, y, h + 0.375), 0.097, ink)
        ball(base, (u, y, h + 0.381), 0.122, gold)
        lamp(base, (u, y - 0.3, 0.324), "ffac49", 39, 0.27)


def lit_tree(x, y, z, h, seed):
    import random

    rng = random.Random(seed)
    g = group("Fairy maple", (x, y, z), base)

    def stem(p, end, w, depth):
        v = end - p
        wander = (
            Vector((rng.uniform(-1, 1), rng.uniform(-0.45, 0.45), 0.02))
            * v.length
            * 0.079
        )
        line(
            g,
            [p, p + v * 0.31 + wander, p + v * 0.62 - wander * 0.45, end],
            w * 0.81,
            "62311a",
        )
        count = max(2, int(v.length / (0.093 if depth >= 2 else 0.128)))
        for k in range(count):
            a = 2.4 * k
            pt = (
                p
                + v * (k / count)
                + wander * (sin(pi * k / count * 2) * 0.73 + 0.18 * sin(pi * k / count))
            )
            pt.x += w * cos(a)
            pt.y += w * sin(a)
            led(
                g,
                pt,
                rng.uniform(0.018, 0.047),
                rng.choice(["ff9518:6", "ffb93b:7", "ffcf85:6"]),
            )
        if depth:
            for j in range(3 if depth > 1 else 2):
                a = 2 * pi * j / 3 + rng.uniform(-0.75, 0.75) + depth
                q = end - v * rng.uniform(0, 0.42)
                delta = Vector((cos(a), sin(a) * 0.67, rng.uniform(0.26, 1.33)))
                stem(
                    q,
                    q + v * 0.39 + delta.normalized() * v.length * 0.53,
                    w * 0.542,
                    depth - 1,
                )

    stem(
        Vector((0, 0, 0)), Vector((rng.uniform(-0.44, 0.44), 0, h * 0.36)), h * 0.022, 4
    )
    lamp(g, (0, -0.6, 0.64), "ffac3a", 45, 0.46)


def shots(name, x, width, samples=13):
    finish()
    for u in range(ceilint(width / 26)):
        L = lamp(
            None, (x + u * 26 - width * 0.5 + 12, -14, 12), "92baff", 171, 15, "AREA"
        )
        aim(L, (L.location.x, 0, 0))
    cam.location.x = x
    cam.data.ortho_scale = width
    S.render.resolution_x = round(width * 50)
    S.render.resolution_y = 900
    S.cycles.samples = samples
    b.ops.wm.save_as_mainfile(filepath=D + name + ".blend")
    S.render.filepath = D + "frames/" + name + ".png"
    b.ops.render.render(write_still=True)


ceilint = math.ceil
if "santa" in sys.argv:
    hill(60, -7, 0.025, 192, 10, 1.15)
    hill(60, -3, 0.12, 186, 6, 1.25)
    for x in [17, 22]:
        chaletlights(x, -4, 2.45)
    for x in [18.83, 20.8]:
        hill(x, -2.27, 0.64, 4, 3.6, 0.89)
        fir(base, x, -3.16, 0.19, 4.6)
        fir(base, x + 1.6, -2.16, 0.21, 2.4)
    lightcane(24.22, -3, 4.61, 1)
    claus(29.68, -4.97)
    for x in [34.5, 45.4]:
        chaletlights(x, -0.75, 2)
    wash(33, -4.9, 1.86, "ff1d22", 105, 0.81)
    finish()
    L = lamp(None, (32, -14, 12), "92baff", 171, 15, "AREA")
    aim(L, (32, 0, 0))
    cam.location.x = 29.5
    cam.data.ortho_scale = 19
    S.render.resolution_x = 950
    S.render.resolution_y = 900
    S.cycles.samples = 10

    keylight = lamp(None, (33, -10, 8.4), "ffcc97", 305, 3.8, "AREA")
    aim(keylight, (29, -5, 3))
    rim = lamp(None, (25, -3, 6.6), "8bcaff", 400, 3, "AREA")
    aim(rim, (29, -5, 3))
    S.render.fps = 60
    S.frame_end = 360
    # Align the glove with the sleeve centerline. Only the shoulder pivots.
    mitten.rotation_euler = (0, -0.045, 0)
    for f in range(361):
        u = f % 360
        wave = 0.5 - 0.5 * cos(2 * pi * u / 70) if u < 210 else 0
        shoulder.rotation_euler = (0, 0.015 + 0.145 * wave, 0)
        key(shoulder, "rotation_euler", f + 1)
    S.frame_set(1)
    b.ops.wm.save_as_mainfile(filepath=D + "Gentle Wave.blend")
    S.render.use_border = S.render.use_crop_to_border = True
    S.render.border_min_x = 160 / 950
    S.render.border_max_x = 700 / 950
    S.render.border_min_y = 4 / 900
    S.render.border_max_y = 484 / 900
    for i in [0, 25] if "proof" in sys.argv else range(36):
        S.frame_set(1 + i)
        S.render.filepath = D + "film/soft%02d.png" % i
        b.ops.render.render(write_still=True)
