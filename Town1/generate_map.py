"""Procedural fantasy town map: Ashenford. 3000x4800 px = 10x16 in @ 300 dpi."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage

W, H = 3000, 4800
SEED = 11
rng = random.Random(SEED)
np.random.seed(SEED)

PARCH = (234, 220, 188)
PARCH_LIGHT = PARCH
INK = (54, 38, 27)
INK_SOFT = (104, 82, 62)
WATER = PARCH
WATER_DARK = (110, 98, 84)
ROOFS = [PARCH]
STONE = PARCH
TREE = [PARCH]
FIELDS = [PARCH]

FD = "/usr/share/fonts/truetype/freefont/"
def font(name, size):
    return ImageFont.truetype(FD + name, size)

# ---------------------------------------------------------------- helpers
def catmull(pts, seg=30):
    out = []
    p = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for s in range(seg):
            t = s / seg
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    out.append(pts[-1])
    return out

def wobbly(a, b, bend=0.15, n=3):
    """Curved path from a to b with a few random bends."""
    pts = [a]
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    nx, ny = -dy / (L + 1e-9), dx / (L + 1e-9)
    for i in range(1, n + 1):
        t = i / (n + 1)
        off = rng.uniform(-bend, bend) * L
        pts.append((a[0] + dx * t + nx * off, a[1] + dy * t + ny * off))
    pts.append(b)
    return catmull(pts, 25)

def offset_poly(pts, d):
    out = []
    for i in range(len(pts)):
        a = pts[max(i - 1, 0)]; b = pts[min(i + 1, len(pts) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) + 1e-9
        out.append((pts[i][0] - dy / L * d, pts[i][1] + dx / L * d))
    return out

def densify(poly, step=5, closed=True):
    pts = poly + ([poly[0]] if closed else [])
    out = []
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(L / step))
        for i in range(n):
            t = i / n
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out

def rect_poly(cx, cy, a, b, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(cx + ca * x - sa * y, cy + sa * x + ca * y) for x, y in ((-a, -b), (a, -b), (a, b), (-a, b))]

def mask_img():
    return Image.new("L", (W, H), 0)

def arr(m):
    return np.array(m) > 0

# ---------------------------------------------------------------- layout
CX, CY = 1450, 2480
RX, RY = 1000, 1260
N = 20
wall = []
for i in range(N):
    a = 2 * math.pi * i / N
    j = rng.uniform(0.93, 1.05)
    wall.append((CX + RX * math.cos(a) * j, CY + RY * math.sin(a) * j))
GATES = {"East": 0, "South": 5, "West": 10, "North": 15}
gate_pts = {k: wall[v] for k, v in GATES.items()}

river = catmull([(880, 380), (1330, 1080), (1880, 1680), (2150, 2280), (2060, 2900), (2340, 3550), (2000, 4200), (1760, 4820)], 40)
brook = catmull([(2980, 1080), (2600, 1330), (2230, 1480), (1960, 1740)], 30)

PLAZA = (1450, 2470)
KEEP = (1000, 1700)
TEMPLE = (1180, 2990)
MILL = (2235, 3900)

# boxes reserved for map furniture
CARTOUCHE = (430, 170, 2570, 560)
LEGEND = (160, 3740, 1080, 4640)
COMPASS = (2560, 4320, 230)

# ---------------------------------------------------------------- roads
main_roads = []
inner_roads = []
for k, g in gate_pts.items():
    inner_roads.append(("main", wobbly(PLAZA, g, 0.06, 2)))
keep_gate = (KEEP[0] + 150, KEEP[1] + 170)
inner_roads.append(("main", wobbly(PLAZA, keep_gate, 0.08, 2)))
ring = []
for i in range(N):
    x, y = wall[i]
    ring.append((CX + (x - CX) * 0.84, CY + (y - CY) * 0.84))
ring_path = catmull(ring + ring[:3], 12)[: 12 * (N + 1)]
inner_roads.append(("minor", ring_path))
# cross streets
for _ in range(9):
    i = rng.randrange(len(ring_path))
    a = ring_path[i]
    road = rng.choice([r for t, r in inner_roads if t == "main"])
    b = road[int(len(road) * rng.uniform(0.3, 0.7))]
    inner_roads.append(("minor", wobbly(a, b, 0.1, 2)))
# short lanes
for _ in range(14):
    road = rng.choice([r for _, r in inner_roads])
    a = road[rng.randrange(len(road))]
    ang = rng.uniform(0, 2 * math.pi)
    L = rng.uniform(150, 320)
    b = (a[0] + math.cos(ang) * L, a[1] + math.sin(ang) * L)
    if ((b[0] - CX) / RX) ** 2 + ((b[1] - CY) / RY) ** 2 < 0.7:
        inner_roads.append(("lane", wobbly(a, b, 0.1, 1)))

outer_roads = [
    wobbly(gate_pts["North"], (1380, -40), 0.06, 3),
    wobbly(gate_pts["East"], (3040, 2250), 0.06, 3),
    wobbly(gate_pts["South"], (1240, 4840), 0.05, 3),
    wobbly(gate_pts["West"], (-40, 2760), 0.06, 3),
]
# farm tracks branching off
for road, n in ((outer_roads[3], 2), (outer_roads[0], 1), (outer_roads[2], 2), (outer_roads[1], 1)):
    for _ in range(n):
        a = road[int(len(road) * rng.uniform(0.45, 0.8))]
        ang = math.atan2(road[-1][1] - road[0][1], road[-1][0] - road[0][0]) + rng.choice([-1, 1]) * rng.uniform(1.0, 1.6)
        L = rng.uniform(500, 800)
        b = (a[0] + math.cos(ang) * L, a[1] + math.sin(ang) * L)
        outer_roads.append(wobbly(a, b, 0.12, 2))
outer_roads.append(wobbly((1640, 4300), MILL, 0.05, 1))

ROAD_W = {"main": 46, "minor": 32, "lane": 22}
_rv = Image.new("L", (W, H), 0); _d = ImageDraw.Draw(_rv)
_d.line(river, fill=255, width=230, joint="curve"); _d.line(brook, fill=255, width=120, joint="curve")
_rv = np.array(_rv) > 0
def split_dry(path):
    runs, cur = [], []
    for x, y in path:
        xi, yi = int(min(max(x, 0), W - 1)), int(min(max(y, 0), H - 1))
        if _rv[yi, xi]:
            if len(cur) > 4: runs.append(cur)
            cur = []
        else:
            cur.append((x, y))
    if len(cur) > 4: runs.append(cur)
    return runs
inner_roads = [(t, r) for t, r in inner_roads if t == "main"] + [(t, rr) for t, r in inner_roads if t != "main" for rr in split_dry(r)]
outer_roads = outer_roads[:4] + [rr for r in outer_roads[4:-1] for rr in split_dry(r)] + outer_roads[-1:]

# ---------------------------------------------------------------- masks
inside = mask_img(); ImageDraw.Draw(inside).polygon(wall, fill=255)
inside_a = arr(inside)
inside_shrunk = ndimage.binary_erosion(inside_a[::4, ::4], iterations=12)
inside_shrunk = np.kron(inside_shrunk, np.ones((4, 4), bool))[:H, :W]

road_c = mask_img(); d = ImageDraw.Draw(road_c)
road_w = mask_img(); dw = ImageDraw.Draw(road_w)
for t, r in inner_roads:
    d.line(r, fill=255, width=3)
    dw.line(r, fill=255, width=ROAD_W[t] + 18, joint="curve")
for r in outer_roads:
    d.line(r, fill=255, width=3)
    dw.line(r, fill=255, width=58, joint="curve")
road_dist, road_idx = ndimage.distance_transform_edt(~arr(road_c), return_indices=True)

river_m = mask_img(); dr = ImageDraw.Draw(river_m)
dr.line(river, fill=255, width=200, joint="curve")
dr.line(brook, fill=255, width=100, joint="curve")
river_a = arr(river_m)

special = mask_img(); ds = ImageDraw.Draw(special)
ds.ellipse([PLAZA[0] - 210, PLAZA[1] - 190, PLAZA[0] + 210, PLAZA[1] + 190], fill=255)
ds.ellipse([KEEP[0] - 280, KEEP[1] - 280, KEEP[0] + 280, KEEP[1] + 280], fill=255)
ds.ellipse([TEMPLE[0] - 230, TEMPLE[1] - 200, TEMPLE[0] + 230, TEMPLE[1] + 200], fill=255)
ds.ellipse([MILL[0] - 130, MILL[1] - 110, MILL[0] + 130, MILL[1] + 110], fill=255)
wall_line = mask_img(); ImageDraw.Draw(wall_line).line(wall + [wall[0]], fill=255, width=110)

blocked = arr(road_w) | river_a | arr(special) | arr(wall_line)
buildable_in = inside_shrunk & ~blocked

furniture = mask_img(); df = ImageDraw.Draw(furniture)
df.rectangle([CARTOUCHE[0] - 40, CARTOUCHE[1] - 40, CARTOUCHE[2] + 40, CARTOUCHE[3] + 40], fill=255)
df.rectangle([LEGEND[0] - 40, LEGEND[1] - 40, LEGEND[2] + 40, LEGEND[3] + 40], fill=255)
cx_, cy_, cr_ = COMPASS
df.ellipse([cx_ - cr_ - 60, cy_ - cr_ - 60, cx_ + cr_ + 60, cy_ + cr_ + 60], fill=255)
df.rectangle([0, 0, W, 150], fill=255); df.rectangle([0, H - 150, W, H], fill=255)
df.rectangle([0, 0, 150, H], fill=255); df.rectangle([W - 150, 0, W, H], fill=255)
furn_a = arr(furniture)

town_buffer = ndimage.binary_dilation(inside_a[::4, ::4], iterations=26)
town_buffer = np.kron(town_buffer, np.ones((4, 4), bool))[:H, :W]

# forest / hills zones (quarter res noise)
h4, w4 = H // 4, W // 4
noise = ndimage.gaussian_filter(np.random.rand(h4, w4), 22)
noise = (noise - noise.min()) / (noise.max() - noise.min())
yy, xx = np.mgrid[0:h4, 0:w4] * 4
def blob(x, y, sx, sy):
    return np.exp(-(((xx - x) / sx) ** 2 + ((yy - y) / sy) ** 2))
fw = blob(380, 1250, 420, 700) + blob(2700, 3150, 380, 520) + blob(520, 3650, 480, 330) + blob(2700, 1750, 300, 260) * 0.8
forest4 = (fw * 0.9 + noise * 0.55) > 0.82
forest_a = np.kron(forest4, np.ones((4, 4), bool))[:H, :W]
forest_a &= ~town_buffer & ~(road_dist < 55) & ~ndimage.binary_dilation(river_a[::4, ::4], iterations=10).repeat(4, 0).repeat(4, 1)[:H, :W] & ~furn_a

# ---------------------------------------------------------------- elevation (feet)
ELEV_MIN, ELEV_MAX, CI = 8000, 8300, 25
_wc = Image.new("L", (w4, h4), 0); _dw = ImageDraw.Draw(_wc)
_dw.line([(x / 4, y / 4) for x, y in river], fill=255, width=30)
_dw.line([(x / 4, y / 4) for x, y in brook], fill=255, width=10)
dwat = ndimage.distance_transform_edt(~(np.array(_wc) > 0)) * 4
_n2 = ndimage.gaussian_filter(np.random.RandomState(3).rand(h4, w4), 40)
_n2 = (_n2 - _n2.min()) / (_n2.max() - _n2.min())
PEAK0 = (2470, 860)
f = (0.55 * (1 - np.exp(-dwat / 900)) + 1.0 * blob(PEAK0[0], PEAK0[1], 430, 300)
     + 0.35 * blob(KEEP[0], KEEP[1], 330, 330) + 0.25 * blob(450, 4150, 500, 420) + 0.18 * _n2)
f *= (1 - np.exp(-dwat / 120))            # valley floor = river level
f = ndimage.gaussian_filter(f, 3)
ELEV = ELEV_MIN + (ELEV_MAX - ELEV_MIN) * (f - f.min()) / (f.max() - f.min())
_pk = np.unravel_index(np.argmax(ELEV), ELEV.shape)
PEAK = (_pk[1] * 4, _pk[0] * 4)
def elev_at(x, y):
    return ELEV[min(int(y) // 4, h4 - 1), min(int(x) // 4, w4 - 1)]

HILLS = (1800, 560, 2900, 1450)
_hz = np.zeros((h4, w4), bool); _hz[HILLS[1] // 4:HILLS[3] // 4, HILLS[0] // 4:HILLS[2] // 4] = True
hills_a = np.kron((ELEV > 8190) & _hz, np.ones((4, 4), bool))[:H, :W] & ~furn_a & ~river_a
forest_a &= ~hills_a

field_zone = ~town_buffer & ~forest_a & ~hills_a & ~(road_dist < 42) & ~ndimage.binary_dilation(river_a, iterations=6) & ~furn_a

# ---------------------------------------------------------------- canvas
img = Image.new("RGB", (W, H), PARCH)
draw = ImageDraw.Draw(img)

# fields
def hatch_poly(poly, color, ang, spacing):
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
    x0, y0, x1, y1 = int(min(xs)), int(min(ys)), int(max(xs)) + 1, int(max(ys)) + 1
    layer = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    diag = math.hypot(x1 - x0, y1 - y0)
    ca, sa = math.cos(ang), math.sin(ang)
    mx, my = (x1 - x0) / 2, (y1 - y0) / 2
    k = -diag
    while k < diag:
        ld.line([(mx - ca * diag - sa * k, my - sa * diag + ca * k), (mx + ca * diag - sa * k, my + sa * diag + ca * k)], fill=color + (150,), width=2)
        k += spacing
    m = Image.new("L", layer.size, 0)
    ImageDraw.Draw(m).polygon([(p[0] - x0, p[1] - y0) for p in poly], fill=255)
    img.paste(layer, (x0, y0), Image.fromarray(np.minimum(np.array(m), np.array(layer.split()[3]))))

def in_zone(z, pts):
    for x, y in pts:
        xi, yi = int(x), int(y)
        if not (0 <= xi < W and 0 <= yi < H) or not z[yi, xi]:
            return False
    return True

g_ang = math.radians(14)
ca, sa = math.cos(g_ang), math.sin(g_ang)
cw, ch = 230, 160
base_img = img
img = Image.new("RGB", (W, H), PARCH)
draw = ImageDraw.Draw(img)
for gi in range(-25, 25):
    for gj in range(-30, 40):
        jx = [[(rng.uniform(-30, 30), rng.uniform(-24, 24)) for _ in range(2)] for _ in range(2)]
        base = []
        for (u, v), (ox, oy) in zip(((gi, gj), (gi + 1, gj), (gi + 1, gj + 1), (gi, gj + 1)), (jx[0][0], jx[0][1], jx[1][1], jx[1][0])):
            X, Y = u * cw, v * ch
            base.append((1500 + ca * X - sa * Y + ox, 2400 + sa * X + ca * Y + oy))
        mx = sum(p[0] for p in base) / 4; my = sum(p[1] for p in base) / 4
        poly = [(mx + (p[0] - mx) * 0.94, my + (p[1] - my) * 0.94) for p in base]
        if not in_zone(field_zone, [(mx, my)]):
            continue
        if rng.random() < 0.1:
            continue  # meadow
        col = rng.choice(FIELDS)
        draw.polygon(poly, fill=col)
        hatch_poly(poly, (150, 130, 80), g_ang + rng.choice([0, math.pi / 2]), rng.choice([14, 18, 22]))
        draw.line(poly + [poly[0]], fill=INK_SOFT, width=3)
fz_soft = Image.fromarray((ndimage.binary_erosion(field_zone[::2, ::2], iterations=3) * 255).astype(np.uint8)).resize((W, H)).filter(ImageFilter.GaussianBlur(3))
base_img.paste(img, (0, 0), fz_soft)
img = base_img
draw = ImageDraw.Draw(img)

# hills: hachures drawn down the slope
ELEV_S = ndimage.gaussian_filter(ELEV, 1.5)
gy_, gx_ = np.gradient(ELEV_S)
slope = np.hypot(gx_, gy_)
hach_zone = ~inside_a[::4, ::4] & ~furn_a[::4, ::4] & ~river_a[::4, ::4] & ~forest_a[::4, ::4] & (road_dist[::4, ::4] > 30)
th = np.percentile(slope[hach_zone], 55)
hach_zone &= ~field_zone[::4, ::4] | hills_a[::4, ::4]
smax = np.percentile(slope[hach_zone], 99)
for yq in range(0, h4, 4):
    for xq in range(0, w4, 4):
        jx_, jy_ = xq + rng.uniform(-1.2, 1.2), yq + rng.uniform(-1.5, 1.5)
        xi, yi = int(min(max(jx_, 0), w4 - 1)), int(min(max(jy_, 0), h4 - 1))
        if not hach_zone[yi, xi]:
            continue
        sl = slope[yi, xi]
        if sl < th or rng.random() > (sl - th) / (smax - th) * 0.9:
            continue
        ux, uy = -gx_[yi, xi] / sl, -gy_[yi, xi] / sl  # downhill
        L = 12 + 26 * min(sl / smax, 1)
        x0, y0 = jx_ * 4, jy_ * 4
        draw.line([(x0, y0), (x0 + ux * L, y0 + uy * L)], fill=(126, 100, 76), width=2)

# forest
trees = []
fz = forest_a
occ_tree = np.zeros((H // 8 + 1, W // 8 + 1), bool)
for _ in range(60000):
    x = rng.uniform(150, W - 150); y = rng.uniform(150, H - 150)
    if not fz[int(y), int(x)]:
        continue
    r = rng.uniform(20, 32)
    gx, gy = int(x // 8), int(y // 8)
    rr = int(r * 0.7 // 8) + 1
    if occ_tree[max(gy - rr, 0):gy + rr + 1, max(gx - rr, 0):gx + rr + 1].any():
        continue
    occ_tree[max(gy - rr + 1, 0):gy + rr, max(gx - rr + 1, 0):gx + rr] = True
    trees.append((x, y, r))
def draw_tree(x, y, r, col=None):
    col = col or rng.choice(TREE)
    draw.ellipse([x - r + 6, y - r * 0.5 + 8, x + r + 10, y + r * 0.9 + 8], fill=(234, 220, 188))
    pts_ = []
    for k in range(13):
        t = 2 * math.pi * k / 12
        rr_ = r * (1 + 0.12 * math.sin(3 * t + x))
        pts_.append((x + math.cos(t) * rr_, y + math.sin(t) * rr_))
    draw.polygon(pts_, fill=col)
    draw.line(pts_, fill=INK, width=2, joint="curve")
    for k in range(4):
        t0 = 0.2 + k * 0.32
        draw.line([(x + math.cos(t0) * r * 0.35, y + math.sin(t0) * r * 0.35), (x + math.cos(t0) * r * 0.85, y + math.sin(t0) * r * 0.85)], fill=INK_SOFT, width=2)
for x, y, r in sorted(trees, key=lambda t: t[1]):
    draw_tree(x, y, r)

# river + brook
def draw_water(path, wd):
    draw.line(path, fill=INK, width=wd + 8, joint="curve")
    draw.line(path, fill=WATER, width=wd, joint="curve")
    n = 5 if wd > 80 else 2
    for k in range(1, n + 1):
        gap = 7 + k * k * 1.6
        for side in (-1, 1):
            off = side * (wd / 2 - gap)
            if abs(off) < 6:
                continue
            draw.line(offset_poly(path, off), fill=WATER_DARK, width=2, joint="curve")
draw_water(brook, 46)
draw_water(river, 128)

# roads
def draw_road(path, wd, outer=False):
    draw.line(path, fill=INK_SOFT, width=wd + 8, joint="curve")
for r in outer_roads:
    draw_road(r, 40)
for t, r in inner_roads:
    draw_road(r, ROAD_W[t])
for r in outer_roads:
    draw.line(r, fill=(234, 220, 188), width=40, joint="curve")
for t, r in inner_roads:
    draw.line(r, fill=PARCH_LIGHT, width=ROAD_W[t], joint="curve")
# road ends circles to smooth joints
for t, r in inner_roads:
    for p in (r[0], r[-1]):
        w2 = ROAD_W[t] / 2
        draw.ellipse([p[0] - w2, p[1] - w2, p[0] + w2, p[1] + w2], fill=PARCH_LIGHT)

# bridges: where road centerline crosses water, draw stone deck with rails
def bridges(path, wd):
    on = [river_a[int(min(max(y, 0), H - 1)), int(min(max(x, 0), W - 1))] and math.hypot(x - 0, y - 0) >= 0 for x, y in path]
    i = 0
    while i < len(path):
        if on[i]:
            j = i
            while j < len(path) and on[j]:
                j += 1
            seg = path[max(i - 2, 0):min(j + 2, len(path))]
            draw.line(seg, fill=INK, width=wd + 14)
            draw.line(seg, fill=STONE, width=wd + 4)
            for o in (-(wd / 2 + 2), wd / 2 + 2):
                draw.line(offset_poly(seg, o), fill=INK, width=4)
            i = j
        i += 1
for r in outer_roads:
    bridges(r, 40)
for t, r in inner_roads:
    bridges(r, ROAD_W[t])

# plaza
pl = []
for i in range(14):
    a = 2 * math.pi * i / 14
    rr = rng.uniform(150, 185)
    pl.append((PLAZA[0] + math.cos(a) * rr * 1.1, PLAZA[1] + math.sin(a) * rr))
draw.polygon(pl, fill=PARCH_LIGHT)
for i in range(10):
    a = 2 * math.pi * i / 10 + 0.3
    sx, sy = PLAZA[0] + math.cos(a) * 105, PLAZA[1] + math.sin(a) * 95
    draw.polygon(rect_poly(sx, sy, 17, 12, a), fill=(234, 220, 188), outline=INK, width=2)
draw.ellipse([PLAZA[0] - 30, PLAZA[1] - 30, PLAZA[0] + 30, PLAZA[1] + 30], fill=STONE, outline=INK, width=4)
draw.ellipse([PLAZA[0] - 14, PLAZA[1] - 14, PLAZA[0] + 14, PLAZA[1] + 14], fill=WATER, outline=INK, width=3)

# buildings
occ = mask_img(); docc = ImageDraw.Draw(occ)
def place_buildings(zone, attempts, far_prob, max_far=150):
    count = 0
    for _ in range(attempts):
        x = rng.uniform(150, W - 150); y = rng.uniform(150, H - 150)
        xi, yi = int(x), int(y)
        if not zone[yi, xi]:
            continue
        dist = road_dist[yi, xi]
        if dist > max_far and rng.random() > far_prob:
            continue
        ry, rx = road_idx[0, yi, xi], road_idx[1, yi, xi]
        ang = math.atan2(ry - y, rx - x) + math.pi / 2
        a = rng.uniform(22, 46) if dist < 120 else rng.uniform(18, 34)
        b = rng.uniform(15, 27)
        poly = rect_poly(x, y, a, b, ang)
        mids = [((poly[i][0] + poly[(i + 1) % 4][0]) / 2, (poly[i][1] + poly[(i + 1) % 4][1]) / 2) for i in range(4)]
        pts = poly + mids + [(x, y)]
        if not in_zone(zone, pts):
            continue
        if any(occ.getpixel((int(px), int(py))) for px, py in pts):
            continue
        docc.polygon(rect_poly(x, y, a + 6, b + 6, ang), fill=255)
        col = rng.choice(ROOFS)
        draw.polygon(poly, fill=col)
        hatch_poly(poly, (104, 82, 62), ang + math.pi / 4, 9)
        draw.line(poly + [poly[0]], fill=INK, width=3)
        ca_, sa_ = math.cos(ang), math.sin(ang)
        count += 1
    return count

n_in = place_buildings(buildable_in, 160000, 0.3, 220)
suburb = ~town_buffer.copy()
suburb = (road_dist < 120) & ~inside_a & ~blocked & ~furn_a & ~forest_a & ~arr(wall_line)
suburb &= np.hypot(*(np.mgrid[0:H, 0:W] - np.array([CY, CX])[:, None, None]) / np.array([RY, RX])[:, None, None]) < 1.55
n_out = place_buildings(suburb, 60000, 0.0, 90)
print("buildings", n_in, n_out)

# garden trees inside walls
for _ in range(9000):
    x = rng.uniform(150, W - 150); y = rng.uniform(150, H - 150)
    xi, yi = int(x), int(y)
    if buildable_in[yi, xi] and road_dist[yi, xi] > 90 and not occ.getpixel((xi, yi)):
        r = rng.uniform(12, 18)
        pts = [(x + dx, y + dy) for dx in (-r, 0, r) for dy in (-r, 0, r)]
        if any(occ.getpixel((int(px), int(py))) for px, py in pts):
            continue
        docc.ellipse([x - r - 4, y - r - 4, x + r + 4, y + r + 4], fill=255)
        draw_tree(x, y, r)

# keep
kp = []
for i in range(7):
    a = 2 * math.pi * i / 7 + 0.2
    rr = rng.uniform(190, 230)
    kp.append((KEEP[0] + math.cos(a) * rr, KEEP[1] + math.sin(a) * rr))
draw.polygon(kp, fill=(234, 220, 188))
for i in range(0, 260, 22):
    pass
draw.line(kp + [kp[0]], fill=INK, width=30, joint="curve")
draw.line(kp + [kp[0]], fill=STONE, width=18, joint="curve")
inner = rect_poly(KEEP[0] - 10, KEEP[1] - 10, 75, 65, 0.18)
draw.polygon([(x + 8, y + 10) for x, y in inner], fill=(234, 220, 188))
draw.polygon(inner, fill=STONE, outline=INK, width=5)
draw.polygon(rect_poly(KEEP[0] - 10, KEEP[1] - 10, 45, 37, 0.18), outline=INK, width=3)
for x, y in inner:
    draw.ellipse([x - 22, y - 22, x + 22, y + 22], fill=STONE, outline=INK, width=4)
for x, y in kp:
    draw.ellipse([x - 32, y - 32, x + 32, y + 32], fill=STONE, outline=INK, width=5)
    draw.ellipse([x - 14, y - 14, x + 14, y + 14], outline=INK, width=2)
# small buildings in bailey
for (dx, dy, aa, bb) in ((90, 90, 40, 18), (-120, 80, 30, 16), (60, -130, 34, 15)):
    draw.polygon(rect_poly(KEEP[0] + dx, KEEP[1] + dy, aa, bb, 0.4), fill=ROOFS[0], outline=INK, width=3)

# temple (cross plan)
ta = -0.12
nave = rect_poly(TEMPLE[0], TEMPLE[1], 120, 42, ta)
trans = rect_poly(TEMPLE[0] + 40 * math.cos(ta), TEMPLE[1] + 40 * math.sin(ta), 36, 95, ta)
apse_c = (TEMPLE[0] + 120 * math.cos(ta), TEMPLE[1] + 120 * math.sin(ta))
for poly in (nave, trans):
    draw.polygon([(x + 8, y + 10) for x, y in poly], fill=(234, 220, 188))
draw.ellipse([apse_c[0] - 42, apse_c[1] - 42, apse_c[0] + 42, apse_c[1] + 42], fill=STONE, outline=INK, width=4)
for poly in (nave, trans):
    draw.polygon(poly, fill=STONE)
draw.line(nave + [nave[0]], fill=INK, width=4)
draw.line(trans + [trans[0]], fill=INK, width=4)
draw.polygon(rect_poly(TEMPLE[0], TEMPLE[1], 116, 38, ta), fill=STONE)
draw.polygon(rect_poly(TEMPLE[0] + 40 * math.cos(ta), TEMPLE[1] + 40 * math.sin(ta), 32, 38, ta), fill=STONE)
c = (TEMPLE[0] + 40 * math.cos(ta), TEMPLE[1] + 40 * math.sin(ta))
draw.ellipse([c[0] - 22, c[1] - 22, c[0] + 22, c[1] + 22], fill=(234, 220, 188), outline=INK, width=3)
# temple close trees
for k in range(6):
    a = math.pi + k * 0.5 - 1.2
    draw_tree(TEMPLE[0] + math.cos(a) * 190, TEMPLE[1] + 40 + math.sin(a) * 130, 20)

# mill
mp = rect_poly(MILL[0] - 70, MILL[1], 45, 30, 0.6)
draw.polygon([(x + 6, y + 7) for x, y in mp], fill=(234, 220, 188))
draw.polygon(mp, fill=ROOFS[0], outline=INK, width=3)
wc = (MILL[0] - 20, MILL[1] + 40)
draw.ellipse([wc[0] - 36, wc[1] - 36, wc[0] + 36, wc[1] + 36], fill=(234, 220, 188), outline=INK, width=4)
for k in range(8):
    a = k * math.pi / 4
    draw.line([wc, (wc[0] + math.cos(a) * 34, wc[1] + math.sin(a) * 34)], fill=INK, width=3)

# wall with gate gaps
gate_xy = list(gate_pts.values())
dens = densify(wall, 4)
runs, cur = [], []
for p in dens:
    if min(math.hypot(p[0] - g[0], p[1] - g[1]) for g in gate_xy) < 48:
        if cur:
            runs.append(cur); cur = []
    else:
        cur.append(p)
if cur:
    if runs and math.hypot(cur[-1][0] - runs[0][0][0], cur[-1][1] - runs[0][0][1]) < 6:
        runs[0] = cur + runs[0]
    else:
        runs.append(cur)
for rr_ in runs:
    draw.line(rr_, fill=INK, width=30, joint="curve")
for rr_ in runs:
    draw.line(rr_, fill=STONE, width=16, joint="curve")
for i, (x, y) in enumerate(wall):
    if i in GATES.values():
        continue
    draw.ellipse([x - 30, y - 30, x + 30, y + 30], fill=STONE, outline=INK, width=5)
    draw.ellipse([x - 12, y - 12, x + 12, y + 12], outline=INK, width=2)
# gatehouses: towers on both sides of the gap
for gi in GATES.values():
    g = wall[gi]
    pa, pb = wall[(gi - 1) % N], wall[(gi + 1) % N]
    dx, dy = pb[0] - pa[0], pb[1] - pa[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    for s in (-1, 1):
        tx, ty = g[0] + ux * 62 * s, g[1] + uy * 62 * s
        draw.rectangle([tx - 30, ty - 30, tx + 30, ty + 30], fill=STONE, outline=INK, width=5)
        draw.rectangle([tx - 13, ty - 13, tx + 13, ty + 13], outline=INK, width=2)

# contour lines
from skimage import measure
ELEV_S = ndimage.gaussian_filter(ELEV, 1.5)
contour_paths = []
for lev in range(ELEV_MIN + CI, ELEV_MAX, CI):
    for c in measure.find_contours(ELEV_S, lev):
        if len(c) < 20:
            continue
        pts = [(p[1] * 4, p[0] * 4) for p in c]
        index = lev % 100 == 0
        draw.line(pts, fill=(112, 78, 52) if index else (150, 116, 84), width=5 if index else 3, joint="curve")
        contour_paths.append((lev, pts))

# ---------------------------------------------------------------- labels
F_LABEL = font("FreeSerifBoldItalic.ttf", 64)
F_LABEL_S = font("FreeSerifItalic.ttf", 52)
F_SMALL = font("FreeSerifItalic.ttf", 44)

def label(xy, text, f, fill=INK, halo=PARCH, sw=3, anchor="mm"):
    draw.text(xy, text, font=f, fill=fill, anchor=anchor, stroke_width=sw, stroke_fill=halo)

def rot_label(xy, text, f, angle_deg, fill=INK, halo=None, spacing=0):
    tmp = Image.new("RGBA", (int(f.getlength(text)) + 200 + spacing * len(text), f.size * 3), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    x = 100
    for ch in text:
        td.text((x, f.size * 1.5), ch, font=f, fill=fill + (255,), anchor="lm",
                stroke_width=6 if halo else 0, stroke_fill=(halo + (255,)) if halo else None)
        x += f.getlength(ch) + spacing
    tmp = tmp.crop((0, 0, x + 100, tmp.height))
    tmp = tmp.rotate(angle_deg, resample=Image.BICUBIC, expand=True)
    img.paste(tmp, (int(xy[0] - tmp.width / 2), int(xy[1] - tmp.height / 2)), tmp)

def along(path, frac):
    i = int(len(path) * frac)
    a, b = path[max(i - 5, 0)], path[min(i + 5, len(path) - 1)]
    ang = -math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    if ang > 90: ang -= 180
    if ang < -90: ang += 180
    return path[i], ang

p, a = along(river, 0.13)
rot_label((p[0] + 120, p[1] - 70), "River Sallow", font("FreeSerifBoldItalic.ttf", 70), a, fill=INK, spacing=10)
p, a = along(river, 0.875)
rot_label((p[0], p[1]), "River Sallow", font("FreeSerifBoldItalic.ttf", 62), a, fill=INK, spacing=8)
p, a = along(brook, 0.35)
rot_label((p[0], p[1] - 55), "Millbrook", F_LABEL_S, a, fill=INK, spacing=6)

label((KEEP[0], KEEP[1] - 300), "The Old Keep", F_LABEL)
label((PLAZA[0], PLAZA[1] - 230), "Market Square", F_LABEL)
label((TEMPLE[0], TEMPLE[1] + 190), "Temple of the Dawn", F_LABEL)
label((MILL[0] - 150, MILL[1] + 120), "Sallow Mill", F_LABEL_S)
gx, gy = gate_pts["North"]; label((gx + 190, gy - 70), "Kingsgate", F_LABEL_S)
gx, gy = gate_pts["South"]; label((gx - 190, gy + 75), "Millgate", F_LABEL_S)
gx, gy = gate_pts["East"]; label((gx + 30, gy - 120), "Eastgate", F_LABEL_S)
gx, gy = gate_pts["West"]; label((gx - 40, gy - 120), "Westgate", F_LABEL_S)
label((PEAK[0] - 80, PEAK[1] - 190), "Barrow Hills", F_LABEL)

# forest labels at forest centroids per blob
lab_forest = ndimage.label(forest4)[0]
names = ["Greywood", "Thornwood", "Hollow Copse", "Fernwatch"]
sizes = ndimage.sum(forest4, lab_forest, range(1, lab_forest.max() + 1))
order = np.argsort(-sizes)
for k, idx in enumerate(order[:4]):
    if sizes[idx] < 2500:
        continue
    ys_, xs_ = np.nonzero(lab_forest == idx + 1)
    label((xs_.mean() * 4, ys_.mean() * 4), names[k], F_LABEL, fill=INK, halo=(222, 214, 172))

# contour elevation labels
F_EL = font("FreeSerifBold.ttf", 36); F_EL2 = font("FreeSerif.ttf", 32)
placed = []
for lev, pts in sorted(contour_paths, key=lambda t: -len(t[1])):
    if len(pts) < 60:
        continue
    for frac in (0.2, 0.4, 0.6, 0.8):
        i = int(len(pts) * frac); x, y = pts[i]
        if not (220 < x < W - 220 and 220 < y < H - 220):
            continue
        xi, yi = int(x), int(y)
        if furn_a[yi, xi] or inside_a[yi, xi] or forest_a[yi, xi] or river_a[yi, xi] or road_dist[yi, xi] < 70 or hills_a[yi, xi]:
            continue
        if any(math.hypot(x - a, y - b) < 420 for a, b in placed):
            continue
        a_, b_ = pts[max(i - 6, 0)], pts[min(i + 6, len(pts) - 1)]
        ang = -math.degrees(math.atan2(b_[1] - a_[1], b_[0] - a_[0]))
        if ang > 90: ang -= 180
        if ang < -90: ang += 180
        rot_label((x, y), f"{lev:,}", F_EL if lev % 100 == 0 else F_EL2, ang, fill=(118, 76, 46), halo=(234, 220, 188))
        placed.append((x, y))

# spot heights
px_, py_ = PEAK
draw.polygon([(px_, py_ - 22), (px_ + 20, py_ + 14), (px_ - 20, py_ + 14)], fill=INK)
label((px_ + 30, py_ - 4), f"{ELEV_MAX:,}", font("FreeSerifBold.ttf", 44), anchor="lm", sw=3)
p, _a = along(river, 0.06)
draw.line([(p[0] - 14, p[1] - 14), (p[0] + 14, p[1] + 14)], fill=INK, width=5)
draw.line([(p[0] - 14, p[1] + 14), (p[0] + 14, p[1] - 14)], fill=INK, width=5)
label((p[0] - 30, p[1]), f"{ELEV_MIN:,} (river)", font("FreeSerifItalic.ttf", 40), anchor="rm", sw=3)

# road destinations
label((1520, 760), "to Highmoor", F_SMALL, sw=3)
label((2760, 2180), "to the Coast Road", F_SMALL, sw=3)
label((360, 2640), "to Dunmere", F_SMALL, sw=3)
label((1400, 4560), "to Southvale", F_SMALL, sw=3)

# ---------------------------------------------------------------- texture/aging
t4 = ndimage.gaussian_filter(np.random.rand(h4, w4), 30)
t4 = (t4 - t4.min()) / (t4.max() - t4.min())
t4b = ndimage.gaussian_filter(np.random.rand(h4, w4), 4)
t4b = (t4b - t4b.min()) / (t4b.max() - t4b.min())
tex = 0.95 + 0.04 * t4 + 0.02 * t4b
tex = np.kron(tex, np.ones((4, 4)))[:H, :W]
grain = 1 + (np.random.rand(H, W) - 0.5) * 0.05
vy, vx = np.mgrid[0:H, 0:W]
vig = 1 - 0.0 * (((vx - W / 2) / (W / 2)) ** 2 + ((vy - H / 2) / (H / 2)) ** 2) ** 1.6
a_img = np.array(img).astype(np.float32)
a_img *= (tex * grain * np.clip(vig, 0.6, 1))[..., None]
img = Image.fromarray(np.clip(a_img, 0, 255).astype(np.uint8))
draw = ImageDraw.Draw(img)

# ---------------------------------------------------------------- furniture
def spiral(cx, cy, r, turns=1.6, start=0.0, sign=1, width=4):
    pts = []
    n = 60
    for k in range(n + 1):
        t = k / n
        a = start + sign * t * turns * 2 * math.pi
        rr = r * (1 - 0.85 * t)
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    draw.line(pts, fill=INK, width=width, joint="curve")

def panel(box, fill=(234, 220, 188), scroll=False):
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=fill)
    draw.rectangle(box, outline=INK, width=5)
    draw.rectangle([x0 + 14, y0 + 14, x1 - 14, y1 - 14], outline=INK, width=2)
    draw.rectangle([x0 + 22, y0 + 22, x1 - 22, y1 - 22], outline=INK_SOFT, width=1)
    for cx, cy, sx, sy in ((x0, y0, -1, -1), (x1, y0, 1, -1), (x0, y1, -1, 1), (x1, y1, 1, 1)):
        spiral(cx + sx * 26, cy + sy * 26, 28, 1.4, math.atan2(-sy, -sx), sx * sy, 4)
        draw.line([(cx, cy), (cx + sx * 36, cy + sy * 36)], fill=INK, width=4)
    if scroll:
        h = y1 - y0
        for side in (-1, 1):
            ex = x0 if side < 0 else x1
            # rolled paper ends
            draw.rectangle([min(ex, ex + side * 70), y0 + 30, max(ex, ex + side * 70), y1 - 30], fill=fill, outline=INK, width=4)
            for yy_ in (y0 + 30, y1 - 30):
                draw.ellipse([ex + side * 70 - 40, yy_ - 40, ex + side * 70 + 40, yy_ + 40], fill=fill, outline=INK, width=4)
                spiral(ex + side * 70, yy_, 34, 1.8, 0, side, 3)
            for k in range(6):
                xx_ = ex + side * (14 + k * 10)
                draw.line([(xx_, y0 + 60), (xx_, y1 - 60)], fill=INK_SOFT, width=2 if k % 2 else 1)

# cartouche
panel(CARTOUCHE, scroll=True)
mx = (CARTOUCHE[0] + CARTOUCHE[2]) / 2
draw.text((mx, 238), "A  PLAN  of  the  TOWN  of", font=font("FreeSerifItalic.ttf", 58), fill=INK, anchor="mm")
F_TITLE = font("FreeSerifBold.ttf", 158)
title = "ASHENFORD"
sp = 30
tw = sum(F_TITLE.getlength(c) for c in title) + sp * (len(title) - 1)
x = (CARTOUCHE[0] + CARTOUCHE[2]) / 2 - tw / 2
for c in title:
    draw.text((x, 352), c, font=F_TITLE, fill=INK, anchor="lm")
    x += F_TITLE.getlength(c) + sp
for side in (-1, 1):
    draw.line([(mx + side * 140, 448), (mx + side * 760, 448)], fill=INK, width=3)
    draw.line([(mx + side * 200, 458), (mx + side * 700, 458)], fill=INK, width=1)
    spiral(mx + side * 790, 448, 26, 1.5, math.pi if side > 0 else 0, -side, 3)
draw.polygon([(mx, 430), (mx + 22, 448), (mx, 466), (mx - 22, 448)], fill=INK)
draw.text((mx, 505), "in the Sallow Vale  \u00b7  Surveyed Anno 1742", font=font("FreeSerifItalic.ttf", 54), fill=INK, anchor="mm")

# legend
panel(LEGEND)
lx, ly = LEGEND[0] + 70, LEGEND[1] + 80
draw.text(((LEGEND[0] + LEGEND[2]) / 2, ly), "EXPLANATION", font=font("FreeSerifItalic.ttf", 64), fill=INK, anchor="mm")
F_LEG = font("FreeSerifItalic.ttf", 46)
rows = ["Town wall & tower", "Houses & shops", "Road / street", "Bridge", "Farmland", "Woodland", "Contour (25 ft)", "Hill summit"]
y = ly + 95
for i, txt in enumerate(rows):
    sx, sy = lx + 60, y
    if i == 0:
        draw.line([(sx - 55, sy), (sx + 55, sy)], fill=INK, width=30)
        draw.line([(sx - 55, sy), (sx + 55, sy)], fill=STONE, width=16)
        draw.ellipse([sx - 28, sy - 28, sx + 28, sy + 28], fill=STONE, outline=INK, width=5)
    elif i == 1:
        for dx in (-32, 26):
            draw.polygon(rect_poly(sx + dx, sy, 26, 18, 0.15 * (1 if dx > 0 else -1)), fill=ROOFS[0], outline=INK, width=3)
    elif i == 2:
        draw.line([(sx - 60, sy), (sx + 60, sy)], fill=INK_SOFT, width=44)
        draw.line([(sx - 60, sy), (sx + 60, sy)], fill=PARCH_LIGHT, width=36)
    elif i == 3:
        draw.rectangle([sx - 60, sy - 34, sx + 60, sy + 34], fill=WATER)
        draw.rectangle([sx - 20, sy - 34, sx + 20, sy + 34], fill=STONE, outline=INK, width=4)
    elif i == 4:
        poly = [(sx - 58, sy - 30), (sx + 58, sy - 30), (sx + 58, sy + 30), (sx - 58, sy + 30)]
        draw.polygon(poly, fill=FIELDS[0])
        for k in range(-50, 60, 16):
            draw.line([(sx + k, sy - 30), (sx + k, sy + 30)], fill=(150, 130, 80), width=2)
        draw.line(poly + [poly[0]], fill=INK_SOFT, width=3)
    elif i == 5:
        for dx in (-30, 0, 30):
            draw_tree(sx + dx, sy + (0 if dx else -6), 22)
    elif i == 6:
        for k, (col, wd_) in enumerate((((150, 116, 84), 3), ((112, 78, 52), 5))):
            yo = -14 + k * 26
            draw.line([(sx - 60 + t * 6, sy + yo + 8 * math.sin(t / 3.2)) for t in range(21)], fill=col, width=wd_)
    elif i == 7:
        draw.polygon([(sx, sy - 22), (sx + 20, sy + 14), (sx - 20, sy + 14)], fill=INK)
    draw.text((lx + 160, y), txt, font=F_LEG, fill=INK, anchor="lm")
    y += 70
# scale bar inside legend
PX_PER_FOOT = 2.5 / 3  # same ground scale as before: 2.5 px per yard
sb_y = LEGEND[3] - 75
sb_x0 = lx + 20
seg = 200 * PX_PER_FOOT  # 200 feet
for k in range(4):
    draw.rectangle([sb_x0 + k * seg, sb_y - 12, sb_x0 + (k + 1) * seg, sb_y + 12], fill=INK if k % 2 == 0 else (234, 220, 188), outline=INK, width=3)
F_SB = font("FreeSerif.ttf", 36)
for k in range(5):
    draw.text((sb_x0 + k * seg, sb_y - 40), str(k * 200), font=F_SB, fill=INK, anchor="mm")
draw.text((sb_x0 + 4 * seg + 30, sb_y), "feet", font=F_SB, fill=INK, anchor="lm")
draw.text(((LEGEND[0] + LEGEND[2]) / 2, sb_y - 92), "Elevations in feet  \u00b7  bold line every 100 ft", font=font("FreeSerifItalic.ttf", 34), fill=INK, anchor="mm")

# compass rose
cx, cy, cr = COMPASS
draw.ellipse([cx - cr - 10, cy - cr - 10, cx + cr + 10, cy + cr + 10], fill=(234, 220, 188), outline=INK, width=6)
draw.ellipse([cx - cr + 14, cy - cr + 14, cx + cr - 14, cy + cr - 14], outline=INK, width=2)
for k in range(72):
    a = k * math.pi / 36
    l = 22 if k % 9 == 0 else 10
    draw.line([(cx + math.cos(a) * (cr - 14), cy + math.sin(a) * (cr - 14)), (cx + math.cos(a) * (cr - 14 - l), cy + math.sin(a) * (cr - 14 - l))], fill=INK, width=2)
def star(n_len, w, rot, dark=INK, light=(234, 220, 188)):
    for k in range(4):
        a = rot + k * math.pi / 2
        tip = (cx + math.cos(a) * n_len, cy + math.sin(a) * n_len)
        l = (cx + math.cos(a - math.pi / 2) * w, cy + math.sin(a - math.pi / 2) * w)
        r = (cx + math.cos(a + math.pi / 2) * w, cy + math.sin(a + math.pi / 2) * w)
        draw.polygon([(cx, cy), tip, l], fill=dark, outline=INK)
        draw.polygon([(cx, cy), tip, r], fill=light, outline=INK)
        draw.line([(cx, cy), tip], fill=INK, width=3)
star(cr * 0.62, 26, math.pi / 4, dark=INK_SOFT)
star(cr * 0.86, 40, -math.pi / 2)
draw.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=(234, 220, 188), outline=INK, width=4)
fx, fy = cx, cy - cr - 58
draw.polygon([(fx, fy - 62), (fx + 16, fy - 28), (fx + 12, fy + 6), (fx, fy + 18), (fx - 12, fy + 6), (fx - 16, fy - 28)], fill=INK)
for side in (-1, 1):
    pts = [(fx + side * 10, fy + 8)]
    for k in range(1, 15):
        t = k / 14
        pts.append((fx + side * (10 + 40 * math.sin(t * 2.2)), fy + 8 - 46 * t + 30 * t * t))
    draw.line(pts, fill=INK, width=9, joint="curve")
    spiral(pts[-1][0] - side * 6, pts[-1][1] + 8, 9, 1.2, 0, side, 3)
draw.rectangle([fx - 26, fy + 14, fx + 26, fy + 24], fill=INK)
draw.line([(fx, fy + 24), (fx, fy + 46)], fill=INK, width=5)

# outer frame
m = 60
draw.rectangle([m, m, W - m, H - m], outline=INK, width=14)
draw.rectangle([m + 30, m + 30, W - m - 30, H - m - 30], outline=INK, width=4)
for k in range(m + 60, W - m - 60, 120):
    draw.rectangle([k, m + 7, k + 60, m + 30], fill=INK)
    draw.rectangle([k, H - m - 30, k + 60, H - m - 7], fill=INK)
for k in range(m + 60, H - m - 60, 120):
    draw.rectangle([m + 7, k, m + 30, k + 60], fill=INK)
    draw.rectangle([W - m - 30, k, W - m - 7, k + 60], fill=INK)
draw.rectangle([0, 0, W, m - 1], fill=(234, 220, 188))
draw.rectangle([0, H - m + 1, W, H], fill=(234, 220, 188))
draw.rectangle([0, 0, m - 1, H], fill=(234, 220, 188))
draw.rectangle([W - m + 1, 0, W, H], fill=(234, 220, 188))
draw.rectangle([m, m, W - m, H - m], outline=INK, width=14)

# ---------------------------------------------------------------- historical finish
rs = np.random.RandomState(42)
# 1. hand-drawn wobble: small smooth displacement of the whole drawing
def smooth_field(sigma, amp):
    f = ndimage.gaussian_filter(rs.randn(h4, w4), sigma)
    f = f / (np.abs(f).max() + 1e-9) * amp
    return ndimage.zoom(f, 4, order=1)[:H, :W]
dxf = smooth_field(6, 3.2) + smooth_field(1.5, 0.9)
dyf = smooth_field(6, 3.2) + smooth_field(1.5, 0.9)
yy0, xx0 = np.mgrid[0:H, 0:W].astype(np.float32)
src = np.array(img).astype(np.float32)
warped = np.stack([ndimage.map_coordinates(src[..., c], [yy0 + dyf, xx0 + dxf], order=1, mode="nearest") for c in range(3)], -1)
del yy0, xx0
# 2. slight ink bleed
img = Image.fromarray(np.clip(warped, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))
a_img = np.array(img).astype(np.float32)
# 3. sepia toning (fade colours toward brown ink)
lum = a_img @ np.array([0.299, 0.587, 0.114], np.float32)
sep = np.stack([lum * 1.07 + 6, lum * 0.97, lum * 0.80], -1)
a_img = a_img * 0.72 + sep * 0.28
# 4. paper: blotchy stains, fibre grain, foxing, darkened edges, fold creases
st = ndimage.gaussian_filter(rs.rand(h4, w4), 45); st = (st - st.min()) / (st.max() - st.min())
st2 = ndimage.gaussian_filter(rs.rand(h4, w4), 12); st2 = (st2 - st2.min()) / (st2.max() - st2.min())
stain = ndimage.zoom(0.88 + 0.10 * st + 0.04 * st2, 4, order=1)[:H, :W]
grain = 1 + ndimage.gaussian_filter(rs.randn(H, W).astype(np.float32), 0.8) * 0.035
mult = stain * grain
fox = np.zeros((h4, w4), np.float32)
for _ in range(90):
    fx_, fy_ = rs.randint(0, w4), rs.randint(0, h4)
    fox[fy_, fx_] = rs.uniform(0.4, 1.0)
fox = np.clip(ndimage.gaussian_filter(fox, 1.2) * 6, 0, 1)
fox = ndimage.zoom(fox, 4, order=1)[:H, :W]
ey, ex = np.mgrid[0:H, 0:W]
edge = np.minimum(np.minimum(ex, W - 1 - ex), np.minimum(ey, H - 1 - ey)).astype(np.float32)
edge += ndimage.zoom(ndimage.gaussian_filter(rs.randn(h4, w4), 8) * 120, 4, order=1)[:H, :W]
mult *= 0.70 + 0.30 * np.clip(edge / 320, 0, 1) ** 0.7
del ey, ex, edge
crease = np.ones((H, W), np.float32)
for c in (W // 2,):
    crease[:, c - 2:c + 2] *= 0.86; crease[:, c + 2:c + 10] *= 1.03
for c in (H // 3, 2 * H // 3):
    crease[c - 2:c + 2, :] *= 0.88; crease[c + 2:c + 9, :] *= 1.03
crease = ndimage.gaussian_filter(crease, 2.2)
mult *= crease
a_img *= mult[..., None]
a_img *= (1 - fox[..., None] * np.array([0.10, 0.20, 0.34], np.float32))  # brown foxing spots
img = Image.fromarray(np.clip(a_img, 0, 255).astype(np.uint8))
img.save("ashenford_raw.png")
print("done", img.size)
