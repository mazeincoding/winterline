"""Build an optional Winterline frontend from an installed Windows T3 Code client.
Uses Python 3.9+ standard library only. Does not launch T3 or grant trust.
"""

from pathlib import Path
import argparse, json, os, shutil, struct


def build(resources, target, package):
    if target.exists():
        raise SystemExit(
            "Output folder already exists. Choose a new folder with --out."
        )
    parts = [f"{i}-{j}.m4s" for i in range(3) for j in range(19)]
    parts += [f"{i}-init.mp4" for i in range(3)]
    for name in parts:
        if not (package / "quarters" / name).is_file():
            raise SystemExit("Missing video segment " + name)
    archive = resources / "server.asar"
    with archive.open("rb") as f:
        _, length, _, size = struct.unpack("<4I", f.read(16))
        if not 0 < size < length < 64 * 1024 * 1024:
            raise SystemExit("Unsupported archive layout")
        folder = json.loads(f.read(size))
        for sub in ["apps", "server", "dist", "client"]:
            folder = folder["files"][sub]

        def extract(folder, dest):
            dest.mkdir(parents=True, exist_ok=False)
            for name, info in folder["files"].items():
                if name in (".", "..") or any(c in name for c in "/\\:") or not name:
                    raise ValueError("Unsafe archive entry")
                path = dest / name
                if "files" in info:
                    extract(info, path)
                else:
                    if "offset" not in info:
                        raise ValueError("Unsupported linked or unpacked client")
                    f.seek(8 + length + int(info["offset"]))
                    data = f.read(info["size"])
                    if len(data) != info["size"]:
                        raise ValueError("Incomplete client")
                    path.write_bytes(data)

        extract(folder, target)
    index = target / "index.html"
    html = index.read_bytes()
    if html.count(b"</head>") != 1:
        raise ValueError("Unsupported frontend")
    for file in ("winterline.css", "winterline.js"):
        shutil.copyfile(package / file, target / file)
    (target / "quarters").mkdir()
    for file in parts:
        shutil.copyfile(package / "quarters" / file, target / "quarters" / file)
    index.write_bytes(
        html.replace(
            b"</head>",
            b'<link rel="stylesheet" href="/winterline.css">\n<script defer src="/winterline.js"></script>\n</head>',
        )
    )
    print("Local frontend created. In T3, select this folder if you trust the code:")
    print(target)


if __name__ == "__main__":
    app = Path(os.environ["LOCALAPPDATA"])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--resources", type=Path, default=app / "Programs/t3code/resources"
    )
    parser.add_argument(
        "--out", type=Path, default=app / "Winterline-Festival/Frontend"
    )
    args = parser.parse_args()
    build(args.resources.resolve(), args.out.resolve(), Path(__file__).resolve().parent)
