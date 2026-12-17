from pathlib import Path
import struct

out = Path("build/quarters")
out.mkdir(parents=True, exist_ok=True)
for i in range(3):
    f = Path(f"film/slow{i}.mp4")
    if not f.exists():
        raise FileNotFoundError(f)
    s = f.read_bytes()
    p = 0
    moofs = []
    end = None
    while p + 8 <= len(s):
        size, tag = struct.unpack_from(">I4s", s, p)
        if size < 8 or p + size > len(s):
            break
        if tag == b"moof":
            moofs.append(p)
        if tag == b"mdat":
            end = p + size
        p += size
    print(i, len(moofs), s[s.index(b"avcC") + 4 : s.index(b"avcC") + 8].hex())
    if (
        len(moofs) != 95
        or end is None
        or s[s.index(b"avcC") + 5 : s.index(b"avcC") + 8].hex() != "4d402a"
    ):
        raise ValueError(f"Expected 95 one-second Main 4.2 fragments in {f}")
    init = s[: moofs[0]]
    (out / f"{i}-init.mp4").write_bytes(init)
    moofs.append(end)
    for j in range(19):
        (out / f"{i}-{j}.m4s").write_bytes(s[moofs[5 * j] : moofs[5 * j + 5]])
