"""Manual diagrams rendered from the scene file (same renderer as render.py; add 1ch for the 1 Channel board).

    python3 diagrams.py positions  -> board_positions.png (top view, connectors, LEDs, display, ADDR jumper)
    python3 diagrams.py power      -> pinout_power.png    (J1 DC input and J2 output)
"""
import sys
from PIL import Image, ImageDraw, ImageFont
from render import SC, BOARD, PRE, Cam, render, BX0, BX1, BY0, BY1, FONT, FONTB, BOARD_T

FP = {f['ref']: f for f in SC['fps']}
INK = (30, 30, 30, 255); GREY = (80, 80, 80, 255); WHITE = (255, 255, 255, 255)


def centre(ref):
    ps = [p for p in FP[ref]['pads'] if p['type'] != 'np_thru_hole' and p['num']]
    return sum(p['x'] for p in ps) / len(ps), sum(p['y'] for p in ps) / len(ps)


def top_view(x0, x1, y0, y1, K, left, right, top=0, bottom=0):
    W = int((x1 - x0) * K + left + right); H = int((y1 - y0) * K + top + bottom)
    cam = Cam(az=0, el=90, K=K, ox=left - x0 * K, oy=top - y0 * K)
    img = Image.new('RGBA', (W, H), WHITE)
    img.alpha_composite(render(cam, (W, H), S_tex=K, shadow=False))
    return img, cam


def callout(d, cam, xy, label, desc, side, ty, col, fonts, colx, K):
    fb, fs = fonts
    px, py = cam.proj(xy[0], xy[1], BOARD_T)
    SS = 2; r = 6 * SS
    if side == 'L':
        tx = colx; ex = colx + max(fb.getlength(label), fs.getlength(desc)) + 14 * SS
        d.line([(ex, ty), (ex + 20 * SS, ty), (px, py)], fill=col, width=3 * SS)
        d.text((tx, ty - 28 * SS), label, font=fb, fill=INK)
        d.text((tx, ty + 4 * SS), desc, font=fs, fill=GREY)
    else:
        tx = colx; ex = colx - 14 * SS
        d.line([(ex, ty), (ex - 20 * SS, ty), (px, py)], fill=col, width=3 * SS)
        d.text((tx, ty - 28 * SS), label, font=fb, fill=INK)
        d.text((tx, ty + 4 * SS), desc, font=fs, fill=GREY)
    d.ellipse([px - r, py - r, px + r, py + r], fill=col, outline=WHITE, width=2)


def positions():
    SS = 2; K = 13.0 * SS
    L, R, T, B = 340 * SS, 390 * SS, 40 * SS, 60 * SS
    img, cam = top_view(BX0, BX1, BY0, BY1, K, L, R, T, B)
    d = ImageDraw.Draw(img)
    fb = ImageFont.truetype(FONTB, 21 * SS); fs = ImageFont.truetype(FONT, 17 * SS)
    blue = (25, 95, 200, 255); green = (30, 150, 60, 255); red = (200, 40, 40, 255); orange = (220, 120, 20, 255)
    by = lambda y: cam.proj(0, y, 0)[1]
    if BOARD == '1ch':
        left = [
            ('JP1', centre('JP1'), 'ADDR jumper (JP1)', 'I²C address select', orange, by(74)),
            ('D2', centre('D2'), 'D2  Power LED', 'Green: input power present', green, by(81)),
            ('DS', ((FP['DS1']['x'] + FP['DS2']['x']) / 2, FP['DS1']['y']), 'DS1, DS2  Display', 'Output voltage setting', red, by(89)),
            ('J3', centre('J3'), 'J3  Host connection', '5-pin header: I²C, EN_A, VLOGIC', blue, by(108)),
        ]
        right = [
            ('J1', centre('J1'), 'J1  DC input', 'Screw terminal: 12–30 V', blue, by(79)),
            ('D3', centre('D3'), 'D3  Output LED', 'Green: output has voltage', green, by(115)),
            ('J2', centre('J2'), 'J2  Output', 'Screw terminal: 6–30 V, 5 A', blue, by(131)),
        ]
    else:
        left = [
            ('JP1', centre('JP1'), 'ADDR jumper (JP1)', 'I²C address select', orange, by(88)),
            ('J3', centre('J3'), 'J3  Host connection', '5-pin header: I²C, EN_B, VLOGIC', blue, by(105)),
            ('J4', centre('J4'), 'J4  Channel A output', '2-pin header: 5.1 V, 2 A', blue, by(120)),
            ('DS', ((FP['DS1']['x'] + FP['DS2']['x']) / 2, FP['DS1']['y']), 'DS1, DS2  Display', 'Channel B setting', red, by(134)),
        ]
        right = [
            ('J1', centre('J1'), 'J1  DC input', '5.5 × 2.1 mm jack, centre +', blue, by(84)),
            ('J2', centre('J2'), 'J2  Channel B output', 'Screw terminal: 6–30 V, 5 A', blue, by(116)),
            ('D2', centre('D2'), 'D2  Channel A LED', 'Green: 5 V output on', green, by(128)),
            ('D3', centre('D3'), 'D3  Channel B LED', 'Green: Channel B has voltage', green, by(138)),
        ]
    for _, xy, lab, desc, col, ty in left:
        callout(d, cam, xy, lab, desc, 'L', ty, col, (fb, fs), 16 * SS, K)
    xr = cam.proj(BX1, 0, 0)[0] + 50 * SS
    for _, xy, lab, desc, col, ty in right:
        callout(d, cam, xy, lab, desc, 'R', ty, col, (fb, fs), xr, K)
    d.text((16 * SS, img.size[1] - 40 * SS), ('Top view, DC input at the top.' if BOARD == '1ch' else 'Top view, DC jack at the top.') + ' Board 69 × 65.5 mm.', font=fs, fill=GREY)
    img = img.resize((img.size[0] // SS, img.size[1] // SS), Image.LANCZOS).convert('RGB')
    img.save(PRE + 'board_positions.png', optimize=True)
    print('board_positions.png', img.size)


def pill(d, x, y, text, col, f, h):
    w = f.getlength(text) + 28
    d.rounded_rectangle([x, y - h / 2, x + w, y + h / 2], radius=h / 2, fill=col)
    d.text((x + 14, y - h / 2 + (h - f.size) / 2 - 2), text, font=f, fill=WHITE)
    return w


def power():
    SS = 2; K = 22.0 * SS
    fb = ImageFont.truetype(FONTB, 22 * SS); fs = ImageFont.truetype(FONT, 17 * SS); fh = ImageFont.truetype(FONTB, 22 * SS)
    red = (210, 40, 40, 255); blk = (40, 40, 40, 255)
    panels = []
    # J1 panel: top view of the jack beside an end-on view of its opening
    img, cam = top_view(123.0, 140.0, 75.0, 92.0, K, 600 * SS, 40 * SS, 70 * SS, 40 * SS)
    d = ImageDraw.Draw(img)
    bx = cam.proj(123.0, 0, 0)[0]; d.rectangle([0, 0, bx - 1, img.size[1]], fill=WHITE)
    d.rectangle([0, 0, img.size[0], cam.proj(0, 75.0, 0)[1] - 1], fill=WHITE)
    d.rectangle([0, cam.proj(0, 92.0, 0)[1], img.size[0], img.size[1]], fill=WHITE)
    d.text((16 * SS, 14 * SS), 'J1   DC input (5.5 \u00d7 2.1 mm jack)', font=fh, fill=INK)
    # arrow: plug enters from the top edge
    jx, jy = cam.proj(131.5, 75.0, 0)
    d.line([(jx, jy - 8 * SS), (jx, jy - 44 * SS)], fill=INK, width=3 * SS)
    d.polygon([(jx - 9 * SS, jy - 16 * SS), (jx + 9 * SS, jy - 16 * SS), (jx, jy - 4 * SS)], fill=INK)
    d.text((jx + 14 * SS, jy - 46 * SS), 'Plug inserts here', font=fs, fill=GREY)
    # end-on view of the jack opening, 1 mm = E px
    E = 17 * SS; cx = 330 * SS; cy = 250 * SS
    d.text((16 * SS, 72 * SS), 'Looking into the jack', font=fs, fill=GREY)
    d.rounded_rectangle([cx - 5.25 * E, cy - 5.5 * E, cx + 5.25 * E, cy + 5.5 * E], radius=0.6 * E, fill=(30, 30, 32, 255))
    d.ellipse([cx - 3.2 * E, cy - 3.2 * E, cx + 3.2 * E, cy + 3.2 * E], fill=(70, 70, 72, 255), outline=(200, 200, 200, 255), width=2 * SS)
    d.ellipse([cx - 1.0 * E, cy - 1.0 * E, cx + 1.0 * E, cy + 1.0 * E], fill=(214, 175, 72, 255))
    # labels
    lx = 16 * SS
    w = pill(d, lx, cy - 3.0 * E, '+  Centre pin', red, fb, 36 * SS)
    d.line([(lx + w, cy - 3.0 * E), (cx - 0.3 * E, cy - 0.3 * E)], fill=red, width=3 * SS)
    d.text((lx, cy - 3.0 * E + 22 * SS), 'Positive', font=fs, fill=GREY)
    w = pill(d, lx, cy + 3.4 * E, '\u2212  Sleeve', blk, fb, 36 * SS)
    d.line([(lx + w, cy + 3.4 * E), (cx - 2.6 * E, cy + 2.0 * E)], fill=blk, width=3 * SS)
    d.text((lx, cy + 3.4 * E + 22 * SS), 'Negative (ground)', font=fs, fill=GREY)
    # centre-positive symbol
    sy = img.size[1] - 34 * SS
    t = 'Use a regulated 12 V or 24 V adapter marked'
    d.text((16 * SS, sy - 12 * SS), t, font=fs, fill=GREY)
    sx = 16 * SS + fs.getlength(t) + 22 * SS; yy = sy
    d.text((sx, yy - 15 * SS), '\u2212', font=fb, fill=INK)
    d.line([(sx + 18 * SS, yy), (sx + 36 * SS, yy)], fill=INK, width=2 * SS)
    d.arc([sx + 34 * SS, yy - 13 * SS, sx + 60 * SS, yy + 13 * SS], 40, 320, fill=INK, width=3 * SS)
    d.ellipse([sx + 42 * SS, yy - 5 * SS, sx + 52 * SS, yy + 5 * SS], fill=INK)
    d.line([(sx + 47 * SS, yy), (sx + 80 * SS, yy)], fill=INK, width=2 * SS)
    d.text((sx + 86 * SS, yy - 15 * SS), '+', font=fb, fill=INK)
    panels.append(img)
    # J2 panel: bottom-right corner around the screw terminal
    img2, cam2 = top_view(143.0, 164.0, 118.0, 140.5, K, 520 * SS, 130 * SS, 70 * SS, 40 * SS)
    d = ImageDraw.Draw(img2)
    bx = cam2.proj(143.0, 0, 0)[0]; d.rectangle([0, 0, bx - 1, img2.size[1]], fill=WHITE)
    d.rectangle([0, 0, img2.size[0], cam2.proj(0, 118.0, 0)[1] - 1], fill=WHITE)
    d.text((16 * SS, 14 * SS), 'J2   Channel B output (screw terminal)', font=fh, fill=INK)
    p1 = [p for p in FP['J2']['pads'] if p['num'] == '1'][0]; p2 = [p for p in FP['J2']['pads'] if p['num'] == '2'][0]
    rows = [('−  GND', 'Negative (ground)', blk, p1), ('+  VB', 'Positive: 6–30 V, up to 5 A, set by the host', red, p2)]
    for i, (name, desc, col, p) in enumerate(rows):
        px, py = cam2.proj(p['x'], p['y'], BOARD_T + 6)
        ty = py
        w = pill(d, 16 * SS, ty, name, col, fb, 36 * SS)
        d.line([(16 * SS + w, ty), (px - 0.4 * K, py)], fill=col, width=3 * SS)
        r = 0.75 * K; d.ellipse([px - r, py - r, px + r, py + r], outline=col, width=4 * SS)
        d.text((16 * SS, ty + 22 * SS), desc, font=fs, fill=GREY)
    ax, ay = cam2.proj(164.0, (p1['y'] + p2['y']) / 2, 0)
    d.line([(ax + 10 * SS, ay), (ax + 60 * SS, ay)], fill=INK, width=3 * SS)
    d.polygon([(ax + 18 * SS, ay - 9 * SS), (ax + 18 * SS, ay + 9 * SS), (ax + 6 * SS, ay)], fill=INK)
    d.text((ax + 12 * SS, ay + 14 * SS), 'Wires', font=fs, fill=GREY)
    d.text((16 * SS, img2.size[1] - 30 * SS), 'The wires enter from the right-hand edge. The board is marked + and − beside the terminal.',
           font=fs, fill=GREY)
    panels.append(img2)
    W = max(p.size[0] for p in panels); H = sum(p.size[1] for p in panels) + 20 * SS
    out = Image.new('RGBA', (W, H), WHITE); y = 0
    for p in panels:
        out.alpha_composite(p, (0, y)); y += p.size[1] + 20 * SS
    out = out.resize((W // SS, H // SS), Image.LANCZOS).convert('RGB')
    out.save('pinout_power.png', optimize=True)
    print('pinout_power.png', out.size)


def terminal_panel(ref, title, rows, note, y0, y1, up):
    """Top view of one screw terminal, with its contacts labelled on the left (1 Channel board)."""
    SS = 2; K = 22.0 * SS
    fb = ImageFont.truetype(FONTB, 22 * SS); fs = ImageFont.truetype(FONT, 17 * SS)
    x0 = 141.0
    img, cam = top_view(x0, 164.0, y0, y1, K, 520 * SS, 40 * SS, (110 if up else 60) * SS, (50 if up else 110) * SS)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, cam.proj(x0, 0, 0)[0] - 1, img.size[1]], fill=WHITE)
    if up:
        d.rectangle([0, cam.proj(0, y1, 0)[1], img.size[0], img.size[1]], fill=WHITE)
    else:
        d.rectangle([0, 0, img.size[0], cam.proj(0, y0, 0)[1] - 1], fill=WHITE)
    d.text((16 * SS, 14 * SS), title, font=fb, fill=INK)
    ys = [cam.proj(0, y, 0)[1] for y in ((y0 + 3.2, y0 + 7.4) if up else (y0 + 6.8, y0 + 11.0))]
    for ty, (name, desc, col, num) in zip(ys, rows):
        p = [q for q in FP[ref]['pads'] if q['num'] == num][0]
        px, py = cam.proj(p['x'], p['y'], BOARD_T + 14)
        w = pill(d, 16 * SS, ty, name, col, fb, 36 * SS)
        r = 0.95 * K
        d.line([(16 * SS + w, ty), (px - 6.6 * K if num == rows[1][3] else px - 11.6 * K, ty)], fill=col, width=3 * SS)
        d.line([(px - 6.6 * K if num == rows[1][3] else px - 11.6 * K, ty), (px - r * 0.8, py + (r * 0.6 if ty > py else -r * 0.6))], fill=col, width=3 * SS)
        d.ellipse([px - r, py - r, px + r, py + r], outline=col, width=4 * SS)
        d.text((16 * SS, ty + 22 * SS), desc, font=fs, fill=GREY)
    mx = sum(q['x'] for q in FP[ref]['pads']) / 2
    ax, ay = cam.proj(mx, BY0 if up else BY1, 0)
    s = -1 if up else 1
    d.line([(ax, ay + s * 12 * SS), (ax, ay + s * 52 * SS)], fill=INK, width=3 * SS)
    d.polygon([(ax - 9 * SS, ay + s * 18 * SS), (ax + 9 * SS, ay + s * 18 * SS), (ax, ay + s * 5 * SS)], fill=INK)
    d.text((ax + 14 * SS, ay + (s * 30 - 10) * SS), 'Wires', font=fs, fill=GREY)
    d.text((16 * SS, img.size[1] - 34 * SS), note, font=fs, fill=GREY)
    return img


def power_1ch():
    red = (210, 40, 40, 255); blk = (40, 40, 40, 255)
    panels = [
        terminal_panel('J1', 'J1   DC input (screw terminal)',
                       [('+  VIN', 'Positive: 12\u201330 V DC', red, '1'), ('\u2212  GND', 'Negative', blk, '2')],
                       'The wires enter from the top edge.', BY0, 88.0, True),
        terminal_panel('J2', 'J2   Output (screw terminal)',
                       [('+  OUT', 'Positive: 6\u201330 V, up to 5 A', red, '2'), ('\u2212  RETURN', 'Negative: load return', blk, '1')],
                       'The wires enter from the bottom edge.', 121.0, BY1, False)]
    W = max(p.size[0] for p in panels); H = sum(p.size[1] for p in panels) + 40
    out = Image.new('RGBA', (W, H), WHITE); y = 0
    for p in panels:
        out.alpha_composite(p, (0, y)); y += p.size[1] + 40
    out = out.resize((W // 2, H // 2), Image.LANCZOS).convert('RGB')
    out.save('1ch_pinout_power.png', optimize=True)
    print('1ch_pinout_power.png', out.size)


if __name__ == '__main__':
    {'positions': positions, 'power': power_1ch if BOARD == '1ch' else power}[sys.argv[1]]()
