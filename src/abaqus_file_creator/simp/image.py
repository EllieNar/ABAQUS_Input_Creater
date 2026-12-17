"""Small, dependency-free PNG reader for binary SIMP images."""

from __future__ import annotations

import struct
import zlib
from pathlib import Path


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def read_solid_mask(path: str | Path) -> list[list[bool]]:
    """Return a row-major mask where dark pixels are solid.

    Pixel alpha is ignored. Images are converted to luminance and pixels with
    luminance below 128 are treated as solid.
    """
    data = Path(path).read_bytes()
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("The input image must be a PNG file.")

    width = height = bit_depth = color_type = None
    compressed = bytearray()
    palette: list[tuple[int, int, int]] = []
    cursor = len(PNG_SIGNATURE)
    while cursor < len(data):
        if cursor + 8 > len(data):
            raise ValueError("The PNG file has an incomplete chunk header.")
        length = struct.unpack_from(">I", data, cursor)[0]
        kind = data[cursor + 4 : cursor + 8]
        start = cursor + 8
        end = start + length
        if end + 4 > len(data):
            raise ValueError("The PNG file has an incomplete chunk.")
        chunk = data[start:end]
        if kind == b"IHDR":
            if len(chunk) != 13:
                raise ValueError("The PNG header is invalid.")
            width, height, bit_depth, color_type, compression, filtering, interlace = struct.unpack(
                ">IIBBBBB", chunk
            )
            if compression != 0 or filtering != 0 or interlace != 0:
                raise ValueError("Only non-interlaced PNG images are supported.")
        elif kind == b"PLTE":
            if len(chunk) % 3:
                raise ValueError("The PNG palette is invalid.")
            palette = [tuple(chunk[i : i + 3]) for i in range(0, len(chunk), 3)]
        elif kind == b"IDAT":
            compressed.extend(chunk)
        elif kind == b"IEND":
            break
        cursor = end + 4

    if width is None or height is None or width == 0 or height == 0:
        raise ValueError("The PNG image dimensions are invalid.")
    channels_by_type = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
    if color_type not in channels_by_type or bit_depth not in (1, 2, 4, 8, 16):
        raise ValueError("The PNG color format is not supported.")
    if color_type in (2, 4, 6) and bit_depth < 8:
        raise ValueError("Truecolor PNG images must use 8-bit or 16-bit channels.")
    if color_type == 3 and not palette:
        raise ValueError("The indexed PNG image has no palette.")

    channels = channels_by_type[color_type]
    row_bytes = (width * channels * bit_depth + 7) // 8
    bytes_per_pixel = max(1, (channels * bit_depth + 7) // 8)
    raw = zlib.decompress(bytes(compressed))
    if len(raw) != height * (row_bytes + 1):
        raise ValueError("The PNG image data has an unexpected size.")

    rows: list[bytes] = []
    offset = 0
    prior = bytearray(row_bytes)
    for _ in range(height):
        filter_type = raw[offset]
        scan = bytearray(raw[offset + 1 : offset + 1 + row_bytes])
        offset += row_bytes + 1
        for i in range(row_bytes):
            left = scan[i - bytes_per_pixel] if i >= bytes_per_pixel else 0
            above = prior[i]
            upper_left = prior[i - bytes_per_pixel] if i >= bytes_per_pixel else 0
            if filter_type == 1:
                scan[i] = (scan[i] + left) & 255
            elif filter_type == 2:
                scan[i] = (scan[i] + above) & 255
            elif filter_type == 3:
                scan[i] = (scan[i] + ((left + above) // 2)) & 255
            elif filter_type == 4:
                p = left + above - upper_left
                distances = (abs(p - left), abs(p - above), abs(p - upper_left))
                predictor = (left, above, upper_left)[distances.index(min(distances))]
                scan[i] = (scan[i] + predictor) & 255
            elif filter_type != 0:
                raise ValueError(f"Unsupported PNG filter: {filter_type}.")
        rows.append(bytes(scan))
        prior = scan

    def samples(scan: bytes):
        if bit_depth == 8:
            return scan
        if bit_depth == 16:
            return [int.from_bytes(scan[i : i + 2], "big") >> 8 for i in range(0, len(scan), 2)]
        mask = (1 << bit_depth) - 1
        values = []
        for byte in scan:
            for shift in range(8 - bit_depth, -1, -bit_depth):
                values.append((byte >> shift) & mask)
        return values

    solid: list[list[bool]] = []
    scale = 255 if bit_depth == 8 or bit_depth == 16 else (1 << bit_depth) - 1
    for scan in rows:
        values = samples(scan)
        row: list[bool] = []
        for x in range(width):
            if color_type == 0:
                luminance = values[x] * 255 / scale
            elif color_type == 3:
                index = values[x]
                if index >= len(palette):
                    raise ValueError("The PNG image references a missing palette entry.")
                red, green, blue = palette[index]
                luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue
            else:
                base = x * channels
                red, green, blue = values[base : base + 3] if color_type in (2, 6) else (values[base],) * 3
                luminance = (0.2126 * red + 0.7152 * green + 0.0722 * blue) * 255 / scale
            row.append(luminance < 128)
        solid.append(row)
    return solid
