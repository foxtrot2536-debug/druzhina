# pixlib.py — mini bibliothèque pixel art 100% stdlib (encodeur PNG + helpers iso)
# Utilisée par gen_assets.py et gen_map.py pour produire les assets du prototype P0.
import zlib, struct, os, math, random

def write_png(path, w, h, px):
    """px : liste de h lignes, chaque ligne = liste de w tuples (r,g,b,a)."""
    raw = bytearray()
    for row in px:
        raw.append(0)  # filtre None
        for p in row:
            raw += bytes((p[0] & 255, p[1] & 255, p[2] & 255, p[3] & 255))
    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    ihdr = struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)  # 8 bits RGBA
    data = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', zlib.compress(bytes(raw), 9)) + chunk(b'IEND', b''))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)

def read_png(path):
    """Décodeur PNG minimal (8 bits RGBA, non entrelacé) -> Img. Pour les previews."""
    with open(path, 'rb') as f:
        data = f.read()
    assert data[:8] == b'\x89PNG\r\n\x1a\n'
    pos = 8
    w = h = None
    idat = b''
    while pos < len(data):
        ln = struct.unpack('>I', data[pos:pos+4])[0]
        typ = data[pos+4:pos+8]
        chunk = data[pos+8:pos+8+ln]
        if typ == b'IHDR':
            w, h, bd, ct = struct.unpack('>IIBB', chunk[:10])
            assert bd == 8 and ct == 6, 'RGBA 8 bits seulement'
        elif typ == b'IDAT':
            idat += chunk
        elif typ == b'IEND':
            break
        pos += 12 + ln
    raw = zlib.decompress(idat)
    img = Img(w, h)
    bpp = 4
    stride = w * bpp
    prev = bytearray(stride)
    off = 0
    for y in range(h):
        filt = raw[off]; off += 1
        line = bytearray(raw[off:off+stride]); off += stride
        if filt == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i-bpp]) & 255
        elif filt == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif filt == 3:
            for i in range(stride):
                a = line[i-bpp] if i >= bpp else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif filt == 4:
            for i in range(stride):
                a = line[i-bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i-bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p-a), abs(p-b), abs(p-c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        prev = line
        for x in range(w):
            img.px[y][x] = (line[x*4], line[x*4+1], line[x*4+2], line[x*4+3])
    return img

CLEAR = (0, 0, 0, 0)

class Img:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = [[CLEAR] * w for _ in range(h)]

    def set(self, x, y, c):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h and c[3] > 0:
            self.px[y][x] = (c[0], c[1], c[2], c[3])

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.px[int(y)][int(x)]
        return CLEAR

    def rect(self, x0, y0, x1, y1, c):
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1):
                self.set(x, y, c)

    def disc(self, cx, cy, r, c):
        r2 = r * r
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r2:
                    self.set(x, y, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                if ((x - cx) / max(rx, 0.5)) ** 2 + ((y - cy) / max(ry, 0.5)) ** 2 <= 1:
                    self.set(x, y, c)

    def line(self, x0, y0, x1, y1, c, th=2.0):
        steps = max(int(abs(x1 - x0)), int(abs(y1 - y0)), 1)
        for i in range(steps + 1):
            t = i / steps
            self.disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, th / 2.0, c)

    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        y0, y1 = int(math.floor(min(ys))), int(math.ceil(max(ys)))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % n]
                if (ay <= y < by) or (by <= y < ay):
                    xs.append(ax + (y - ay) * (bx - ax) / (by - ay))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for x in range(int(math.ceil(xs[i])), int(math.floor(xs[i + 1])) + 1):
                    self.set(x, y, c)

    def tri(self, p0, p1, p2, c):
        self.poly([p0, p1, p2], c)

    def bake_outline(self, c=(30, 20, 12, 255)):
        """Contour sombre de 1 px autour des pixels opaques (règle de lisibilité Z1)."""
        src = self.px
        out = [row[:] for row in src]
        for y in range(self.h):
            for x in range(self.w):
                if src[y][x][3] == 0:
                    hit = False
                    for dx, dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < self.w and 0 <= ny < self.h and src[ny][nx][3] > 0:
                            hit = True
                            break
                    if hit:
                        out[y][x] = c
        self.px = out

    def mirror_h(self):
        self.px = [list(reversed(r)) for r in self.px]

    def crop(self, x0, y0, w, h):
        img = Img(w, h)
        for y in range(h):
            for x in range(w):
                img.px[y][x] = self.get(x0 + x, y0 + y)
        return img

    def scale(self, f):
        img = Img(self.w * f, self.h * f)
        for y in range(img.h):
            for x in range(img.w):
                img.px[y][x] = self.px[y // f][x // f]
        return img

    def paste(self, other, ox, oy):
        for y in range(other.h):
            for x in range(other.w):
                self.set(ox + x, oy + y, other.px[y][x])

    def bbox(self):
        xs, ys = [], []
        for y in range(self.h):
            for x in range(self.w):
                if self.px[y][x][3] > 0:
                    xs.append(x); ys.append(y)
        if not xs:
            return None
        return min(xs), min(ys), max(xs), max(ys)

    def save(self, path):
        write_png(path, self.w, self.h, self.px)

# ---------- helpers isométriques (tuile 64x32) ----------
EX = (32, 16)   # vecteur +x d'une tuile
EY = (-32, 16)  # vecteur +y d'une tuile

def tile_to_world(tx, ty):
    return (tx - ty) * 32, (ty + tx) * 16  # coin NORD de la tuile

def tile_diamond(img, ox, oy, base, speckles=(), density=0.22, seed=0):
    rnd = random.Random(seed)
    for y in range(32):
        l = (32 - 2 * y) if y <= 16 else (2 * y - 32)
        r = 64 - l
        for x in range(l, r):
            c = base
            if speckles and rnd.random() < density:
                c = rnd.choice(speckles)
            img.set(ox + x, oy + y, c)
    edge = (0, 0, 0, 46)
    img.line(ox + 32, oy, ox + 64, oy + 16, edge, 1)
    img.line(ox + 64, oy + 16, ox + 32, oy + 32, edge, 1)
    img.line(ox + 32, oy + 32, ox, oy + 16, edge, 1)
    img.line(ox, oy + 16, ox + 32, oy, edge, 1)

def iso_footprint(px, py, w, d):
    """Renvoie p0(N),p1(E),p2(S),p3(O) du losange d'empreinte w x d tuiles, coin N en (px,py)."""
    p0 = (px, py)
    p1 = (px + w * EX[0], py + w * EX[1])
    p2 = (px + (w - d) * EX[0], py + (w + d) * EX[1])
    p3 = (px - d * EX[0], py + d * EX[1])
    return p0, p1, p2, p3

def iso_box(img, px, py, w, d, h, top_c, left_c, right_c):
    """Boîte iso : renvoie p0..p3 (niveau sol). Murs de hauteur h, toit plat en top_c."""
    p0, p1, p2, p3 = iso_footprint(px, py, w, d)
    img.poly([p3, p2, (p2[0], p2[1] - h), (p3[0], p3[1] - h)], left_c)     # face SO
    img.poly([p1, p2, (p2[0], p2[1] - h), (p1[0], p1[1] - h)], right_c)    # face SE
    img.poly([(p0[0], p0[1] - h), (p1[0], p1[1] - h), (p2[0], p2[1] - h), (p3[0], p3[1] - h)], top_c)
    return p0, p1, p2, p3

def gable_roof(img, p0, p1, p2, p3, h, rh, c_ne, c_sw):
    m_w = ((p0[0] + p3[0]) / 2, (p0[1] + p3[1]) / 2)
    m_e = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
    ra = (m_w[0], m_w[1] - h - rh)
    rb = (m_e[0], m_e[1] - h - rh)
    img.poly([(p0[0], p0[1] - h), (p1[0], p1[1] - h), rb, ra], c_ne)
    img.poly([(p3[0], p3[1] - h), (p2[0], p2[1] - h), rb, ra], c_sw)
    img.line(ra[0], ra[1], rb[0], rb[1], (40, 26, 14, 255), 2)

def tent_roof(img, p0, p1, p2, p3, h, rh, cA, cB):
    cx = (p0[0] + p1[0] + p2[0] + p3[0]) / 4
    cy = (p0[1] + p1[1] + p2[1] + p3[1]) / 4 - h - rh
    img.poly([(p0[0], p0[1] - h), (p1[0], p1[1] - h), (cx, cy)], cA)
    img.poly([(p3[0], p3[1] - h), (p2[0], p2[1] - h), (cx, cy)], cB)
    return cx, cy

def dome(img, cx, cy, r):
    """Dôme doré + croix orthodoxe."""
    img.disc(cx, cy, r, (212, 175, 55, 255))
    img.disc(cx, cy - r + 2, max(r // 2, 1), (243, 208, 96, 255))
    img.rect(cx - 1, cy - 2 * r - 4, cx, cy - 2 * r + 2, (212, 175, 55, 255))
    img.rect(cx - 3, cy - 2 * r - 1, cx + 2, cy - 2 * r, (212, 175, 55, 255))
