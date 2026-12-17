import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from christmaslib import *

pink = "ff1178:5"
aqua = "04edff:5"
amber = "ffa300:5"
rasp = "b10752"
violet = "431659"


def circ(g, r, y, w, c):
    line(g, [(r * sin(a * pi / 36), y, r * cos(a * pi / 36)) for a in range(73)], w, c)


def loop(o):
    for layer in o.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = "LINEAR"
                    fc.modifiers.new("CYCLES")


g = group("North Star wheel", (104.9, 2, 6.9), base)
for r, c, w in [
    (4.61, pink, 0.039),
    (4.46, gold, 0.069),
    (4.28, aqua, 0.028),
    (3.36, pink, 0.021),
    (1.54, gold, 0.052),
    (0.97, aqua, 0.041),
]:
    circ(g, r, 0, w, c)
circ(g, 4.52, 0.42, 0.09, violet)
for i in range(12):
    a = 2 * pi * i / 12

    def pt(r, offset=0, y=0):
        return (r * sin(a + offset), y, r * cos(a + offset))

    for j in [-1, 1]:
        rod(g, pt(0.22, 0, 0.39), pt(4.5, j * pi / 12, 0.05), 0.036, "c94c84")
        rod(g, pt(3.35, 0, 0), pt(4.45, j * pi / 12), 0.03, gold)
        rod(g, pt(0.53, 0, -0.08), pt(1.54, j * pi / 12, -0.08), 0.035, sun)
    rod(g, (0, 0, 0), pt(4.52), 0.048, "35416a")
    for k in range(9):
        ball(g, pt(1.6 + 0.328 * k, 0, -0.055), 0.047, white if k % 2 else aqua, 10)
    for k in range(6):
        ball(g, pt(4.48, k * pi / 36, -0.09), 0.065, white, 10)
    car = group("Lantern gondola", pt(4.54, 0, -0.136), g)
    rod(car, (0, 0, 0), (0, -0.39, 0), 0.062, gold)
    cone(car, (0, -0.39, -0.64), 0.33, 0.31, 0.423, rasp, 12)
    cone(car, (0, -0.39, -0.492), 0.059, 0.44, 0.44, amber)
    cone(car, (0, -0.39, -0.321), 0.289, 0.352, 0.352, "ffbd4a:3", 12)
    for j in range(6):
        rod(
            car,
            (0.35 * sin(j * pi / 3), -0.39 + 0.35 * cos(j * pi / 3), -0.5),
            (0.35 * sin(j * pi / 3), -0.39 + 0.35 * cos(j * pi / 3), -0.15),
            0.026,
            ink,
        )
    cone(car, (0, -0.39, -0.116), 0.19, 0.47, 0.093, rasp, 12)
    cone(car, (0, -0.39, -0.194), 0.043, 0.46, 0.467, pink)
    for f, v in [(1, 0), (961, -2 * pi)]:
        car.rotation_euler.y = v
        key(car, "rotation_euler", f)
    loop(car)
for f, v in [(1, 0), (961, 2 * pi)]:
    g.rotation_euler.y = v
    key(g, "rotation_euler", f)
loop(g)
ball(g, (0, -0.19, 0), (0.715, 0.21, 0.715), "ad1743")
star(g, 0, -0.415, 0, 0.67, white)
L = lamp(None, (104, -7, 11), "feb4b8", 780, 6, "AREA")
aim(L, (105, 2, 6))
cam.location.x = 104.9
cam.location.z += (6.9 * ct + 2 * st) / ct - 6.8
cam.data.ortho_scale = 11.6
S.render.resolution_x = S.render.resolution_y = 580
S.cycles.samples = 6
b.ops.wm.save_as_mainfile(filepath=D + "ride.blend")
for j in range(40):
    S.frame_set(1 + j * 2)
    S.render.filepath = D + "frames/ride%02d.png" % j
    b.ops.render.render(write_still=True)
