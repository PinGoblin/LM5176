"""Mechanical drawing of the board from scene.json (Edge.Cuts outline, mounting holes, connector positions).

    python3 mechanical.py       -> mechanical.png       (2 Channel board)
    python3 mechanical.py 1ch   -> 1ch_mechanical.png   (1 Channel board)

Board outline, hole positions and connector positions come from the PCB file.
Component heights are the tallest parts' nominal body heights (HEIGHTS below).
"""
import json, math, sys
from PIL import Image, ImageDraw, ImageFont

ONE = '1ch' in sys.argv          # the 1 Channel board: J1 and J2 are both screw terminals
SC = json.load(open('scene-1ch.json' if ONE else 'scene.json'))
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONTB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

BOARD_T = 1.6          # PCB thickness (stack-up 1.59 mm)
HOLE_D = 2.7           # mounting holes, M2.5
HEIGHTS = {'J1': 11.0, 'C2': 10.5, 'C29': 10.5, 'J3': 8.5, 'DS1': 6.1, 'L1': 6.0, 'J2': 14.1}
if ONE:
    HEIGHTS['J1'] = 14.1
LEADS = 2.0            # through-hole leads trimmed to this length below the board

xs = [p[0] for o in SC['outline'] for p in o]; ys = [p[1] for o in SC['outline'] for p in o]
X0, X1, Y0, Y1 = min(xs), max(xs), min(ys), max(ys)
BW, BH = X1 - X0, Y1 - Y0
FP = {f['ref']: f for f in SC['fps']}
HOLES = sorted([(FP[r]['x'] - X0, FP[r]['y'] - Y0) for r in ('H1', 'H2', 'H3', 'H4')])
CR = 3.0               # corner radius (Edge.Cuts arcs)

SS = 2; S = 11.0 * SS  # px per mm
INK = (20, 20, 20); DIM = (25, 80, 170); GREY = (120, 120, 120); FILL = (226, 240, 230)
fs = ImageFont.truetype(FONT, 15 * SS); fb = ImageFont.truetype(FONTB, 18 * SS); ft = ImageFont.truetype(FONTB, 15 * SS)


def arrow(d, a, b, col=DIM, w=2):
    d.line([a, b], fill=col, width=w * SS)
    for p, q in ((a, b), (b, a)):
        ang = math.atan2(q[1] - p[1], q[0] - p[0]); L = 10 * SS; s = 0.35
        d.polygon([p, (p[0] + L * math.cos(ang + s), p[1] + L * math.sin(ang + s)),
                   (p[0] + L * math.cos(ang - s), p[1] + L * math.sin(ang - s))], fill=col)


def text_c(d, xy, t, f=fs, col=DIM, bg=(255, 255, 255)):
    w = f.getlength(t); h = f.size
    x, y = xy[0] - w / 2, xy[1] - h / 2 - 2 * SS
    d.rectangle([x - 4 * SS, y, x + w + 4 * SS, y + h + 4 * SS], fill=bg)
    d.text((x, y), t, font=f, fill=col)


def text_v(img, xy, t, f=fs, col=DIM):
    w = int(f.getlength(t)) + 8 * SS; h = f.size + 8 * SS
    tile = Image.new('RGB', (w, h), (255, 255, 255)); ImageDraw.Draw(tile).text((4 * SS, 2 * SS), t, font=f, fill=col)
    tile = tile.rotate(90, expand=True)
    img.paste(tile, (int(xy[0] - tile.size[0] / 2), int(xy[1] - tile.size[1] / 2)))


def hdim(d, x1, x2, y, ext_from, label):
    for x in (x1, x2):
        d.line([(x, ext_from), (x, y + 6 * SS)], fill=GREY, width=1 * SS)
    arrow(d, (x1, y), (x2, y)); text_c(d, ((x1 + x2) / 2, y), label)


def vdim(img, d, y1, y2, x, ext_from, label):
    for y in (y1, y2):
        d.line([(ext_from, y), (x + (6 * SS if x > ext_from else -6 * SS), y)], fill=GREY, width=1 * SS)
    arrow(d, (x, y1), (x, y2)); text_v(img, (x, (y1 + y2) / 2), label)


def main():
    W, H = int(BW * S + 560 * SS), int(BH * S + (620 if ONE else 560) * SS)
    img = Image.new('RGB', (W, H), (255, 255, 255)); d = ImageDraw.Draw(img)
    ox, oy = 150 * SS, 190 * SS
    P = lambda x, y: (ox + x * S, oy + y * S)
    d.text((24 * SS, 20 * SS), 'PinGoblin %d Channel DC to DC Converter: mechanical drawing' % (1 if ONE else 2), font=fb, fill=INK)
    d.text((24 * SS, 48 * SS), 'All dimensions in mm. Top view, DC %s (J1) at the top.' % ('input' if ONE else 'jack'), font=fs, fill=GREY)
    # board
    d.rounded_rectangle([P(0, 0), P(BW, BH)], radius=CR * S, fill=FILL, outline=INK, width=3 * SS)
    for hx, hy in HOLES:
        r = HOLE_D / 2 * S; cx, cy = P(hx, hy)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255), outline=INK, width=2 * SS)
        d.line([(cx - r - 8 * SS, cy), (cx + r + 8 * SS, cy)], fill=GREY, width=1 * SS)
        d.line([(cx, cy - r - 8 * SS), (cx, cy + r + 8 * SS)], fill=GREY, width=1 * SS)
    # connector outlines (body footprint) and openings
    for ref, lab in (('J1', 'J1'), ('J2', 'J2')):
        f = FP[ref]; bb = (-2.54, -5.4, 7.62, 5.3) if ONE else f['fab_bb']; a = math.radians(-f['rot'])
        pts = [(f['x'] + u * math.cos(a) - v * math.sin(a) - X0, f['y'] + u * math.sin(a) + v * math.cos(a) - Y0)
               for u, v in ((bb[0], bb[1]), (bb[2], bb[1]), (bb[2], bb[3]), (bb[0], bb[3]))]
        d.polygon([P(*p) for p in pts], fill=(200, 200, 200), outline=INK)
        cx = sum(p[0] for p in pts) / 4; cy = sum(p[1] for p in pts) / 4
        text_c(d, P(cx, cy), lab, ft, INK, (200, 200, 200))
    # J1 and J2 centre lines (for enclosure openings)
    mid = lambda ref, k: sum(p[k] for p in FP[ref]['pads']) / len(FP[ref]['pads'])
    j1x = (mid('J1', 'x') if ONE else FP['J1']['x']) - X0
    j2x = mid('J2', 'x') - X0
    j2 = [p for p in FP['J2']['pads'] if p['num'] in ('1', '2')]; j2y = sum(p['y'] for p in j2) / 2 - Y0
    d.line([P(j1x, -1.5), P(j1x, 14)], fill=(200, 60, 60), width=1 * SS)
    if ONE:
        d.line([P(j2x, BH - 14), P(j2x, BH + 1.5)], fill=(200, 60, 60), width=1 * SS)
    else:
        d.line([P(BW - 22, j2y), P(BW + 1.5, j2y)], fill=(200, 60, 60), width=1 * SS)
    # overall dimensions
    hdim(d, P(0, 0)[0], P(BW, 0)[0], P(0, BH)[1] + 70 * SS, P(0, BH)[1] + 4 * SS, '%.1f' % BW)
    vdim(img, d, P(0, 0)[1], P(0, BH)[1], P(BW, 0)[0] + 110 * SS, P(BW, 0)[0] + 4 * SS, '%.1f' % BH)
    # hole pitch
    (hx0, hy0), (hx1, hy1) = HOLES[0], HOLES[-1]
    hdim(d, P(hx0, 0)[0], P(hx1, 0)[0], P(0, BH)[1] + 34 * SS, P(0, hy1)[1], '%.1f' % (hx1 - hx0))
    vdim(img, d, P(0, hy0)[1], P(0, hy1)[1], P(BW, 0)[0] + 70 * SS, P(hx1, 0)[0], '%.1f' % (hy1 - hy0))
    # hole to edge (top-left), 3.5 both ways
    hdim(d, P(0, 0)[0], P(hx0, 0)[0], P(0, 0)[1] - 34 * SS, P(0, hy0)[1], '%.1f' % hx0)
    vdim(img, d, P(0, 0)[1], P(0, hy0)[1], P(0, 0)[0] - 40 * SS, P(hx0, 0)[0], '%.1f' % hy0)
    # J1 position from the left edge
    hdim(d, P(0, 0)[0], P(j1x, 0)[0], P(0, 0)[1] - 74 * SS, P(0, 0)[1] - 30 * SS, 'J1 centre %.1f' % j1x)
    d.line([P(j1x, -1.5), (P(j1x, 0)[0], P(0, 0)[1] - 80 * SS)], fill=GREY, width=1 * SS)
    # J2 position from the top edge
    if ONE:
        hdim(d, P(0, 0)[0], P(j2x, 0)[0], P(0, BH)[1] + 106 * SS, P(0, BH)[1] + 74 * SS, 'J2 centre %.1f' % j2x)
        d.line([P(j2x, BH + 1.5), (P(j2x, 0)[0], P(0, BH)[1] + 112 * SS)], fill=GREY, width=1 * SS)
    else:
        vdim(img, d, P(0, 0)[1], P(0, j2y)[1], P(BW, 0)[0] + 150 * SS, P(BW, 0)[0] + 112 * SS, 'J2 centre %.1f' % j2y)
        d.line([P(BW + 1.5, j2y), (P(BW, 0)[0] + 156 * SS, P(0, j2y)[1])], fill=GREY, width=1 * SS)
    # hole callout
    cx, cy = P(hx0, hy1)
    d.line([(cx + 10 * SS, cy - 10 * SS), (cx + 70 * SS, cy - 60 * SS), (cx + 90 * SS, cy - 60 * SS)], fill=DIM, width=2 * SS)
    d.text((cx + 94 * SS, cy - 70 * SS), '4 × Ø%.1f (M2.5)' % HOLE_D, font=fs, fill=DIM)
    cx, cy = P(BW, BH)
    d.text((cx - 150 * SS, cy + 6 * SS), 'Corners R%.1f' % CR, font=fs, fill=DIM)
    # side view (looking from the bottom edge), heights
    top_h = max(HEIGHTS.values())
    sy = P(0, BH)[1] + (300 if ONE else 240) * SS        # board top surface line in the side view
    gx0 = P(0, 0)[0]
    d.text((24 * SS, sy - 40 * SS), 'Side view', font=ft, fill=INK)
    d.rectangle([P(0, 0)[0], sy, P(BW, 0)[0], sy + BOARD_T * S], fill=(60, 120, 70), outline=INK)
    for ref, h in HEIGHTS.items():
        f = FP[ref]; bb = f['fab_bb'] or f['crt_bb']
        if ONE and ref in ('J1', 'J2'):
            bb = (-2.54, -5.4, 7.62, 5.3)
        a = math.radians(-f['rot'])
        xs_ = [f['x'] + u * math.cos(a) - v * math.sin(a) - X0 for u in (bb[0], bb[2]) for v in (bb[1], bb[3])]
        if ref == 'J3':
            xs_ = [f['x'] - X0 - 1.25, f['x'] - X0 + 1.25]
        if ref.startswith('C'):
            xs_ = [f['x'] - X0 - 4, f['x'] - X0 + 4]
        d.rectangle([P(min(xs_), 0)[0], sy - h * S, P(max(xs_), 0)[0], sy], fill=(215, 215, 215), outline=INK)
    # leads below
    for ref in ('J1', 'J2', 'J3', 'J4', 'DS1', 'DS2'):
        if ref not in FP:
            continue
        for p in FP[ref]['pads']:
            if p['type'] == 'thru_hole' and p['num']:
                x = P(p['x'] - X0, 0)[0]
                d.line([(x, sy + BOARD_T * S), (x, sy + (BOARD_T + LEADS) * S)], fill=(150, 150, 150), width=2 * SS)
    xr = P(BW, 0)[0]
    # thickness, height above, leads below, overall
    def vd(y1, y2, x, lab):
        d.line([(xr + 4 * SS, y1), (x + 6 * SS, y1)], fill=GREY, width=1 * SS)
        d.line([(xr + 4 * SS, y2), (x + 6 * SS, y2)], fill=GREY, width=1 * SS)
        arrow(d, (x, y1), (x, y2)); d.text((x + 10 * SS, (y1 + y2) / 2 - 9 * SS), lab, font=fs, fill=DIM)
    vd(sy - top_h * S, sy, xr + 40 * SS, '%.1f max above board' % top_h)
    vd(sy, sy + BOARD_T * S, xr + 40 * SS, '')
    d.text((xr + 50 * SS, sy + BOARD_T * S / 2 - 9 * SS), '%.1f board' % BOARD_T, font=fs, fill=DIM)
    vd(sy + BOARD_T * S, sy + (BOARD_T + LEADS) * S, xr + 40 * SS, '')
    d.text((xr + 50 * SS, sy + (BOARD_T + LEADS / 2 + 0.9) * S), '%.1f leads below' % LEADS, font=fs, fill=DIM)
    tot = top_h + BOARD_T + LEADS
    vd(sy - top_h * S, sy + (BOARD_T + LEADS) * S, xr + 280 * SS, '%.1f overall' % tot)
    d.text((gx0, sy + (BOARD_T + LEADS) * S + 24 * SS),
           ('Tallest parts: J1 and J2 screw terminals %.1f, C2 and C29 capacitors %.1f, header pins %.1f above the board.'
            % (HEIGHTS['J2'], HEIGHTS['C2'], HEIGHTS['J3'])) if ONE else
           'Tallest parts: J2 screw terminal %.1f, J1 DC jack %.1f, C2 and C29 capacitors %.1f, header pins %.1f above the board.' % (HEIGHTS['J2'], HEIGHTS['J1'], HEIGHTS['C2'], HEIGHTS['J3']),
           font=fs, fill=GREY)
    d.text((gx0, sy + (BOARD_T + LEADS) * S + 48 * SS),
           'No parts on the underside. Use standoffs of at least 4 mm to clear the through-hole leads.', font=fs, fill=GREY)
    img = img.crop((0, 0, W, min(H, int(sy + (BOARD_T + LEADS) * S + 90 * SS))))
    img = img.resize((img.size[0] // SS, img.size[1] // SS), Image.LANCZOS)
    name = '1ch_mechanical.png' if ONE else 'mechanical.png'
    img.save(name, optimize=True)
    print(name, img.size, 'board %.1f x %.1f' % (BW, BH), 'holes', HOLES, 'J1x', j1x, 'J2y', j2y)


if __name__ == '__main__':
    main()
