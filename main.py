#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

Writes one caption-free funny image to the output location:
a hopeless red alarm clock, squashed flat under a blissfully
sleeping orange cat, screaming while banging a cymbal and
blowing a trumpet. The cat does not react at all.

Output contract (kit RULES.txt): the program writes one image
to /output/entry.png; the gate requires a whole PNG or JPEG,
at most 1 MiB and 1024x1024 pixels. The shipped entry.png is
a 1024x1024 PNG well under that size.

Destination resolution, in order:
  1. --output PATH   (a directory, or a file path ending .png)
  2. $MAKEFUN_OUTPUT_DIR/entry.png
  3. /output/entry.png
"""

import argparse
import os
import struct
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "entry.png")

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1024 * 1024  # kit gate: at most 1 MiB
EXPECTED_SIZE = (1024, 1024)  # kit gate: 1024x1024 pixels


def validate_png(data):
    """Check the shipped bytes really are a whole, in-gate PNG.

    Returns (width, height); raises ValueError with a plain
    reason when the signature, IHDR, dimensions, size cap or
    trailing IEND chunk do not check out, so a corrupt asset
    fails loudly here instead of silently at the gate.
    """
    if len(data) > MAX_BYTES:
        raise ValueError(f"image is {len(data)} bytes, over the 1 MiB gate")
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("image does not start with the PNG signature")
    # First chunk must be IHDR: length(4) type(4) width(4) height(4).
    if len(data) < 33 or data[12:16] != b"IHDR":
        raise ValueError("image has no IHDR chunk after the signature")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != EXPECTED_SIZE:
        raise ValueError(
            f"image is {width}x{height}, expected "
            f"{EXPECTED_SIZE[0]}x{EXPECTED_SIZE[1]}"
        )
    if b"IEND" not in data[-16:]:
        raise ValueError("image has no IEND chunk; file looks truncated")
    return width, height


def write_atomically(destination, data):
    """Write via a temp file in the same directory, then rename.

    A crash or a second run can never leave a half-written
    entry.png for the gate to reject.
    """
    parent = os.path.dirname(os.path.abspath(destination))
    os.makedirs(parent, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.chmod(tmp_path, 0o644)  # mkstemp is 0600; gate may run as another user
        os.replace(tmp_path, destination)
    except BaseException:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


def resolve_destination(cli_output):
    """Return the file path the image should be written to."""
    if cli_output:
        if cli_output.lower().endswith(".png"):
            return cli_output
        return os.path.join(cli_output, "entry.png")
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        return os.path.join(env_dir, "entry.png")
    return "/output/entry.png"


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Write the wake-the-cat entry image."
    )
    parser.add_argument("--output", default=None,
                        help="output directory, or .png file path")
    parser.add_argument("--input", default=None,
                        help="accepted for harness compatibility; unused")
    args = parser.parse_args(argv)

    if not os.path.isfile(SOURCE):
        print(f"error: shipped image not found: {SOURCE}", file=sys.stderr)
        return 1

    with open(SOURCE, "rb") as handle:
        data = handle.read()
    try:
        width, height = validate_png(data)
    except ValueError as exc:
        print(f"error: shipped image failed validation: {exc}",
              file=sys.stderr)
        return 1

    destination = resolve_destination(args.output)
    write_atomically(destination, data)
    print(f"wrote {destination} ({len(data)} bytes, {width}x{height} PNG)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
