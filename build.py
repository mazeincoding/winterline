"""Build the portable theme and optionally package video or render inputs."""

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

ROOT = Path(__file__).resolve().parent


def make_theme(seconds):
    if not 10 <= seconds <= 86400 or seconds % 5:
        raise ValueError("Use a multiple of five seconds from 10 to 86400")
    theme = json.loads((ROOT / "themes/theme.json").read_text())
    css = (ROOT / "themes/winterline.css").read_text()
    for i, stop in enumerate(["33.148148148%", "66.481481481%", "99.814814815%"]):
        if css.count(stop) != 2:
            raise ValueError("Camera and palette keyframes do not match")
        css = css.replace(stop, f"{100 * ((i + 1) * seconds - 5) / (3 * seconds):.9f}%")
    css = css.replace("2700s cubic", f"{seconds * 3}s cubic")
    theme["css"] = css.replace(
        "--winterline-video:winterline",
        f"--winterline-video:winterline;--winterline-seconds:{seconds}",
    )
    return json.dumps(theme, indent=2).encode()


def inputs():
    yield from (
        "film/" + n + ".png"
        for n in (
            "windfront",
            "middle",
            "range",
            "bridge",
            "stars",
            "aurora",
            "wish",
            "snow0",
            "snow1",
            "snow2",
        )
    )
    yield "film/gentle.json"
    yield "frames/eveningTrain.png"
    for name, count in [
        ("frames/bulb%03d.png", 120),
        ("frames/evening%02d.png", 30),
        ("frames/flight%02d.png", 24),
        ("frames/ride%02d.png", 40),
        ("film/soft%02d.png", 36),
        ("film/r%03d.png", 200),
    ]:
        for i in range(count):
            if name.startswith("film/r") and i % 5 == 0:
                continue
            yield name % i
    for name in (
        "trail",
        "town",
        "range",
        "link0",
        "link1",
        "noel",
        "anchored",
        "noParkTown",
    ):
        yield f"frames/{name}.png"


def archive(name, files):
    target = ROOT / "dist" / ("Winterline-" + name + ".zip")
    target.parent.mkdir(exist_ok=True)
    with ZipFile(target.with_suffix(".tmp"), "w") as z:
        for member, data in files.items():
            compression = (
                ZIP_STORED
                if member.endswith((".m4s", ".webp", ".mp4"))
                else ZIP_DEFLATED
            )
            z.writestr(
                "Winterline/" + member,
                data if isinstance(data, bytes) else (ROOT / data).read_bytes(),
                compress_type=compression,
            )
    target.with_suffix(".tmp").replace(target)
    with ZipFile(target) as z:
        if z.testzip():
            raise ValueError("Failed archive verification")
    digest = hashlib.sha256()
    with target.open("rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            digest.update(block)
    print(digest.hexdigest(), target.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--seconds",
        type=int,
        default=900,
        help="Time per scene, including the five-second camera move",
    )
    parser.add_argument("--video", action="store_true")
    parser.add_argument("--inputs", action="store_true")
    args = parser.parse_args()
    files = {
        "README.md": "docs/INSTALL.md",
        "winterline-festival.json": make_theme(args.seconds),
        "winterline-festival.webp": "themes/winterline.webp",
    }
    archive("Theme", files)
    if args.video:
        files.update(
            {
                "build_frontend.py": "installer/build_frontend.py",
                "winterline.css": "frontend/winterline.css",
                "winterline.js": "frontend/winterline.js",
                "VIDEO.md": "docs/VIDEO.md",
            }
        )
        for i in range(3):
            for file in [f"{i}-init.mp4"] + [f"{i}-{j}.m4s" for j in range(19)]:
                files["quarters/" + file] = "build/quarters/" + file
        archive("Video", files)
    if args.inputs:
        archive("Render-Inputs", {file: file for file in inputs()})
