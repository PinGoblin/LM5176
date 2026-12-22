"""Extract render geometry from a KiCad PCB file into scene.json (front side only)."""
import json, math, sys
from sexp import parse, find, one

pcb = parse(open(sys.argv[1] if len(sys.argv) > 1 else 'board.kicad_pcb').read())

def f(v): return float(v)

def xf(fx, fy, frot, lx, ly):
    a = math.radians(-frot)
    return fx + lx * math.cos(a) - ly * math.sin(a), fy + lx * math.sin(a) + ly * math.cos(a)

def arc_pts(s, m, e, n=24):
    (x1, y1), (x2, y2), (x3, y3) = s, m, e
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-9: return [s, e]
    ux = ((x1*x1+y1*y1)*(y2-y3)+(x2*x2+y2*y2)*(y3-y1)+(x3*x3+y3*y3)*(y1-y2))/d
    uy = ((x1*x1+y1*y1)*(x3-x2)+(x2*x2+y2*y2)*(x1-x3)+(x3*x3+y3*y3)*(x2-x1))/d
    r = math.hypot(x1-ux, y1-uy)
    a1, a2, a3 = (math.atan2(p[1]-uy, p[0]-ux) for p in (s, m, e))
    def norm(a): return a % (2*math.pi)
    # go from a1 to a3 through a2
    ccw = norm(a2 - a1) < norm(a3 - a1)
    span = norm(a3 - a1) if ccw else -norm(a1 - a3)
    return [(ux + r*math.cos(a1 + span*i/n), uy + r*math.sin(a1 + span*i/n)) for i in range(n+1)]

def graphics(node, layerset, tf):
    """Lines/arcs/circles/rects/polys on given layers -> list of dicts in board coords."""
    out = []
    for kind in ('line', 'arc', 'circle', 'rect', 'poly'):
        for g in find(node, ('fp_' if tf else 'gr_') + kind):
            ly = one(g, 'layer')
            if not ly or ly[1] not in layerset: continue
            st = one(g, 'stroke'); w = f(one(st, 'width')[1]) if st and one(st, 'width') else (f(one(g, 'width')[1]) if one(g, 'width') else 0.12)
            fill = one(g, 'fill'); filled = bool(fill and fill[1] in ('yes', 'solid'))
            T = tf or (lambda x, y: (x, y))
            if kind == 'line':
                pts = [T(f(one(g,'start')[1]), f(one(g,'start')[2])), T(f(one(g,'end')[1]), f(one(g,'end')[2]))]
                out.append(dict(t='path', pts=pts, w=w, layer=ly[1]))
            elif kind == 'arc':
                s, m, e = [(f(one(g,k)[1]), f(one(g,k)[2])) for k in ('start','mid','end')]
                out.append(dict(t='path', pts=[T(*p) for p in arc_pts(s, m, e)], w=w, layer=ly[1]))
            elif kind == 'circle':
                c = (f(one(g,'center')[1]), f(one(g,'center')[2])); e = (f(one(g,'end')[1]), f(one(g,'end')[2]))
                r = math.hypot(e[0]-c[0], e[1]-c[1])
                pts = [T(c[0]+r*math.cos(2*math.pi*i/48), c[1]+r*math.sin(2*math.pi*i/48)) for i in range(49)]
                out.append(dict(t='poly' if filled else 'path', pts=pts, w=w, layer=ly[1]))
            elif kind == 'rect':
                (x1,y1),(x2,y2) = [(f(one(g,k)[1]), f(one(g,k)[2])) for k in ('start','end')]
                pts = [T(x1,y1),T(x2,y1),T(x2,y2),T(x1,y2),T(x1,y1)]
                out.append(dict(t='poly' if filled else 'path', pts=pts, w=w, layer=ly[1]))
            elif kind == 'poly':
                xy = one(one(g,'pts'),'xy') and [(f(p[1]),f(p[2])) for p in find(one(g,'pts'),'xy')]
                if xy:
                    out.append(dict(t='poly' if filled or True else 'path', pts=[T(*p) for p in xy], w=w, layer=ly[1]))
    return out

def text_item(node, txt, tf_rot, T, layer):
    at = one(node, 'at'); eff = one(node, 'effects')
    if eff and (one(eff, 'hide') and one(eff,'hide')[1:] in (['yes'], [])): return None
    if one(node, 'hide') and one(node,'hide')[1:] in (['yes'], []): return None
    if not eff: return None
    font = one(eff, 'font'); size = one(font, 'size'); th = one(font, 'thickness')
    just = one(eff, 'justify'); just = just[1:] if just else []
    x, y = f(at[1]), f(at[2]); ang = f(at[3]) if len(at) > 3 else 0.0
    gx, gy = T(x, y)
    return dict(text=txt, x=gx, y=gy, ang=ang, h=f(size[1]), w=f(size[2]), th=f(th[1]) if th else 0.15,
                just=just, layer=layer, mirror='mirror' in just)

scene = dict(outline=[], fps=[], silk=[], texts=[], tracks=[], vias=[], zones=[])
# board outline
for g in graphics(pcb, {'Edge.Cuts'}, None):
    scene['outline'].append(g['pts'])
# board silk
scene['silk'] += graphics(pcb, {'F.SilkS'}, None)
for g in find(pcb, 'gr_text'):
    ly = one(g, 'layer')[1]
    if ly == 'F.SilkS':
        t = text_item(g, g[1], 0, lambda x, y: (x, y), ly)
        if t: scene['texts'].append(t)
# tracks, vias, zones
for s in find(pcb, 'segment') + find(pcb, 'arc'):
    if one(s, 'layer')[1] == 'F.Cu':
        if s[0] == 'arc':
            pts = arc_pts(*[(f(one(s,k)[1]), f(one(s,k)[2])) for k in ('start','mid','end')], n=8)
        else:
            pts = [(f(one(s,'start')[1]), f(one(s,'start')[2])), (f(one(s,'end')[1]), f(one(s,'end')[2]))]
        scene['tracks'].append(dict(pts=pts, w=f(one(s,'width')[1])))
for v in find(pcb, 'via'):
    scene['vias'].append(dict(x=f(one(v,'at')[1]), y=f(one(v,'at')[2]), d=f(one(v,'size')[1]), drill=f(one(v,'drill')[1])))
for z in find(pcb, 'zone'):
    for fp_ in find(z, 'filled_polygon'):
        if one(fp_, 'layer')[1] == 'F.Cu':
            scene['zones'].append([(f(p[1]), f(p[2])) for p in find(one(fp_, 'pts'), 'xy')])
# footprints
for fp in find(pcb, 'footprint'):
    layer = one(fp, 'layer')[1]
    at = one(fp, 'at'); X, Y = f(at[1]), f(at[2]); R = f(at[3]) if len(at) > 3 else 0.0
    T = lambda x, y, X=X, Y=Y, R=R: xf(X, Y, R, x, y)
    props = {p[1]: p for p in find(fp, 'property')}
    ref = props['Reference'][2] if 'Reference' in props else '?'
    val = props['Value'][2] if 'Value' in props else ''
    d = dict(ref=ref, value=val, lib=fp[1], x=X, y=Y, rot=R, layer=layer, pads=[], silk=[], crt=[], fab=[])
    for p in find(fp, 'pad'):
        pat = one(p, 'at'); px, py = f(pat[1]), f(pat[2]); prot = f(pat[3]) if len(pat) > 3 else 0.0
        size = one(p, 'size'); drill = one(p, 'drill')
        gx, gy = T(px, py)
        layers = one(p, 'layers')[1:]
        pd = dict(num=p[1], type=p[2], shape=p[3], x=gx, y=gy, w=f(size[1]), h=f(size[2]), ang=prot, layers=layers,
                  drill=(f(drill[1]) if drill and len(drill) > 1 and drill[1] != 'oval' else (f(drill[2]) if drill and len(drill) > 2 else 0)),
                  drillw=(f(drill[2]) if drill and len(drill) > 3 and drill[1] == 'oval' else 0),
                  drillh=(f(drill[3]) if drill and len(drill) > 3 and drill[1] == 'oval' else 0),
                  rr=f(one(p, 'roundrect_rratio')[1]) if one(p, 'roundrect_rratio') else 0)
        if p[3] == 'custom':
            prims = one(p, 'primitives'); polys = []
            for gp in find(prims, 'gr_poly'):
                pts = [(f(q[1]), f(q[2])) for q in find(one(gp, 'pts'), 'xy')]
                a = math.radians(-prot)
                polys.append([(gx + u*math.cos(a) - v*math.sin(a), gy + u*math.sin(a) + v*math.cos(a)) for u, v in pts])
            pd['polys'] = polys
        d['pads'].append(pd)
    tf = T
    for g in graphics(fp, {'F.SilkS', 'F.CrtYd', 'F.Fab', 'B.SilkS'}, tf):
        key = {'F.SilkS': 'silk', 'F.CrtYd': 'crt', 'F.Fab': 'fab'}.get(g['layer'])
        if key: d[key].append(g)
    # texts on silk
    for name in ('Reference', 'Value'):
        pr = props.get(name)
        if pr and one(pr, 'layer')[1] == 'F.SilkS':
            t = text_item(pr, pr[2], R, T, 'F.SilkS')
            if t: t['ang'] = t['ang']; d['silk_text'] = d.get('silk_text', []) + [t]
    for ft in find(fp, 'fp_text'):
        if one(ft, 'layer')[1] == 'F.SilkS':
            txt = ft[2].replace('${REFERENCE}', ref)
            t = text_item(ft, txt, R, T, 'F.SilkS')
            if t: d['silk_text'] = d.get('silk_text', []) + [t]
    # local body bbox from fab (else courtyard)
    def local_bbox(layername):
        xs, ys = [], []
        for kind in ('line', 'rect', 'poly', 'circle', 'arc'):
            for g in find(fp, 'fp_' + kind):
                if one(g, 'layer')[1] != layername: continue
                for k in ('start', 'end', 'center', 'mid'):
                    q = one(g, k)
                    if q: xs.append(f(q[1])); ys.append(f(q[2]))
                if kind == 'circle':
                    c = one(g,'center'); e = one(g,'end'); r = math.hypot(f(e[1])-f(c[1]), f(e[2])-f(c[2]))
                    xs += [f(c[1])-r, f(c[1])+r]; ys += [f(c[2])-r, f(c[2])+r]
                if kind == 'poly':
                    for q in find(one(g, 'pts'), 'xy'): xs.append(f(q[1])); ys.append(f(q[2]))
        return [min(xs), min(ys), max(xs), max(ys)] if xs else None
    d['fab_bb'] = local_bbox('F.Fab'); d['crt_bb'] = local_bbox('F.CrtYd')
    scene['fps'].append(d)
json.dump(scene, open(sys.argv[2] if len(sys.argv) > 2 else 'scene.json', 'w'))
print(len(scene['fps']), 'footprints', len(scene['tracks']), 'tracks', len(scene['zones']), 'zones', len(scene['texts']), 'texts')
for d in scene['fps']:
    print(d['ref'], d['lib'].split(':')[-1][:38], d['layer'], round(d['x'],1), round(d['y'],1), d['rot'], d['fab_bb'] and [round(v,2) for v in d['fab_bb']], d['crt_bb'] and [round(v,2) for v in d['crt_bb']])
