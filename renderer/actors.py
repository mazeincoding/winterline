import functools
from math import sin
import numpy as np
from PIL import Image, ImageFilter, ImageDraw


def read(n):
    return Image.open("frames/" + n + ".png").convert("RGBA")


def bloom(im):
    a = np.array(im)
    p = a[:, :, :3].astype("f")
    l = (p.max(2) > 238) * (p.mean(2) > 120) * (a[:, :, 3] > 180)
    p = p * np.array([0.88, 0.94, 1.04])
    for r, g in [(4, 0.36), (14, 0.48), (38, 0.34)]:
        buf = Image.fromarray(np.uint8(a[:, :, :3] * l[:, :, None])).filter(
            ImageFilter.GaussianBlur(r)
        )
        p += g * np.array(buf)
    a[:, :, :3] = np.clip(p, 0, 255).astype("uint8")
    return Image.fromarray(a)


train = bloom(read("eveningTrain"))
walk = [bloom(read("evening%02d" % j)) for j in range(30)]
flight = [bloom(read("flight%02d" % j)) for j in range(24)]


def glow(im, x, y, r, c):
    g = Image.new("RGBA", (r * 2, r * 2))
    a = ImageDraw.Draw(g)
    for i in range(r, 0, -1):
        a.ellipse(
            (r - i, r - i, r + i, r + i), fill=(*c[:3], int(c[3] * (1 - i / r) ** 2))
        )
    im.alpha_composite(g, (int(x) - r, int(y) - r))


@functools.lru_cache(maxsize=120)
def lights(i):
    im = read("bulb%03d" % i).crop((0, 0, 1600, 72))
    a = np.asarray(im).astype(np.float32)
    rgb = a[:, :, :3]
    alpha = a[:, :, 3:] / 255
    energy = np.uint8(
        np.clip(
            rgb * alpha * np.maximum(0, (rgb.max(2, keepdims=True) - 120) / 135) ** 2,
            0,
            255,
        )
    )
    rays = Image.fromarray(energy)
    bloom = (
        np.array(rays.filter(ImageFilter.GaussianBlur(2.3))) * 0.32
        + np.array(rays.filter(ImageFilter.GaussianBlur(6))) * 0.21
    )
    b = bloom.max(2, keepdims=True) / 255
    transparent = alpha + (1 - alpha) * b
    out = (rgb * alpha + bloom * (1 - alpha * 0.8)) / np.maximum(0.001, transparent)
    a[:, :, :3] = np.clip(out, 0, 255)
    a[:, :, 3:] = np.round(transparent * 15) * 17
    return Image.fromarray(a.astype("uint8"))


def trainat(i):
    layer = Image.new("RGBA", (634, 236))
    for j in range(10):
        age = (j + i / 4) % 10
        u = 522 - age * 14
        v = 127 - 10 * age + 2 * sin(age * 0.6 + i * 0.15708)
        glow(
            layer, u, v, round(10 + age * 3), (215, 240, 255, int(217 * (1 - age / 10)))
        )
    layer.alpha_composite(train, (0, 112))
    glow(layer, 553, 153, 31, (255, 192, 87, 176))
    for j in range(4):
        glow(layer, 83 + j * 96, 166, 45, (255, 150, 33, 57))
    return layer


def stag(i):
    im = Image.new("RGBA", (296, 248))
    x = 158
    sh = Image.new("RGBA", im.size)
    a = ImageDraw.Draw(sh)
    a.ellipse((x - 122, 192, x + 43, 237), fill=(28, 42, 102, 98))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    sh = Image.new("RGBA", im.size)
    a = ImageDraw.Draw(sh)
    for phase, side in [(0, 1), (0.22, -1), (0.5, 1), (0.72, -1)]:
        v = (i / 30 + phase) % 1
        if v < 0.62:
            fx = x + side * 30 + 108 * (0.31 - v)
            fy = 219 + (3 if phase < 0.5 else -3)
            a.ellipse((fx - 9, fy - 3, fx + 9, fy + 3), fill=(31, 28, 63, 183))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2)))
    im.alpha_composite(walk[i % 30], (x - 122, 16))
    glow(im, x + 82, 82, 27, (255, 55, 22, 92))
    return im


def ride(i):
    im = Image.new("RGBA", (570, 225))
    im.alpha_composite(flight[i % 24], (90, 20))
    for j in range(10):
        a = (i * 80 / 24 + j * 8) % 80
        glow(
            im,
            115 - a,
            162 + int(5 * sin(j * 4) + a * 0.14),
            5,
            (255, 213, 94, int(237 * (1 - a / 80))),
        )
    return im


def radiance(img, power):
    a = np.array(img, dtype=np.float32)
    alpha = a[:, :, 3:] / 255
    v = a[:, :, :3]
    energy = np.clip((v.max(2, keepdims=True) - 151) / 95, 0, 1)
    lamps = Image.fromarray(np.uint8(v * energy * alpha))
    blur = np.zeros_like(v)
    for radius, factor in [(1.8, 0.34), (6, 0.32), (18, 0.19)]:
        blur += np.asarray(lamps.filter(ImageFilter.GaussianBlur(radius))) * np.float32(
            factor * power
        )
    m = blur.max(2, keepdims=True) / 255
    t = alpha + (1 - alpha) * m
    a[:, :, :3] = np.clip(
        (v * alpha + blur * (1 - 0.82 * alpha)) / np.maximum(t, 0.001), 0, 255
    )
    a[:, :, 3:] = np.clip(255 * t, 0, 255)
    return Image.fromarray(np.uint8(a))
