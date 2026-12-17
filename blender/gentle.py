import os, sys, json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from christmaslib import *

P = json.load(open(os.path.join(os.path.dirname(__file__), "tethers.json")))
S.render.resolution_x = 720
S.render.resolution_y = 344
cam.data.ortho_scale = 14.4
cam.location.z = 60 * st + 2.8 / ct
S.cycles.samples = 6
S.render.image_settings.compression = 8
anchors = []
rigs = []
for j, (x, y, z) in enumerate(P):
    side = 1 if j >= 6 else -1
    anchor = Vector((side * 3.6, -3.23, 0.52))
    anchors.append(anchor)
    v = Vector(
        (
            x - (120 + side * 11.7),
            [0.18, -0.21, 0.38, -0.3, 0.12, -0.16][j % 6],
            z - 0.52,
        )
    )
    g = group("Tethered balloon", anchor + v, base)
    matc = ["be0b4d", "088cb4", gold, red, "1ac895", "8e279e"][j % 6]
    o = ball(g, (0, 0, 0), (0.395, 0.38, 0.53), matc, 28)
    cone(g, (0, 0, -0.55), 0.086, 0.059, 0.014, matc, 12)
    cable = line(base, [anchor, anchor + v * 0.45, anchor + v * 0.85], 0.013, "ebc875")
    rigs.append((g, cable, v.length, atan2(v.x, v.z), v.y))
for side in [-1, 1]:
    x = side * 3.6
    lamp(base, (x, -5.62, 3.52), "ffdaff", 114, 1.19)
    lamp(base, (x + 1.6, -4.1, 2.2), "ff2280", 60, 0.69)
    lamp(base, (x - 1.6, -4.1, 2.2), "2af9fc", 60, 0.69)
    lamp(base, (x, -2, 5.25), "ffbb67", 85, 0.8)
a = [r[3] for r in rigs]
speed = [0.0] * 12


def wind(t):
    w = 2 * pi * t / 10
    return (
        0.164 * sin(2 * w + 0.2)
        + 0.087 * sin(3 * w - 1.13)
        + 0.043 * sin(6 * w + 0.54)
        + 0.019 * sin(11 * w)
    )


def tick(t):
    pts = []
    for j, (g, c, length, rest, y0) in enumerate(rigs):
        k = 2 * pi * t / 10
        y = y0 + 0.037 * sin(4 * k + j * 1.71) + 0.025 * sin(7 * k - j)
        r = sqrt(length * length - y * y)
        pts.append(anchors[j] + Vector((r * sin(a[j]), y, r * cos(a[j]))))
    for j, (g, c, length, rest, y0) in enumerate(rigs):
        breeze = 0.38 * wind(t - 0.065 * (j % 6) - 0.48 * (j // 6))
        torque = (
            16 / length * (sin(rest - a[j]) + breeze * cos(a[j]))
            - 2.15 * speed[j]
            + 0.038 * sin(2 * pi * t * 0.4 + j * 2)
        )
        for m in range(6 * (j // 6), 6 * (j // 6) + 6):
            if m == j:
                continue
            delta = pts[j] - pts[m]
            d = delta.length
            if d < 0.81:
                torque += 3.8 * (0.81 - d) * delta.x / max(0.01, d)
        speed[j] += torque / 120
        a[j] += speed[j] / 120
        g.location = pts[j]
        g.rotation_euler.y = (
            a[j] * 0.66 + 0.115 * breeze + 0.015 * sin(2 * pi * t * 0.7 + j)
        )
        g.rotation_euler.x = -0.018 * sin(2 * pi * t * 0.4 + j)
        end = pts[j] + g.rotation_euler.to_matrix() @ Vector((0, 0, -0.53))
        mid = anchors[j].lerp(end, 0.51) + Vector(
            (0.39 * breeze - 0.14 * speed[j], 0.03 * sin(j + t * pi), -0.017)
        )
        for point, co in zip(c.data.splines[0].bezier_points, [anchors[j], mid, end]):
            point.co = co


poses = []
S.render.fps = 60
S.frame_end = 600
for step in range(-2400, 1200):
    tick(step / 120)
    if step >= 0 and step % 2 == 0:
        f = step // 2 + 1
        poses.append(
            [
                [
                    list(g.location),
                    list(g.rotation_euler),
                    [list(p.co) for p in c.data.splines[0].bezier_points],
                ]
                for g, c, *_ in rigs
            ]
        )
        if step % 6 == 0:
            for g, c, *_ in rigs:
                key(g, "location", f)
                key(g, "rotation_euler", f)
                for p in c.data.splines[0].bezier_points:
                    key(p, "co", f)
json.dump(poses, open("film/gentle.json", "w"))
b.ops.wm.save_as_mainfile(filepath=D + "Gentle Breeze.blend")
