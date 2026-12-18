import os
import struct

# World's Worst Alarm Clock: Wake the Cat
# One caption-free image: the alarm clock tried a megaphone, cymbals and a
# bucket of water, failed completely, and got tucked into bed by the cat.
# The picture ships in this repo as entry.png; this program validates it
# against the gate (whole PNG, <= 1 MiB, <= 1024x1024) and copies it to
# the output directory. Stdlib only, no PIL dependency at run time.

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "entry.png")

MAX_BYTES = 1_048_576
MAX_SIDE = 1024


def png_dimensions(data):
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG file"
    length, ctype = struct.unpack(">I4s", data[8:16])
    assert ctype == b"IHDR" and length == 13, "bad PNG IHDR"
    return struct.unpack(">II", data[16:24])


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "entry.png")

    with open(SOURCE, "rb") as f:
        data = f.read()

    assert len(data) <= MAX_BYTES, "entry.png over 1 MiB"
    width, height = png_dimensions(data)
    assert width <= MAX_SIDE and height <= MAX_SIDE, "entry.png over 1024x1024"

    with open(dest, "wb") as f:
        f.write(data)
    os.chmod(dest, 0o644)


if __name__ == "__main__":
    main()
