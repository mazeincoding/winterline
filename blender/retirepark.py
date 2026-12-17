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
        led(g, pt, U(0.023, 0.055), light if i % 18 else white)
    return o


def claus(x, y):
    g = group("Santa light sculpture", (x, y, 0.17), base)
    g.rotation_euler.z = 0.125
    ruby = "bd0212:.22"
    flame = "ff0903:7"
    fur = "ffdd95:.54"
    warm = "ffcb64:8"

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
    suit((-1.76, 0.03, 3.35), (0.544, 0.595, 1.17), 430, -0.69)
    trim((-2.34, -0.03, 4.05), (0.637, 0.607, 0.276), 178, -0.69)
    trim((-2.69, -0.023, 4.49), (0.51, 0.542, 0.664), 261, -0.55)
    trim((-2.16, -0.25, 4.58), (0.24, 0.273, 0.337), 89, -0.11)
    suit((1.66, -0.48, 2.75), (0.615, 0.635, 0.977), 388, 0.42)
    trim((1.47, -1.03, 2.53), (0.611, 0.443, 0.39), 169)
    trim((1.29, -1.339, 2.43), (0.562, 0.438, 0.46), 191)
    trim((0, -0.238, 4.12), (1.643, 1.32, 1.482), 1001)
    ball(g, (0, -0.915, 4.727), (1.272, 0.866, 1.015), "ff9e54:.88", 40)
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
    lamp(g, (-0.05, -2.36, 4.92), "ffbc55", 22, 0.68)
    lamp(g, (0, -1.986, 0.43), "ff9c27", 84, 0.88)
    lamp(g, (-2.01, -0.38, 1.29), "ff290e", 89, 0.88)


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
    lightcane(24.67, -3, 4.61, 1)
    claus(29.68, -4.97)
    for x in [34.5, 45.4]:
        chaletlights(x, -0.75, 2)
    wash(33, -4.9, 1.86, "ff1d22", 105, 0.81)
    shots("noel", 29.5, 19, 20)


def staglights(x, y, k):
    g = group("White gold stag", (x, y, 0.17), base)
    g.scale = (k,) * 3
    g.rotation_euler.z = 0.22
    c = "c5862c:.54"
    light = "ffb620:9"

    def pearl(a, z, r=0.067):
        rod(g, a, z, r, c, r * 0.7)
        p = Vector(a)
        q = Vector(z)
        for j in range(13):
            led(g, p.lerp(q, j / 12), r * 0.63, light)

    fleck(g, (0, 0, 1.94), (1.05, 0.48, 0.673), c, light, 478)
    fleck(g, (-0.84, 0, 2.52), (0.394, 0.352, 0.851), c, light, 299, -0.383)
    fleck(g, (-1.28, 0, 3.184), (0.53, 0.329, 0.328), c, light, 166)
    ball(g, (-1.76, -0.028, 3.15), 0.13, "ed011a:4")
    ball(g, (-1.34, -0.324, 3.23), 0.061, ink)
    for i in [-1, 1]:
        pearl((-0.56, i * 0.248, 1.76), (-0.57 - 0.158 * i, i * 0.267, 0.15), 0.105)
        pearl((0.64, i * 0.26, 1.82), (0.93 + 0.15 * i, i * 0.34, 1), 0.124)
        pearl((0.93 + 0.15 * i, i * 0.34, 1), (0.73 + 0.38 * i, i * 0.38, 0.15), 0.087)
        a = (-1.08, i * 0.144, 3.34)
        d = (-0.79, i * 0.35, 3.86)
        e = (-0.23, i * 0.54, 4.23)
        for p, q in [
            (a, d),
            (d, e),
            (e, (0.26, i * 0.56, 4.41)),
            (d, (-1.04, i * 0.34, 4.32)),
            (e, (-0.29, i * 0.55, 4.81)),
            ((-0.5, i * 0.48, 4.07), (-0.58, i * 0.54, 4.54)),
        ]:
            pearl(p, q, 0.055)
    pearl((0.85, 0, 2.1), (1.29, 0, 2.45), 0.109)
    lamp(g, (-0.627, -0.6, 1.51), "ffa632", 52, 0.36)


def garland(x, y, z, length):
    for i in range(20):
        u = x + length * i / 19
        ball(base, (u, y, z), (0.32, 0.33, 0.238), "075431", 12)
        for k in range(3):
            led(base, (u + U(-0.13, 0.14), y - 0.282, z + U(-0.16, 0.16)), 0.046, sun)
        if i % 3 == 0:
            ball(base, (u, y - 0.3, z), 0.11, red, 12)


def pavilion(x, y):
    g = group("Park pavilion", (x, y, 0.24), base)
    box(g, (0, 0, 0.24), (8, 3.1, 0.42), "804332", 0.14)
    for j in range(5):
        for i in [-1, 1]:
            u = j * 1.86 - 3.72
            box(g, (u, i * 1.25, 2.08), (0.127, 0.14, 3.76), br)
            rod(
                g,
                (u, i * 1.25, 2.96),
                (u + (0.72 if j < 4 else -0.72), i * 1.25, 3.842),
                0.077,
                gold,
            )
            for h in range(29):
                led(
                    g,
                    (u + 0.087 * sin(h), i * 1.25 + 0.087 * cos(h), 0.59 + h * 0.113),
                    0.041,
                    sun,
                )
    for i in [-1, 1]:
        for j, c in enumerate([red, ice]):
            box(
                g, (0, i * 0.94, 4.36 + j * 0.14), (8.64, 2.13, 0.176), c, 0.04
            ).rotation_euler.x = -i * 0.423
        for k in range(61):
            led(g, (-4.22 + k * 0.14, 1.91 * i, 3.92), 0.055, white)
    for u in [-3, -1, 1, 3]:
        lamp(g, (u, 0, 3.19), "ffb347", 55, 0.37)
        ball(g, (u, 0, 3.44), 0.137, sun)
    garland(x - 3.69, y - 1.42, 1.3, 7.36)


def fairtent(x, y, r):
    g = group("Winter marquee", (x, y, 0.21), base)
    cone(g, (0, 0, r * 0.58), 1.2 * r, r, r, rasp, 24)
    for j in range(16):
        a = j * pi / 8
        d = a + pi / 8
        p = [
            (0, 0, 2.7 * r),
            (1.16 * r * sin(a), 1.16 * r * cos(a), 1.13 * r),
            (1.16 * r * sin(d), 1.16 * r * cos(d), 1.13 * r),
        ]
        put(mesh("Silk", p, [(0, 1, 2)]), g, (0, 0, 0), ice if j % 2 else violet)
        for k in range(11):
            led(
                g,
                Vector(p[0]).lerp(Vector(p[1]), k / 10),
                0.047,
                pink if j % 2 else sun,
            )
    star(g, 0, 0, 2.8 * r, 0.3, white)
    box(g, (0, -r, 0.54 * r), (r, 0.09, r), "ff9232:2")


def carousel(x, y):
    g = group("Carousel", (x, y, 0.21), base)
    for h, r, c in [
        (0.29, 3.96, rasp),
        (0.51, 4, gold),
        (0.67, 3.88, violet),
        (4.81, 4.14, rasp),
        (5.12, 4.26, gold),
    ]:
        cone(g, (0, 0, h), 0.26, r, r, c, 48)
        for j in range(117):
            led(
                g,
                (r * 1.01 * sin(j * 2 * pi / 117), r * 1.01 * cos(j * 2 * pi / 117), h),
                0.059,
                white if h < 5 else pink,
            )
    cone(g, (0, 0, 2.64), 4.4, 1.13, 0.96, "753153")
    for j in range(24):
        a = j * pi / 12
        d = a + pi / 12
        p = [
            (0, 0, 7.73),
            (4.26 * sin(a), 4.26 * cos(a), 5.24),
            (4.26 * sin(d), 4.26 * cos(d), 5.24),
        ]
        put(
            mesh("Canopy", p, [(0, 1, 2)]),
            g,
            (0, 0, 0),
            ["ca0349", "ffe69a", "10988d", "ffe69a"][j % 4],
        )
        for k in range(20):
            led(g, Vector(p[0]).lerp(Vector(p[1]), k / 19), 0.064, white)
        ball(g, (4 * sin(a), 4 * cos(a), 4.72), (0.539, 0.52, 0.401), rasp, 12)
        star(g, 4.5 * sin(a), 4.5 * cos(a), 4.7, 0.169, white)
    star(g, 0, 0, 8.15, 0.59, sun)
    lamp(g, (0, -4, 2.4), "ffb95a", 138, 0.9)
    for j in range(21):
        a = j * pi / 10
        ball(g, (4.04 * sin(a), 4.04 * cos(a), 0.451), 0.083, white, 10)
    for j in range(10):
        a = j * 2 * pi / 10
        u = group("Rocking horse", (3.06 * sin(a), 3.06 * cos(a), 0), g)
        u.rotation_euler.z = -a
        rod(u, (0, 0, 0.73), (0, 0, 4.83), 0.068, gold)
        z = 2.27 + 0.34 * sin(j * 3.1)
        ball(u, (0, 0, z), (0.783, 0.26, 0.33), ice)
        ball(
            u, (0.562, 0, z + 0.362), (0.223, 0.231, 0.517), ice
        ).rotation_euler.y = 0.45
        ball(u, (0.83, 0, z + 0.716), (0.37, 0.2, 0.215), ice)
        ball(u, (0.831, -0.197, z + 0.763), 0.046, ink)
        ball(u, (0.006, 0, z + 0.217), (0.359, 0.29, 0.198), rasp)
        for i in (-1, 1):
            rod(u, (i * 0.43, 0, z), (i * 0.69, 0, z - 0.53), 0.086, ice)
            rod(u, (i * 0.69, 0, z - 0.53), (i * 0.51, 0, z - 0.87), 0.078, ice)
        line(
            u,
            [(-0.54, 0, z + 0.1), (-0.889, 0, z - 0.103), (-0.92, 0, z - 0.496)],
            0.091,
            gold,
        )
        lamp(u, (0, 0, 3.82), "ffb343", 47, 0.48)


if "town" in sys.argv:
    hill(48, 3, -0.88, 93, 6, 2.1)
    for c in [47.8, 80.8, 110]:
        hill(c, 4.6, 1.43, 7.8, 6, 2.4)
        for j in range(7):
            fir(base, c + U(-3.1, 3.1), U(2.9, 6.1), 0.64, U(2, 4.1))
    hill(96, 4, 0.45, 16, 7, 1.54)
    for x, h in [(82.3, 1.77), (92.3, 1.87), (99.7, 1.5), (108.73, 1.5)]:
        fairtent(x, 5.5, h)
    carousel(86.7, 2.34)
    for k in (-1, 1):
        rod(base, (104.9, 2.41, 6.9), (104.9 + 2.67 * k, 2.41, 0.2), 0.202, "3f3265")
        rod(base, (104.9, 2.18, 6.9), (104.9 + 2.67 * k, 2.18, 0.2), 0.044, aqua)
    box(base, (104.9, 2, 0.56), (6.13, 2, 0.71), violet, 0.148)
    for j in range(39):
        led(base, (102 + j * 0.15, 0.94, 0.67), 0.081, pink if j % 2 else aqua)
    for side in [-1, 1]:
        for j in range(4):
            x = 96 + side * (4.97 + j * 2.12)
            g = group("Glowing gift", (x, 0.6, 0.35), base)
            box(
                g,
                (0, 0, 0.409),
                (1.139, 0.94, 0.87),
                [violet, rasp, "105966", red][j],
                0.11,
            )
            box(g, (0, 0, 0.41), (0.135, 1, 0.92), aqua if j % 2 else pink)
            box(g, (0, 0, 0.63), (1.16, 1, 0.085), sun)
            for i in [-1, 1]:
                line(
                    g,
                    [
                        (0, 0, 0.96),
                        (i * 0.293, 0, 1.162),
                        (i * 0.32, 0, 0.98),
                        (0, 0, 0.96),
                    ],
                    0.034,
                    gold,
                )
    for x, c in [
        (84, "ff0064"),
        (89, "ff9922"),
        (92, "ff409a"),
        (99, "ff1088"),
        (102, "1afffc"),
        (107, "fc1666"),
    ]:
        lamp(base, (x, 0.5, 2.48), c, 191, 1.18)
    for j in range(5):
        for side in (-1, 1):
            x = 96 + side * (5.72 + j * 1.68)
            rod(base, (x, 0.15, 0.23), (x, 0.15, 1.32), 0.041, gold)
            ball(base, (x, 0.15, 1.36), 0.128, sun)
    shots("noParkTown", 79, 70, 12)
if "path" in sys.argv:
    hill(60, -7, 0.025, 192, 10, 1.15)
    hill(60, -3, 0.12, 186, 6, 1.25)
    for x in [59, 61.4, 98.4, 101.74, 136]:
        hill(x, -2.27, 0.64, 4, 3.6, 0.89)
        fir(base, x, -3.16, 0.19, U(3.1, 5.39))
        fir(base, x + 1.6, -2.16, 0.21, 2.4)
    for x in (62, 97, 102):
        chaletlights(x, -4, 2.45)
    # Fourth stop. Arcade, big presents, snow lanterns and balloons
    for side in (-1, 1):
        x = 120 + side * 11.7
        for j in range(6):
            u = x + (j - 2.5) * 0.49
            z = 2.96 + U(0, 1.69)
            line(
                base,
                [(x, -3.23, 0.03), (x + (u - x) * 0.37, -3.34, 1.2), (u, -3.09, z)],
                0.013,
                "ebc875",
            )
            ball(
                base,
                (u, -3.09, z),
                (0.395, 0.38, 0.53),
                [rasp, "088cb4", gold, red, "1ac895", "8e279e"][j],
            )
        gifts(x - 1.42, -4.77)
        for j in range(6):
            ball(
                base,
                (x + U(-1.6, 1.6), -4.1, U(1.81, 3.5)),
                0.081,
                pink if j % 2 else aqua,
            )
        lamp(base, (x, -5.62, 3.52), "ffdaff", 114, 1.19)
        for j in range(5):
            u = 120 + side * (6.4 + j * 1.62)
            c = [pink, aqua, "ffc12d:6"][j % 3]
            rod(base, (u, -1.34, 0), (u, -1.34, 1.24), 0.049, gold)
            star(base, u, -1.34, 1.45, 0.337, c)
            lamp(base, (u, -1.53, 0.61), c[:6], 30, 0.51)
        for j in range(3):
            lamp(
                base,
                (x + U(-1, 1), -4.1, 2.2),
                ["ff2280", "2af9fc", "ff8751"][j],
                64,
                0.69,
            )
    shots("noParkPath", 96, 80, 12)
