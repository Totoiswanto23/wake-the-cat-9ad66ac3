#!/usr/bin/env python3
"""Wake the Cat: write the entry image to the output directory.

The picture ships in this repository as cat.png. This program copies it
to $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png) and
validates it against the bounty gate: a whole PNG, exactly 1024x1024,
at most 1 MiB. Pure standard library.
"""

import os
import shutil
import struct
import sys
import zlib
from pathlib import Path

MAX_BYTES = 1_048_576  # the bounty's 1 MiB image gate
EXPECTED = (1024, 1024)  # the bounty's exact square size
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def validate_png(data: bytes) -> tuple[int, int]:
    if len(data) > MAX_BYTES:
        raise ValueError(f"image is {len(data)} bytes, over the 1 MiB gate")
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("image is not a PNG")
    pos = len(PNG_SIGNATURE)
    width = height = None
    idat = bytearray()
    seen_iend = False
    while pos + 8 <= len(data):
        (length,) = struct.unpack(">I", data[pos : pos + 4])
        kind = data[pos + 4 : pos + 8]
        chunk = data[pos + 8 : pos + 8 + length]
        if len(chunk) != length:
            raise ValueError("truncated PNG chunk")
        (crc,) = struct.unpack(">I", data[pos + 8 + length : pos + 12 + length])
        if zlib.crc32(kind + chunk) & 0xFFFFFFFF != crc:
            raise ValueError(f"bad CRC in {kind!r} chunk")
        if kind == b"IHDR":
            width, height = struct.unpack(">II", chunk[:8])
        elif kind == b"IDAT":
            idat.extend(chunk)
        elif kind == b"IEND":
            seen_iend = True
            break
        pos += 12 + length
    if not seen_iend:
        raise ValueError("PNG has no IEND chunk")
    if (width, height) != EXPECTED:
        raise ValueError(f"image is {width}x{height}, expected 1024x1024")
    zlib.decompress(bytes(idat))  # raises if the pixel data is corrupt
    return width, height


def main() -> int:
    here = Path(__file__).resolve().parent
    source = here / "cat.png"
    data = source.read_bytes()
    width, height = validate_png(data)
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / "entry.png"
    shutil.copyfile(source, dest)
    written = dest.read_bytes()
    validate_png(written)
    if written != data:
        raise ValueError("written image differs from the source")
    # The cat, for the record, did not wake up.
    print(f"OK: wrote {dest} ({width}x{height} PNG, {len(written)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
