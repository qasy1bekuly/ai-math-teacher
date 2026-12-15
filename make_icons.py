import struct, zlib, math

def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v

def lerp(a, b, t):
    return a + (b - a) * t

def inside_rounded_rect(x, y, r=0.18):
    dx = max(abs(x - 0.5) - (0.5 - r), 0.0)
    dy = max(abs(y - 0.5) - (0.5 - r), 0.0)
    return dx * dx + dy * dy <= r * r

FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
}

def pixel_color(x, y):
    if not inside_rounded_rect(x, y):
        return (0, 0, 0, 0)

    t = clamp(x * 0.55 + y * 0.45)
    c1 = (59, 130, 246)
    c2 = (139, 92, 246)
    r = lerp(c1[0], c2[0], t)
    g = lerp(c1[1], c2[1], t)
    b = lerp(c1[2], c2[2], t)

    dx = x - 0.5
    dy = y - 0.28
    d = math.sqrt(dx * dx + dy * dy)
    if d < 0.6:
        k = (1 - d / 0.6) * 0.18
        r = lerp(r, 255, k)
        g = lerp(g, 255, k)
        b = lerp(b, 255, k)

    dxs = (x - 0.5) / 0.30
    dys = (y - 0.76) / 0.055
    if dxs * dxs + dys * dys <= 1:
        k = 0.18 * (1 - (dxs * dxs + dys * dys))
        r = lerp(r, 10, k)
        g = lerp(g, 20, k)
        b = lerp(b, 60, k)

    def in_base(x, y):
        if 0.42 <= y <= 0.60 and abs(x - 0.5) <= 0.19:
            return True
        if 0.60 < y <= 0.70:
            xx = (x - 0.5) / 0.19
            yy = (y - 0.60) / 0.10
            if xx * xx + yy * yy <= 1:
                return True
        return False

    if in_base(x, y):
        k = clamp((y - 0.42) / 0.28)
        r = lerp(248, 215, k)
        g = lerp(250, 222, k)
        b = lerp(252, 234, k)

    px0 = 0.5 - (12 * 0.011) / 2
    py0 = 0.525
    if 0.525 <= y <= 0.525 + 7 * 0.011 and px0 <= x <= px0 + 12 * 0.011:
        col_global = int((x - px0) / 0.011)
        row = int((y - py0) / 0.011)
        if 0 <= row < 7:
            if col_global < 5:
                ch = "A"
                col = col_global
            elif col_global < 7:
                ch = None
                col = None
            else:
                ch = "I"
                col = col_global - 7
            if ch and 0 <= col < 5 and FONT[ch][row][col] == "1":
                r, g, b = 30, 58, 138

    if abs(x - 0.5) / 0.33 + abs(y - 0.36) / 0.13 <= 1:
        r, g, b = 255, 255, 255

    if abs(y - 0.36) <= 0.006 and 0.5 <= x <= 0.82:
        r, g, b = 251, 191, 36
    if 0.36 <= y <= 0.62 and abs(x - 0.82) <= 0.008:
        r, g, b = 251, 191, 36
    if 0.62 <= y <= 0.72:
        halfw = 0.014 + (y - 0.62) / 0.10 * 0.016
        if abs(x - 0.82) <= halfw:
            r, g, b = 251, 191, 36

    if (x - 0.5) ** 2 + (y - 0.36) ** 2 <= 0.022 ** 2:
        r, g, b = 251, 191, 36

    def star(cx, cy, rad):
        return (abs(x - cx) + abs(y - cy)) <= rad

    if star(0.17, 0.20, 0.055):
        r, g, b = 255, 255, 255
    if star(0.83, 0.22, 0.045):
        r, g, b = 251, 191, 36
    if star(0.20, 0.80, 0.035):
        r, g, b = 255, 255, 255

    return (int(clamp(r, 0, 255)), int(clamp(g, 0, 255)), int(clamp(b, 0, 255)), 255)

def create_icon(size, filename):
    ss = 1 if size >= 512 else 2
    big = size * ss
    rows = []
    for oy in range(size):
        row = bytearray([0])
        for ox in range(size):
            sum_r = sum_g = sum_b = 0.0
            sum_a = 0.0
            for sy in range(ss):
                for sx in range(ss):
                    x = (ox * ss + sx + 0.5) / big
                    y = (oy * ss + sy + 0.5) / big
                    r, g, b, a = pixel_color(x, y)
                    af = a / 255.0
                    sum_r += r * af
                    sum_g += g * af
                    sum_b += b * af
                    sum_a += af
            n = ss * ss
            A = sum_a / n
            if A <= 0:
                row.extend((0, 0, 0, 0))
            else:
                R = sum_r / sum_a
                G = sum_g / sum_a
                B = sum_b / sum_a
                row.extend((int(clamp(R)), int(clamp(G)), int(clamp(B)), int(clamp(A * 255))))
        rows.append(bytes(row))
    raw = b"".join(rows)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    with open(filename, "wb") as f:
        f.write(png)
    print(f"Created {filename} ({len(png)} bytes)")

create_icon(192, "static/icon-192x192.png")
create_icon(512, "static/icon-512x512.png")