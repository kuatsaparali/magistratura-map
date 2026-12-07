"""Проецирует контуры Европы (Lambert conformal conic) в компактные SVG-пути.
Использование: python3 -I build_map.py europe.json out.json
"""
import json, math, sys

src, out = sys.argv[1], sys.argv[2]
P1, P2, P0, L0 = map(math.radians, (40, 56, 46, 12))
n = math.log(math.cos(P1) / math.cos(P2)) / math.log(math.tan(math.pi/4 + P2/2) / math.tan(math.pi/4 + P1/2))
F = math.cos(P1) * math.tan(math.pi/4 + P1/2) ** n / n
R0 = F / math.tan(math.pi/4 + P0/2) ** n

def proj(lon, lat):
    lat = max(min(lat, 85), -85)
    r = F / math.tan(math.pi/4 + math.radians(lat)/2) ** n
    t = n * (math.radians(lon) - L0)
    return r * math.sin(t), -(R0 - r * math.cos(t))

# вид по умолчанию: та же рамка, что была на сайте
corners = [proj(a, b) for a in (-7, 31) for b in (36.5, 55.5)] + [proj(12, 55.5), proj(12, 36.5)]
x0 = min(c[0] for c in corners); x1 = max(c[0] for c in corners)
y0 = min(c[1] for c in corners); y1 = max(c[1] for c in corners)
S = 2000 / (x1 - x0)
def P(lon, lat):
    x, y = proj(lon, lat)
    return ((x - x0) * S, (y - y0) * S)
VW, VH = 2000, (y1 - y0) * S
EX = 0.7  # запас вокруг вида для высоких/широких экранов
BX = (-VW*EX, -VH*EX, VW*(1+EX), VH*(1+EX))

def dp(pts, tol):
    if len(pts) < 3: return pts
    keep = [False]*len(pts); keep[0] = keep[-1] = True; st = [(0, len(pts)-1)]
    while st:
        a, b = st.pop(); (ax, ay), (bx, by) = pts[a], pts[b]
        dx, dy = bx-ax, by-ay; L = math.hypot(dx, dy) or 1e-9; best, bi = -1, -1
        for i in range(a+1, b):
            d = abs(dy*(pts[i][0]-ax) - dx*(pts[i][1]-ay)) / L
            if d > best: best, bi = d, i
        if best > tol: keep[bi] = True; st += [(a, bi), (bi, b)]
    return [p for p, k in zip(pts, keep) if k]

def ring_path(r):
    pts = [P(x, y) for x, y in r]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    if max(xs) < BX[0] or min(xs) > BX[2] or max(ys) < BX[1] or min(ys) > BX[3]: return ''
    pts = [(min(max(x, BX[0]), BX[2]), min(max(y, BX[1]), BX[3])) for x, y in pts]
    pts = dp(pts, 1.0)
    pts = [(round(x), round(y)) for x, y in pts]
    if len(pts) < 4: return ''
    s = f'M{pts[0][0]} {pts[0][1]}'; px, py = pts[0]
    for x, y in pts[1:]:
        if (x, y) == (px, py): continue
        s += f'l{x-px} {y-py}'; px, py = x, y
    return s.replace(' -', '-') + 'z'

HL = {'Italy','Hungary','Germany','France','Spain','Belgium','Turkey','Netherlands','Slovenia'}
land, hl = [], []
for f in json.load(open(src))['features']:
    d = ''.join(ring_path(r) for poly in f['geometry']['coordinates'] for r in poly)
    (hl if f['properties']['n'] in HL else land).append(d)

CITIES = {'pisa':(10.4036,43.7167),'trento':(11.1211,46.0667),'padova':(11.8768,45.4064),'bologna':(11.3426,44.4949),
 'roma':(12.4964,41.9028),'milano':(9.19,45.4642),'budapest':(19.0402,47.4979),'szeged':(20.1414,46.253),
 'debrecen':(21.6273,47.5316),'barcelona':(2.1686,41.3874),'brussels':(4.3517,50.8503),'saar':(6.9969,49.2402),
 'paris':(2.17,48.71),'istanbul':(28.9784,41.0082)}
def box(a, b, c, d):
    pts = [P(a, b), P(c, b), P(a, d), P(c, d)]
    return [round(min(p[0] for p in pts)), round(min(p[1] for p in pts)), round(max(p[0] for p in pts)), round(max(p[1] for p in pts))]
res = {'vb': [VW, round(VH)], 'land': ''.join(land), 'hl': ''.join(hl),
       'xy': {k: [round(v, 1) for v in P(*c)] for k, c in CITIES.items()},
       'box': {'it': box(6.5, 40.5, 19, 47.3), 'hu': box(15.5, 45.2, 23, 48.6), 'core': box(-3.5, 39.5, 22.5, 51.5)}}
json.dump(res, open(out, 'w'), separators=(',', ':'), ensure_ascii=False)
print('bytes', len(json.dumps(res, separators=(',', ':'))), 'vb', res['vb'])
