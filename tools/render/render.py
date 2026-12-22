"""Render a PinGoblin DC to DC Converter from its scene file (extracted from the KiCad PCB):
scene.json for the 2 Channel board; add 1ch to any command for the 1 Channel board (scene-1ch.json).

Orthographic projection, painter's algorithm, flat shading. Board surface (mask, copper,
silkscreen) is a raster texture mapped onto the board top; parts are shaded boxes,
cylinders and pins sized from their footprints.

    python3 render.py hero   -> board_3d.png      (3/4 view, display showing 24)
    python3 render.py pinout -> pinout_headers.png (top view of J3/J4 with pin labels)
"""
import json, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BOARD = '1ch' if '1ch' in sys.argv else '2ch'
SC = json.load(open('scene-1ch.json' if BOARD == '1ch' else 'scene.json'))
PRE = '1ch_' if BOARD == '1ch' else ''      # output file prefix
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONTB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
BOARD_T = 1.6

xs = [p[0] for o in SC['outline'] for p in o]; ys = [p[1] for o in SC['outline'] for p in o]
BX0, BX1, BY0, BY1 = min(xs), max(xs), min(ys), max(ys)

# ---------------------------------------------------------------- colours
MASK = (16, 92, 52); MASK_CU = (34, 120, 64); SILK = (245, 245, 238)
PAD = (205, 205, 198); HOLE = (25, 25, 25); EDGE = (40, 70, 38)


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


# ---------------------------------------------------------------- board texture
def board_texture(S):
    W, H = int((BX1 - BX0) * S) + 2, int((BY1 - BY0) * S) + 2
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    P = lambda x, y: ((x - BX0) * S, (y - BY0) * S)
    # outline (rectangle with rounded corners as given by the outline segments)
    pts = []
    for seg in SC['outline']:
        pts += [P(*p) for p in seg]
    # outline is 4 straight segments here: use the bounding polygon
    d.polygon([P(BX0, BY0), P(BX1, BY0), P(BX1, BY1), P(BX0, BY1)], fill=MASK + (255,))
    # copper under mask: zones and tracks, slightly lighter
    for z in SC['zones']:
        d.polygon([P(*p) for p in z], fill=MASK_CU + (255,))
    # zone fills cover most of the board; make the base mask visible between pours
    for t in SC['tracks']:
        pts = [P(*p) for p in t['pts']]
        d.line(pts, fill=MASK_CU + (255,), width=max(1, int(t['w'] * S)), joint='curve')
        r = t['w'] * S / 2                      # round ends, as KiCad draws them, so bends have no notches
        for x, y in (pts[0], pts[-1]):
            d.ellipse([x - r, y - r, x + r, y + r], fill=MASK_CU + (255,))
    for v in SC['vias']:
        x, y = P(v['x'], v['y']); r = v['d'] / 2 * S
        d.ellipse([x - r, y - r, x + r, y + r], fill=shade(MASK_CU, 1.12) + (255,))
    # pads (front copper exposed)
    for fp in SC['fps']:
        if fp['layer'] != 'F.Cu':
            continue
        # largest pads first, so a mounting hole's annular pad does not cover its ring of small vias
        for p in sorted(fp['pads'], key=lambda p: -(p.get('w') or 0) * (p.get('h') or 0)):
            if not any(l in ('F.Cu', '*.Cu') for l in p['layers']):
                continue
            col = PAD + (255,)
            if p['type'] == 'np_thru_hole':
                col = None
            if 'polys' in p:
                for poly in p['polys']:
                    d.polygon([P(*q) for q in poly], fill=col)
                continue
            if col:
                draw_pad(d, p, P, S, col)
            if p.get('drill') or p.get('drillw'):
                x, y = P(p['x'], p['y'])
                if p.get('drillw'):
                    a = math.radians(-p['ang']); w, h = p['drillw'] * S / 2, p['drillh'] * S / 2
                    draw_oblong(d, x, y, w, h, a, HOLE + (255,))
                else:
                    r = p['drill'] / 2 * S
                    d.ellipse([x - r, y - r, x + r, y + r], fill=HOLE + (255,))
    # silkscreen
    for g in SC['silk'] + [g for fp in SC['fps'] if fp['layer'] == 'F.Cu' for g in fp['silk']]:
        pts = [P(*p) for p in g['pts']]
        if g['t'] == 'poly' and len(pts) > 2:
            d.polygon(pts, fill=SILK + (255,))
        else:
            d.line(pts, fill=SILK + (255,), width=max(1, int(g['w'] * S)), joint='curve')
            r = g['w'] * S / 2
            for x, y in (pts[0], pts[-1]):
                d.ellipse([x - r, y - r, x + r, y + r], fill=SILK + (255,))
    texts = list(SC['texts'])
    for fp in SC['fps']:
        if fp['layer'] == 'F.Cu':
            texts += fp.get('silk_text', [])
    for t in texts:
        draw_text(img, t, P, S)
    return img


def draw_oblong(d, x, y, w, h, a, col):
    # w, h half sizes in px, a radians; draw as rotated stadium via polygon
    pts = []
    if w >= h:
        r = h; L = w - h
        for i in range(21):
            t = -math.pi / 2 + math.pi * i / 20
            pts.append((L + r * math.cos(t), r * math.sin(t)))
        for i in range(21):
            t = math.pi / 2 + math.pi * i / 20
            pts.append((-L + r * math.cos(t), r * math.sin(t)))
    else:
        r = w; L = h - w
        for i in range(21):
            t = math.pi + math.pi * i / 20
            pts.append((r * math.cos(t), -L + r * math.sin(t)))
        for i in range(21):
            t = math.pi * i / 20
            pts.append((r * math.cos(t), L + r * math.sin(t)))
    ca, sa = math.cos(a), math.sin(a)
    d.polygon([(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in pts], fill=col)


def draw_pad(d, p, P, S, col):
    x, y = P(p['x'], p['y']); w, h = p['w'] * S / 2, p['h'] * S / 2
    a = math.radians(-p['ang'])
    if p['shape'] == 'circle':
        d.ellipse([x - w, y - w, x + w, y + w], fill=col)
    elif p['shape'] == 'oval':
        draw_oblong(d, x, y, w, h, a, col)
    else:
        ca, sa = math.cos(a), math.sin(a)
        rr = p.get('rr', 0) * 2 * min(w, h) if p['shape'] == 'roundrect' else 0
        if rr > 0.5:
            pts = []
            for cx, cy, a0 in ((w - rr, -h + rr, -90), (w - rr, h - rr, 0), (-w + rr, h - rr, 90), (-w + rr, -h + rr, 180)):
                for i in range(7):
                    t = math.radians(a0 + 15 * i)
                    pts.append((cx + rr * math.cos(t), cy + rr * math.sin(t)))
        else:
            pts = [(-w, -h), (w, -h), (w, h), (-w, h)]
        d.polygon([(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in pts], fill=col)


def draw_text(img, t, P, S):
    lines = t['text'].replace('\\n', '\n').split('\n')
    size_px = t['h'] * S * 1.38          # KiCad size is the cap height; DejaVu cap height ~0.73 em
    font = ImageFont.truetype(FONT, max(6, int(size_px)))
    line_h = t['h'] * S * 1.62
    asc = font.getbbox('H')
    widths = [font.getlength(l) for l in lines]
    tw = max(widths) if widths else 0
    th = line_h * (len(lines) - 1) + (asc[3] - asc[1])
    pad = int(size_px)
    tile = Image.new('RGBA', (int(tw) + 2 * pad, int(th) + 2 * pad), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile)
    just = t['just']
    for i, l in enumerate(lines):
        lx = pad + (0 if 'left' in just else (tw - widths[i]) if 'right' in just else (tw - widths[i]) / 2)
        td.text((lx, pad + i * line_h - asc[1]), l, font=font, fill=SILK + (255,),
                stroke_width=max(0, int(t['th'] * S * 0.15)), stroke_fill=SILK + (255,))
    # anchor point inside the tile
    ax = pad + (0 if 'left' in just else tw if 'right' in just else tw / 2)
    ay = pad + (th if 'bottom' in just else 0 if 'top' in just else th / 2)
    ang = t['ang'] % 360
    if 90 < ang <= 270:                  # KiCad keeps text upright
        ang = (ang + 180) % 360
        just = ['left' if j == 'right' else 'right' if j == 'left' else 'top' if j == 'bottom' else 'bottom' if j == 'top' else j for j in just]
        ax = pad + (0 if 'left' in just else tw if 'right' in just else tw / 2)
        ay = pad + (th if 'bottom' in just else 0 if 'top' in just else th / 2)
    if ang:
        tile = tile.rotate(ang, resample=Image.BICUBIC, expand=True, center=None)
        # recompute anchor after rotation about the tile centre
        cx0, cy0 = (int(tw) + 2 * pad) / 2, (int(th) + 2 * pad) / 2
        a = math.radians(ang)
        dx, dy = ax - cx0, ay - cy0
        rx, ry = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
        ax, ay = tile.size[0] / 2 + rx, tile.size[1] / 2 + ry
    x, y = P(t['x'], t['y'])
    img.alpha_composite(tile, (int(round(x - ax)), int(round(y - ay))))


# ---------------------------------------------------------------- camera
class Cam:
    def __init__(self, az, el, K, ox, oy):
        self.a = math.radians(az); self.e = math.radians(el); self.K = K; self.ox = ox; self.oy = oy

    def proj(self, x, y, z):
        a, e = self.a, self.e
        xr = x * math.cos(a) - y * math.sin(a)
        yr = x * math.sin(a) + y * math.cos(a)
        return (self.ox + xr * self.K, self.oy + (yr * math.sin(e) - z * math.cos(e)) * self.K)

    def depth(self, x, y, z):
        a, e = self.a, self.e
        yr = x * math.sin(a) + y * math.cos(a)
        return yr * math.cos(e) + z * math.sin(e)

    def facing(self, nx, ny, nz):
        a, e = self.a, self.e
        nyr = nx * math.sin(a) + ny * math.cos(a)
        return nyr * math.cos(e) + nz * math.sin(e) > 1e-6


LIGHT = np.array([-0.45, 0.35, 0.82]); LIGHT = LIGHT / np.linalg.norm(LIGHT)


def lit(col, n):
    k = 0.5 + 0.6 * max(0.0, float(np.dot(np.array(n) / np.linalg.norm(n), LIGHT)))
    return shade(col, k)


def textured_quad(canvas, tex, corners):
    """Map tex (RGBA) onto the parallelogram given by projected corners of its (0,0),(W,0),(0,H)."""
    (x0, y0), (x1, y1), (x3, y3) = corners
    W, H = tex.size
    # forward: [sx,sy] = [x0,y0] + u*(x1-x0,y1-y0)/W + v*(x3-x0,y3-y0)/H
    M = np.array([[(x1 - x0) / W, (x3 - x0) / H], [(y1 - y0) / W, (y3 - y0) / H]])
    Mi = np.linalg.inv(M)
    xs_ = [x0, x1, x3, x1 + x3 - x0]; ys_ = [y0, y1, y3, y1 + y3 - y0]
    bx0, by0 = int(math.floor(min(xs_))), int(math.floor(min(ys_)))
    bx1, by1 = int(math.ceil(max(xs_))), int(math.ceil(max(ys_)))
    bw, bh = bx1 - bx0, by1 - by0
    if bw <= 0 or bh <= 0:
        return
    # inverse: [u,v] = Mi @ ([sx,sy] - [x0,y0]); sx = bx0 + i
    a, b = Mi[0]; c, d = Mi[1]
    cu = a * (bx0 - x0) + b * (by0 - y0)
    cv = c * (bx0 - x0) + d * (by0 - y0)
    warped = tex.transform((bw, bh), Image.AFFINE, (a, b, cu, c, d, cv), resample=Image.BICUBIC)
    canvas.alpha_composite(warped, (bx0, by0))


# ---------------------------------------------------------------- parts
class Box:
    def __init__(self, cx, cy, ang, L, W, h, col, z0=BOARD_T, top=None, topcol=None, front=None):
        self.cx, self.cy, self.ang, self.L, self.W, self.h, self.col, self.z0 = cx, cy, ang, L, W, h, col, z0
        self.top = top; self.topcol = topcol or col; self.front = front

    def corners(self):
        a = math.radians(-self.ang); ca, sa = math.cos(a), math.sin(a)
        out = []
        for u, v in ((-self.L / 2, -self.W / 2), (self.L / 2, -self.W / 2), (self.L / 2, self.W / 2), (-self.L / 2, self.W / 2)):
            out.append((self.cx + u * ca - v * sa, self.cy + u * sa + v * ca))
        return out

    def key(self, cam):
        return max(cam.depth(x, y, self.z0) for x, y in self.corners()) * 0.5 + cam.depth(self.cx, self.cy, self.z0) * 0.5

    def draw(self, canvas, cam):
        d = ImageDraw.Draw(canvas)
        c = self.corners(); z0, z1 = self.z0, self.z0 + self.h
        sides = []
        for i in range(4):
            (xa, ya), (xb, yb) = c[i], c[(i + 1) % 4]
            nx, ny = (yb - ya), -(xb - xa)          # outward for clockwise-in-screen order
            mx, my = (xa + xb) / 2 - self.cx, (ya + yb) / 2 - self.cy
            if nx * mx + ny * my < 0:
                nx, ny = -nx, -ny
            if cam.facing(nx, ny, 0):
                sides.append((cam.depth((xa + xb) / 2, (ya + yb) / 2, z0), i, (nx, ny, 0), (xa, ya), (xb, yb)))
        for _, i, n, (xa, ya), (xb, yb) in sorted(sides):
            poly = [cam.proj(xa, ya, z0), cam.proj(xb, yb, z0), cam.proj(xb, yb, z1), cam.proj(xa, ya, z1)]
            d.polygon(poly, fill=lit(self.col, n) + (255,))
            if self.front and i == self.front[0]:
                self.front[1](canvas, cam, (xa, ya), (xb, yb), z0, z1)
        top = [cam.proj(x, y, z1) for x, y in c]
        d.polygon(top, fill=lit(self.topcol, (0, 0, 1)) + (255,))
        if self.top is not None:
            tex = self.top
            textured_quad(canvas, tex, (top[0], top[1], top[3]))


class Cyl:
    def __init__(self, cx, cy, r, h, col, z0=BOARD_T, top=None, base=None):
        self.cx, self.cy, self.r, self.h, self.col, self.z0, self.top, self.base = cx, cy, r, h, col, z0, top, base

    def key(self, cam):
        return cam.depth(self.cx, self.cy, self.z0) + self.r * 0.6

    def draw(self, canvas, cam):
        if self.base:
            self.base.draw(canvas, cam)
        d = ImageDraw.Draw(canvas)
        N = 72; z0 = self.z0 + (self.base.h if self.base else 0); z1 = self.z0 + self.h
        strips = []
        for i in range(N):
            t0, t1 = 2 * math.pi * i / N, 2 * math.pi * (i + 1) / N
            tm = (t0 + t1) / 2; n = (math.cos(tm), math.sin(tm), 0)
            if cam.facing(*n):
                p0 = (self.cx + self.r * math.cos(t0), self.cy + self.r * math.sin(t0))
                p1 = (self.cx + self.r * math.cos(t1), self.cy + self.r * math.sin(t1))
                strips.append((cam.depth(self.cx + self.r * math.cos(tm), self.cy + self.r * math.sin(tm), z0), p0, p1, n))
        for _, p0, p1, n in sorted(strips):
            poly = [cam.proj(p0[0], p0[1], z0), cam.proj(p1[0], p1[1], z0), cam.proj(p1[0], p1[1], z1), cam.proj(p0[0], p0[1], z1)]
            col = lit(self.col, n)
            d.polygon(poly, fill=col + (255,), outline=col + (255,))
        # top: texture square mapped onto the bounding square of the top circle
        if self.top is not None:
            sq = [cam.proj(self.cx - self.r, self.cy - self.r, z1), cam.proj(self.cx + self.r, self.cy - self.r, z1),
                  cam.proj(self.cx - self.r, self.cy + self.r, z1)]
            textured_quad(canvas, self.top, sq)
        else:
            pts = [cam.proj(self.cx + self.r * math.cos(2 * math.pi * i / 96), self.cy + self.r * math.sin(2 * math.pi * i / 96), z1) for i in range(96)]
            d.polygon(pts, fill=lit(self.col, (0, 0, 1)) + (255,))


class Group:
    def __init__(self, items, key_item=None):
        self.items = items; self.key_item = key_item or items[0]

    def key(self, cam):
        return self.key_item.key(cam)

    def draw(self, canvas, cam):
        # the key item (a header's plastic base) is drawn first: the parts above it (its pins) stand on top
        # of it, so depth-sorting them against the base hides the pins behind it
        rest = [i for i in self.items if i is not self.key_item]
        self.key_item.draw(canvas, cam)
        for it in sorted(rest, key=lambda i: i.key(cam)):
            it.draw(canvas, cam)


# ---------------------------------------------------------------- textures for part tops
def seg_display_tex(digit_on, px=60):
    """Top face of a 0.28 in single-digit display, 7.4 x 10 mm, upright with +y = down."""
    W, H = int(7.4 * px), int(10 * px)
    img = Image.new('RGBA', (W, H), (22, 22, 22, 255))
    d = ImageDraw.Draw(img)
    # digit cell: 7.1 mm tall, ~3.9 mm wide, 10 deg slant
    cx, cy = 3.55 * px, 5.0 * px; hh = 3.55 * px; ww = 1.95 * px; t = 0.55 * px; sl = math.tan(math.radians(9))
    def P(x, y):  # x,y relative to centre, y down
        return (cx + x - y * sl, cy + y)
    segs = {
        'a': [(-ww + t, -hh), (ww - t, -hh), (ww - t * 1.5, -hh + t), (-ww + t * 1.5, -hh + t)],
        'g': [(-ww + t, 0), (-ww + t * 1.5, -t / 2), (ww - t * 1.5, -t / 2), (ww - t, 0), (ww - t * 1.5, t / 2), (-ww + t * 1.5, t / 2)],
        'd': [(-ww + t * 1.5, hh - t), (ww - t * 1.5, hh - t), (ww - t, hh), (-ww + t, hh)],
        'f': [(-ww, -hh + t), (-ww + t, -hh + t * 1.5), (-ww + t, -t * 0.8), (-ww, -t * 0.3)],
        'b': [(ww, -hh + t), (ww, -t * 0.3), (ww - t, -t * 0.8), (ww - t, -hh + t * 1.5)],
        'e': [(-ww, t * 0.3), (-ww + t, t * 0.8), (-ww + t, hh - t * 1.5), (-ww, hh - t)],
        'c': [(ww, t * 0.3), (ww, hh - t), (ww - t, hh - t * 1.5), (ww - t, t * 0.8)],
    }
    on = {'2': 'abged', '4': 'fgbc', '0': 'abcdef', '8': 'abcdefg'}.get(digit_on, '')
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    for k, pts in segs.items():
        poly = [P(x, y) for x, y in pts]
        if k in on:
            gd.polygon(poly, fill=(255, 60, 30, 255))
        else:
            d.polygon(poly, fill=(58, 46, 44, 255))
    # dp
    r = 0.3 * px; x, y = P(ww + 0.55 * px, hh - r)
    d.ellipse([x - r, y - r, x + r, y + r], fill=(58, 46, 44, 255))
    halo = glow.filter(ImageFilter.GaussianBlur(px * 0.35))
    img.alpha_composite(halo); img.alpha_composite(halo)
    core = glow.copy()
    img.alpha_composite(core)
    # bright core
    cd = Image.new('RGBA', (W, H), (0, 0, 0, 0)); cdd = ImageDraw.Draw(cd)
    for k, pts in segs.items():
        if k in on:
            cdd.polygon([P(x, y) for x, y in pts], fill=(255, 170, 140, 170))
    img.alpha_composite(cd.filter(ImageFilter.GaussianBlur(px * 0.06)))
    return img


def ecap_top_tex(neg_dir, px=40):
    """8 mm electrolytic top: aluminium with a dark sector on the negative side and a vent cross."""
    D = int(8 * px)
    img = Image.new('RGBA', (D, D), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.ellipse([0, 0, D - 1, D - 1], fill=(200, 204, 208, 255))
    a0 = math.degrees(math.atan2(neg_dir[1], neg_dir[0]))
    d.pieslice([0, 0, D - 1, D - 1], a0 - 55, a0 + 55, fill=(30, 30, 34, 255))
    d.ellipse([D * 0.12, D * 0.12, D * 0.88, D * 0.88], outline=(170, 174, 178, 255), width=int(px * 0.15))
    c = D / 2; L = D * 0.28
    d.line([(c - L, c), (c + L, c)], fill=(150, 154, 158, 255), width=int(px * 0.12))
    d.line([(c, c - L), (c, c + L)], fill=(150, 154, 158, 255), width=int(px * 0.12))
    return img


def chip_top_tex(L, W, label='', px=40, col=(28, 28, 30), dot=True, text_col=(150, 150, 150)):
    img = Image.new('RGBA', (max(2, int(L * px)), max(2, int(W * px))), col + (255,))
    d = ImageDraw.Draw(img)
    if dot:
        r = min(L, W) * px * 0.08
        d.ellipse([r * 1.6, r * 1.6, r * 3.6, r * 3.6], fill=(60, 60, 62, 255))
    if label:
        f = ImageFont.truetype(FONT, max(6, int(min(W, L / max(1, len(label)) * 1.6) * px * 0.42)))
        tw = f.getlength(label)
        d.text(((img.size[0] - tw) / 2, img.size[1] / 2 - f.size * 0.6), label, font=f, fill=text_col + (255,))
    return img


# ---------------------------------------------------------------- build parts from footprints
KEFA_BB = (-2.54, -5.4, 7.62, 5.3)      # KF128 body, without its side keys
J2_H = 14.1   # KF128-5.08-2P-AA, height above board (JLCPCB listing)


def terminal_top_tex(L, W, px=40):
    """Top of a 2-pin 5.08 mm screw terminal: two slotted screw heads over the pins."""
    img = Image.new('RGBA', (int(L * px), int(W * px)), (44, 160, 96, 255))
    d = ImageDraw.Draw(img)
    for u in (2.54, 7.62):
        cx, cy, r = u * px, W * 0.5 * px, 1.75 * px
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(196, 198, 200, 255), outline=(120, 122, 124, 255), width=2)
        d.line([(cx - r * 0.8, cy), (cx + r * 0.8, cy)], fill=(70, 70, 72, 255), width=int(0.35 * px))
    return img


def body_dims(fp):
    bb = fp['fab_bb'] or fp['crt_bb']
    if not bb:
        return None
    return bb


def oriented(fp, bb):
    """centre (board coords), length along local x, width along local y."""
    lx, ly = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
    a = math.radians(-fp['rot'])
    cx = fp['x'] + lx * math.cos(a) - ly * math.sin(a)
    cy = fp['y'] + lx * math.sin(a) + ly * math.cos(a)
    return cx, cy, bb[2] - bb[0], bb[3] - bb[1]


def parts(display_text='24', leds_on=True):
    out = []
    for fp in SC['fps']:
        if fp['layer'] != 'F.Cu':
            continue
        ref, lib = fp['ref'], fp['lib']
        bb = body_dims(fp)
        if ref.startswith(('H', 'JP', 'NT', 'G')) or bb is None:
            continue
        cx, cy, L, W = oriented(fp, bb)
        R = fp['rot']
        if 'PinHeader' in lib:
            pads = fp['pads']
            xs_ = [p['x'] for p in pads]; ys_ = [p['y'] for p in pads]
            bcx, bcy = sum(xs_) / len(xs_), sum(ys_) / len(ys_)
            n = len(pads)
            vertical = max(ys_) - min(ys_) > max(xs_) - min(xs_)
            body = Box(bcx, bcy, 0, 2.5 if vertical else 2.54 * n, 2.54 * n if vertical else 2.5, 2.5, (20, 20, 22))
            pins = [Box(p['x'], p['y'], 0, 0.64, 0.64, 8.5, (214, 175, 72), z0=BOARD_T + 2.5) for p in pads]
            out.append(Group([body] + pins, body))
        elif lib.endswith('CP_Elec_8x10.5'):
            pads = sorted(fp['pads'], key=lambda p: p['num'])
            neg = [p for p in pads if p['num'] == '2'][0]
            ndir = (neg['x'] - fp['x'], neg['y'] - fp['y']); nn = math.hypot(*ndir) or 1
            top = ecap_top_tex((ndir[0] / nn, ndir[1] / nn))
            base = Box(fp['x'], fp['y'], R, 8.3, 8.3, 1.0, (25, 25, 27))
            out.append(Cyl(fp['x'], fp['y'], 4.0, 10.5, (190, 194, 198), top=top, base=base))
        elif ref.startswith('DS'):
            digit = display_text[0] if ref == 'DS1' else display_text[1]
            # body 7.4 (x) by 10 (y), upright
            out.append(Box(fp['x'], fp['y'], 0, 7.4, 10.0, 6.0, (235, 235, 230), top=seg_display_tex(digit), topcol=(22, 22, 22)))
        elif 'Kefa_KF128' in lib:
            ccx, ccy, LL, WW = oriented(fp, KEFA_BB)
            out.append(Box(ccx, ccy, R, LL, WW, J2_H, (40, 150, 90), top=terminal_top_tex(LL, WW)))
        elif ref == 'J1':
            out.append(Box(cx, cy, R, L, W, 11.0, (24, 24, 26), top=chip_top_tex(L, W, '', col=(26, 26, 28), dot=False)))
        elif ref == 'J2':
            # 2-pin 5.08 mm screw terminal (KF128) from its F.Fab outline; screw heads on top
            ccx, ccy, LL, WW = oriented(fp, (-2.54, -5.2, 7.62, 4.6))
            out.append(Box(ccx, ccy, R, LL, WW, J2_H, (40, 150, 90), top=terminal_top_tex(LL, WW)))
        elif ref == 'L1':
            out.append(Box(cx, cy, R, 13.6, 12.4, 6.0, (52, 54, 56), top=chip_top_tex(13.6, 12.4, '6R8', col=(58, 60, 62), dot=False, text_col=(190, 190, 190))))
        elif ref == 'L2':
            out.append(Box(cx, cy, R, 4.1, 4.1, 3.0, (60, 62, 64), top=chip_top_tex(4.1, 4.1, '6R8', col=(64, 66, 68), dot=False, text_col=(190, 190, 190))))
        elif ref == 'F1':
            out.append(Box(cx, cy, R, L, W * 0.9, 2.4, (236, 230, 214)))
        elif ref == 'D1':
            out.append(Box(cx, cy, R, 4.3, 3.6, 2.2, (30, 30, 32)))
        elif ref.startswith('D') and 'LED' in lib:
            col = (120, 255, 110) if leds_on else (215, 235, 215)
            out.append(Box(cx, cy, R, 2.0, 1.25, 0.8, (230, 235, 230), topcol=col))
        elif ref.startswith('U') or ref.startswith('Q'):
            h = 0.75 if 'QFN' in lib else (0.95 if 'TSDSON' in lib else 1.1)
            Lb, Wb = (L, W)
            if 'SOT-23' in lib:
                Lb, Wb = (1.6, 2.9)
            out.append(Box(cx, cy, R, Lb, Wb, h, (30, 30, 32), top=chip_top_tex(Lb, Wb, '', col=(32, 32, 34))))
        elif ref.startswith('R'):
            if '2512' in lib:
                out.append(Box(cx, cy, R, 5.0, 3.2, 0.6, (30, 30, 30)))
            else:
                out.append(Box(cx, cy, R, 1.0, 0.8, 0.45, (25, 25, 25)))
        elif ref.startswith('C'):
            if '1206' in lib:
                out.append(Box(cx, cy, R, 2.4, 1.6, 1.2, (184, 140, 92)))
            else:
                out.append(Box(cx, cy, R, 1.0, 0.8, 0.8, (184, 140, 92)))
        else:
            out.append(Box(cx, cy, R, L, W, 1.0, (90, 90, 90)))
    return out


# ---------------------------------------------------------------- scene render
def render(cam, size, S_tex, display_text='24', crop=None, shadow=True):
    W, H = size
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    # shadow
    corners = [(BX0, BY0), (BX1, BY0), (BX1, BY1), (BX0, BY1)]
    if shadow:
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
        off = 3.0
        sd.polygon([cam.proj(x + off * 0.4, y + off, -2.0) for x, y in corners], fill=(0, 0, 0, 110))
        sh = sh.filter(ImageFilter.GaussianBlur(cam.K * 3.0))
        canvas.alpha_composite(sh)
    d = ImageDraw.Draw(canvas)
    # board edges
    for i in range(4):
        (xa, ya), (xb, yb) = corners[i], corners[(i + 1) % 4]
        nx, ny = (yb - ya), -(xb - xa)
        mx, my = (xa + xb) / 2 - (BX0 + BX1) / 2, (ya + yb) / 2 - (BY0 + BY1) / 2
        if nx * mx + ny * my < 0:
            nx, ny = -nx, -ny
        if cam.facing(nx, ny, 0):
            poly = [cam.proj(xa, ya, 0), cam.proj(xb, yb, 0), cam.proj(xb, yb, BOARD_T), cam.proj(xa, ya, BOARD_T)]
            d.polygon(poly, fill=lit(EDGE, (nx, ny, 0)) + (255,))
    tex = board_texture(S_tex)
    # lighting on the board top: flat
    k = 0.5 + 0.6 * max(0.0, float(LIGHT[2]))
    arr = np.array(tex).astype(np.float32); arr[..., :3] *= min(1.08, k); tex = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    textured_quad(canvas, tex, (cam.proj(BX0, BY0, BOARD_T), cam.proj(BX0 + tex.size[0] / S_tex, BY0, BOARD_T),
                                cam.proj(BX0, BY0 + tex.size[1] / S_tex, BOARD_T)))
    for p in sorted(parts(display_text), key=lambda o: o.key(cam)):
        p.draw(canvas, cam)
    return canvas


def hero():
    SS = 2
    W, H = 2400 * SS, 1700 * SS
    K = 21.5 * SS
    cam = Cam(az=-18, el=50, K=K, ox=0, oy=0)
    # centre the board
    pts = [cam.proj(x, y, z) for x in (BX0, BX1) for y in (BY0, BY1) for z in (0, 14)]
    minx, maxx = min(p[0] for p in pts), max(p[0] for p in pts)
    miny, maxy = min(p[1] for p in pts), max(p[1] for p in pts)
    cam.ox = (W - (maxx - minx)) / 2 - minx
    cam.oy = (H - (maxy - miny)) / 2 - miny
    img = render(cam, (W, H), S_tex=40)
    img = img.resize((W // SS, H // SS), Image.LANCZOS)
    bbox = img.getbbox()
    pad = 40
    img = img.crop((max(0, bbox[0] - pad), max(0, bbox[1] - pad), min(img.size[0], bbox[2] + pad), min(img.size[1], bbox[3] + pad)))
    img.save(PRE + 'board_3d.png', optimize=True)
    print('board_3d.png', img.size)


if __name__ == '__main__':
    which = sys.argv[1] if len(sys.argv) > 1 else 'hero'
    if which == 'hero':
        hero()


def pinout():
    SS = 2
    u = SS                                # 1 final pixel
    K = 30.0 * SS                         # px per mm
    x0, x1, y0, y1 = 94.2, 107.0, 99.0, 123.9
    if BOARD == '1ch':
        y1 = 117.5
    col_w = 560 * u                       # label column
    W = int((x1 - x0) * K) + col_w
    H = int((y1 - y0) * K) + 70 * u
    cam = Cam(az=0, el=90, K=K, ox=col_w - x0 * K, oy=-y0 * K + 10 * u)
    full = Image.new('RGBA', (W, H), (255, 255, 255, 255))
    full.alpha_composite(render(cam, (W, H), S_tex=K, shadow=False))
    d = ImageDraw.Draw(full)
    bx = cam.proj(BX0, 0, 0)[0]
    d.rectangle([0, 0, bx - 1, H], fill=(255, 255, 255, 255))
    by1 = cam.proj(0, y1, 0)[1]
    d.rectangle([0, by1, W, H], fill=(255, 255, 255, 255))
    fp = {f['ref']: f for f in SC['fps']}
    pins = [
        ('J3', '5', 'EN_A' if BOARD == '1ch' else 'EN_B',
         'Output on/off (host GPIO)' if BOARD == '1ch' else 'Channel B on/off (host GPIO)', (46, 160, 67)),
        ('J3', '4', 'SCL', 'I\u00b2C clock', (214, 160, 0)),
        ('J3', '3', 'SDA', 'I\u00b2C data', (30, 110, 220)),
        ('J3', '2', 'VLOGIC', "Host's logic voltage, 3.3 V or 5 V", (220, 120, 20)),
        ('J3', '1', 'GND', 'Ground', (40, 40, 40)),
        ('J4', '2', '5V', 'Channel A output, 5.1 V 2 A', (210, 40, 40)),
        ('J4', '1', 'GND', 'Ground', (40, 40, 40)),
    ]
    pins = [p for p in pins if p[0] in fp]
    f_big = ImageFont.truetype(FONTB, 22 * u)
    f_sm = ImageFont.truetype(FONT, 17 * u)
    f_hdr = ImageFont.truetype(FONTB, 22 * u)
    lab_x = 16 * u; pill_w = 168 * u; ph = 34 * u
    for ref, num, name, desc, col in pins:
        p = [q for q in fp[ref]['pads'] if q['num'] == num][0]
        px, py = cam.proj(p['x'], p['y'], BOARD_T + 11)
        d.line([(lab_x + pill_w, py), (px - 0.75 * K, py)], fill=col + (255,), width=3 * u)
        r = 0.62 * K
        d.ellipse([px - r, py - r, px + r, py + r], outline=col + (255,), width=4 * u)
        d.rounded_rectangle([lab_x, py - ph / 2, lab_x + pill_w, py + ph / 2], radius=ph / 2, fill=col + (255,))
        d.text((lab_x + 14 * u, py - 14 * u), '%s   %s' % (num, name), font=f_big, fill=(255, 255, 255, 255))
        # description on a white tag above the leader line
        tw = f_sm.getlength(desc)
        tx = lab_x + pill_w + 10 * u
        d.rectangle([tx - 4 * u, py - 27 * u, tx + tw + 4 * u, py - 5 * u], fill=(255, 255, 255, 235))
        d.text((tx, py - 26 * u), desc, font=f_sm, fill=(60, 60, 60, 255))
    for ref, title in (('J3', 'J3   Host connection'), ('J4', 'J4   Channel A (5 V output)')):
        if ref not in fp:
            continue
        ys_ = [cam.proj(q['x'], q['y'], 0)[1] for q in fp[ref]['pads']]
        d.text((lab_x, min(ys_) - 1.55 * K - 12 * u), title, font=f_hdr, fill=(20, 20, 20, 255))
    d.text((lab_x, H - 48 * u), 'Pin 1 %sis the square pad, nearest the bottom edge of the board.' % ('' if BOARD == '1ch' else 'of each header '),
           font=f_sm, fill=(60, 60, 60, 255))
    full = full.resize((W // SS, H // SS), Image.LANCZOS).convert('RGB')
    full.save(PRE + 'pinout_headers.png', optimize=True)
    print('pinout_headers.png', full.size)

if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'pinout':
    pinout()
