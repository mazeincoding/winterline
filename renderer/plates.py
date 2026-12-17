from actors import read, bloom, radiance
from PIL import Image, ImageFilter
import numpy as np

n = 1600
h = 900
w = 8000
ratio = 1


def fit(im):
    return im


def even(x):
    return x


def closed(row, im):
    # Make periodic world geometry before lens effects. New Blender strips overlap both sides.
    if row < 2:
        w = [8000, 6400][row]
        out = Image.new("RGBA", (w, 900))
        out.paste(im, (0, 0))
        join = read("link%d" % row)
        for start, stop, dest in [(0, 700, w - 700), (700, 1200, 0)]:
            tile = join.crop((start, 0, stop, 900))
            u = np.arange(start, stop)
            weight = np.minimum(
                np.clip((u - 108) / 144, 0, 1), np.clip((1155 - u) / 240, 0, 1)
            )
            mask = Image.fromarray(
                np.uint8(255 * weight * weight * (3 - 2 * weight))[None, :]
            ).resize(tile.size)
            out.paste(tile, (dest, 0), mask)
        return out
    # 24 complete arches; the first half-vista is shared by both ends of the loop.
    q = 3180
    out = im.crop((0, 0, q, 900))
    a = im.crop((q, 0, q + 500, 900))
    u = np.arange(500)
    weight = np.clip((440 - u) / 290, 0, 1)
    out.paste(
        a,
        (0, 0),
        Image.fromarray(
            np.uint8(255 * weight * weight * (3 - 2 * weight))[None, :]
        ).resize(a.size),
    )
    return out.resize((3200, 900), Image.Resampling.LANCZOS)


def install(im, art, offset, left, right, feather):
    tile = read(art)
    x = np.arange(tile.width) + offset
    z = np.clip(np.minimum(x - left, right - x) / feather, 0, 1)
    z = z * z * (3 - 2 * z)
    im.paste(
        tile, (offset, 0), Image.fromarray(np.uint8(255 * z)[None, :]).resize(tile.size)
    )


def bake():
    full = Image.new("RGBA", (w, h * 4))
    for row, name in enumerate(["trail", "town", "range"]):
        im = closed(row, read(name))
        if row == 0:
            install(im, "noel", 1800, 2023, 2716, 63)
            install(im, "anchored", 3600, 3788, 7586, 76)
        if row == 1:
            install(im, "noParkTown", 3000, 3100, 6385, 117)
        if row == 2:
            track = bloom(im.crop((0, 580, 1600, 900)))
            full.paste(fit(track), (0, 3 * h + even(580 * ratio)))
            im.paste((0, 0, 0, 0), (0, 580, 3200, 900))
        # process wide render in overlapping pieces for lens glow
        if row == 0:
            a = np.array(im)
            # Distance to objects crossing the snow line preserves the silhouettes of lamps, trees and railings.
            y, x = np.mgrid[745:857, 0 : im.width]
            ground = np.clip(
                (y - 784 - 5 * np.sin(x * 0.021) - 3 * np.cos(x * 0.037)) / 39, 0, 1
            )
            ground = ground**2 * (3 - 2 * ground)
            mask = Image.fromarray(np.uint8(a[738:774, :, 3].max(0)[None, :]))
            mask = mask.resize((im.width, 36))
            thin = mask.filter(ImageFilter.MaxFilter(3)).filter(
                ImageFilter.GaussianBlur(1)
            )
            mask = Image.blend(
                thin,
                mask.filter(ImageFilter.MaxFilter(21)).filter(
                    ImageFilter.GaussianBlur(15)
                ),
                0.32,
            )
            objects = np.array(mask)[18].astype(float) / 255
            a[745:857, :, 3] = np.uint8(
                a[745:857, :, 3] * (ground + (1 - ground) * objects)
            )
            im = Image.fromarray(a)
        for x in range(0, im.width, 1600):
            width = min(im.width - x, 1600)
            y = min(144, x)
            piece = bloom(im.crop((x - y, 0, min(x + 1744, im.width), 900))).crop(
                (y, 0, y + width, 900)
            )
            if row == 1 or (row == 0 and x > 0):
                raw = im.crop((x, 0, x + width, 900))
                piece = Image.blend(raw, piece, 0.18 if x == 1600 else 0.38)
            if row == 1 and x == 3200:
                piece = radiance(piece, 1.92)
            if row == 1 and x == 4800:
                piece = radiance(piece, 1.15)
            if row == 0 and x in [1600, 3200, 4800, 6400]:
                piece = radiance(piece, 0.59)
            full.paste(fit(piece), (round(x * ratio), row * h))
    # Duplicate the approach exactly so the camera reset is invisible.
    for row, width in [(1, 4), (2, 2)]:
        full.paste(full.crop((0, row * h, n, (row + 1) * h)), (width * n, row * h))

    # Join the matching fir-lined shoulders around the retired stop.
    for row, cut, skip, period in [(0, 3904, 2000, 6000), (1, 3147, 1600, 4800)]:
        strip = full.crop((0, row * h, w, (row + 1) * h))
        start = cut - 120
        a = strip.crop((start, 0, cut, h))
        b = strip.crop((start + skip, 0, cut + skip, h))
        # Preserve opaque tree silhouettes in the overlap.
        blend = np.broadcast_to(np.linspace(0, 1, 120), (h, 120)).copy()
        l = np.asarray(a)[:, :, 3].astype(float) / 255
        r = np.asarray(b)[:, :, 3].astype(float) / 255
        blend = np.where(l > r + 0.2, 0, np.where(r > l + 0.2, 1, blend))
        strip.paste(
            Image.composite(b, a, Image.fromarray(np.uint8(blend * 255))), (start, 0)
        )
        strip.paste(strip.crop((cut + skip, 0, period + skip, h)), (cut, 0))
        strip.paste(strip.crop((0, 0, w - period, h)), (period, 0))
        full.paste(strip, (0, row * h))
    return full


if __name__ == "__main__":
    full = bake()
    for i, name in enumerate(["middle", "range", "bridge"], 1):
        full.crop((0, h * i, [0, 6400, 4800, 1600][i], h * (i + 1))).save(
            "film/" + name + ".png"
        )
    plate = full.crop((0, 0, 6000, 900))
    plate.paste((0, 0, 0, 0), (2020, 470, 2270, 750))
    plate.save("film/windfront.png")
