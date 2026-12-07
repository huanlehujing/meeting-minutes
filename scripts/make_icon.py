import struct
import zlib
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1] / "src" / "meeting_minutes" / "web" / "icons"
BG = (18, 24, 38)
FG = (231, 233, 238)


def _in_rounded_rect(x, y, x0, y0, x1, y1, radius):
    if not (x0 <= x <= x1 and y0 <= y <= y1):
        return False
    for cx, cy in ((x0 + radius, y0 + radius), (x1 - radius, y0 + radius),
                   (x0 + radius, y1 - radius), (x1 - radius, y1 - radius)):
        if (x < x0 + radius or x > x1 - radius) and (y < y0 + radius or y > y1 - radius):
            if x < x0 + radius and y < y0 + radius and (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2:
                return True
            if x > x1 - radius and y < y0 + radius and (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2:
                return True
            if x < x0 + radius and y > y1 - radius and (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2:
                return True
            if x > x1 - radius and y > y1 - radius and (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2:
                return True
            return False
    return True


def _foreground(x, y, s):
    cx = 0.5 * s
    # 麦克风主体（圆角胶囊）
    if _in_rounded_rect(x, y, cx - 0.085 * s, 0.24 * s, cx + 0.085 * s, 0.54 * s, 0.085 * s):
        return True
    # 下方 U 形弧
    r = ((x - cx) ** 2 + (y - 0.50 * s) ** 2) ** 0.5
    if y >= 0.50 * s and 0.19 * s <= r <= 0.245 * s:
        return True
    # 支杆
    if abs(x - cx) <= 0.03 * s and 0.55 * s <= y <= 0.74 * s:
        return True
    # 底座横线
    if abs(y - 0.75 * s) <= 0.028 * s and abs(x - cx) <= 0.16 * s:
        return True
    return False


def render(size, scale=2):
    big = size * scale
    rows = []
    for y in range(size):
        row = bytearray()
        for x in range(size):
            r_acc = g_acc = b_acc = 0
            for dy in range(scale):
                for dx in range(scale):
                    bx = x * scale + dx
                    by = y * scale + dy
                    color = FG if _foreground(bx, by, big) else BG
                    r_acc += color[0]
                    g_acc += color[1]
                    b_acc += color[2]
            n = scale * scale
            row += bytes((r_acc // n, g_acc // n, b_acc // n))
        rows.append(bytes(row))
    return rows


def write_png(path, size):
    raw = b"".join(b"\x00" + row for row in render(size))
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    path.write_bytes(png)


OUT_DIR.mkdir(parents=True, exist_ok=True)
for dim in (192, 512):
    write_png(OUT_DIR / f"icon-{dim}.png", dim)
    print(f"生成 {OUT_DIR / f'icon-{dim}.png'}")
