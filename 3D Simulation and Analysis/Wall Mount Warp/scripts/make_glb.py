"""make_glb.py - turn one plate and its computed warp into an animated GLB for model-viewer.

  python3 make_glb.py <plate.step> <warp.npz> <hot|cold> <out.glb> "<title>" "<second line>"

The plate is drawn as a wireframe: its CAD edges and a 6 mm grid as thin rods, over a faint glass skin. Every point gets the
displacement of the layer-by-layer model and a colour for its lift, blended smoothly from point to point, and the warped shape
goes in as a morph target (EXAG times larger). Two animations: enlarged and real size.
Units in the GLB are metres. The top edge of the plate points away from the camera; you look at the back of the plate, as it
lies on the print bed. Needs numpy, scipy, cadquery, gmsh and Pillow.
"""
import sys, json, struct, io, os
import numpy as np
EXAG, VMAX = 15.0, 1.2                                           # shape enlarged this many times; top of the colour scale, mm
CMAP = ['#35b6f2', '#4fe0d0', '#d9f07a', '#ffc24a', '#ff7a3d', '#ff3462']
BED = dict(x=115.0, top=121.0, bottom=150.0)                      # half width, and how far the bed reaches beyond the plate's centre, mm

def srgb2lin(c): c = np.asarray(c, float); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def colour(t):
    k = np.array([[int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)] for h in CMAP]); t = np.clip(np.asarray(t, float), 0, 1) * (len(k) - 1); i = np.minimum(t.astype(int), len(k) - 2)
    return k[i] + (t - i)[..., None] * (k[i + 1] - k[i])

def resting_plane(x, z, w):
    """flat table under the plate: the supporting plane below its middle"""
    from scipy.spatial import ConvexHull
    h = ConvexHull(np.c_[x, z, w]); best = None; cx, cz = (x.min() + x.max()) / 2, (z.min() + z.max()) / 2
    for a, b, c, d in h.equations:
        if c < -1e-9:
            z0 = -(a * cx + b * cz + d) / c
            if best is None or z0 > best[0]: best = (z0, -a / c, -b / c, -d / c)
    return best[1:]

class Warp:
    """displacement of the layer-by-layer model at any point: x, z from the lower left corner of the plate, h above the bed, mm"""
    def __init__(self, npz, state):
        d = np.load(npz); self.xl, self.zl = d['xl'], d['zl']; U = d[state].reshape(len(self.xl), len(self.zl), 5).copy(); X, Z = np.meshgrid(self.xl, self.zl, indexing='ij'); s = d['solid'].reshape(X.shape)
        if state == 'cold':
            a, b, c = resting_plane(X[s], Z[s], U[..., 2][s]); U[..., 2] -= a * X + b * Z + c; U[..., 3] += a; U[..., 4] += b
        self.U = U
    def at(self, x, z):
        i = np.clip(np.searchsorted(self.xl, x, 'right') - 1, 0, len(self.xl) - 2); j = np.clip(np.searchsorted(self.zl, z, 'right') - 1, 0, len(self.zl) - 2)
        u = np.clip((x - self.xl[i]) / (self.xl[i + 1] - self.xl[i]), 0, 1)[:, None]; v = np.clip((z - self.zl[j]) / (self.zl[j + 1] - self.zl[j]), 0, 1)[:, None]; U = self.U
        return U[i, j] * (1 - u) * (1 - v) + U[i + 1, j] * u * (1 - v) + U[i, j + 1] * (1 - u) * v + U[i + 1, j + 1] * u * v
    def places(self):
        w = self.U[..., 2]; mx = np.abs(self.xl - 90) <= 30.01; mz = np.abs(self.zl - 90) <= 30.01
        return dict(TL=w[0, -1], TR=w[-1, -1], BL=w[0, 0], BR=w[-1, 0], top=w[mx, -1].max(), bottom=w[mx, 0].max(), left=w[0, mz].max(), right=w[-1, mz].max())

def wires(step, pitch=6.0, step_mm=3.0):
    """the plate as lines, in CAD axes (mm): its sharp edges, and a grid of cuts every `pitch` mm over the back and through every pocket.
    Every line is a run of points without sharp corners."""
    import cadquery as cq
    from OCP.TopTools import TopTools_IndexedDataMapOfShapeListOfShape
    from OCP.TopExp import TopExp
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
    from OCP.TopoDS import TopoDS
    so = cq.importers.importStep(step).solids().vals()[0]; b = so.BoundingBox()
    def points(e):
        n = max(int(np.ceil(e.Length() / step_mm)), 1) if e.geomType() == 'LINE' else max(int(np.ceil(e.Length() / 1.2)), 6)
        return np.array([q.toTuple() for q in e.positions(np.linspace(0, 1, n + 1))])
    m = TopTools_IndexedDataMapOfShapeListOfShape(); TopExp.MapShapesAndAncestors_s(so.wrapped, TopAbs_EDGE, TopAbs_FACE, m); edges = []
    for k in range(1, m.Extent() + 1):
        e = cq.Edge(TopoDS.Edge_s(m.FindKey(k))); f = [cq.Face(TopoDS.Face_s(q)) for q in m.FindFromIndex(k)]; p = e.positionAt(.5)
        if len(f) == 2 and abs(f[0].normalAt(p).dot(f[1].normalAt(p))) > .98: continue                # where two faces run smoothly into each other there is no edge to see
        edges.append(points(e))
    grid = []
    for axis, lo, hi in ((0, b.xmin, b.xmax), (2, b.zmin, b.zmax)):
        for c in np.arange(lo + pitch / 2, hi, pitch):
            base = (c, (b.ymin + b.ymax) / 2, 0) if axis == 0 else ((b.xmin + b.xmax) / 2, (b.ymin + b.ymax) / 2, c)
            for e in cq.Face.makePlane(400, 400, basePnt=base, dir=(1, 0, 0) if axis == 0 else (0, 0, 1)).intersect(so).Edges():
                p = points(e)
                if p[:, 1].max() > b.ymin + .01: grid.append(p)                                          # the front face lies on the bed: its grid would only show double
    return edges, grid

def tubes(lines, width):
    """thin four-sided rods along the lines: corners' centre points, corners' offsets, triangles"""
    C, O, F = [], [], []; n0 = 0
    for p in lines:
        t = np.gradient(p, axis=0) if len(p) > 2 else np.repeat((p[1:] - p[:1]), 2, 0); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12)
        ref = np.where(np.abs(t[:, 1:2]) > .8, np.array([[1., 0, 0]]), np.array([[0, 1., 0]])); u = np.cross(t, ref); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(u, t); n = len(p); r = width / 2
        end = np.zeros((n, 3)); end[0], end[-1] = -t[0] * r * .7, t[-1] * r * .7
        for a, c in ((1, 0), (0, 1), (-1, 0), (0, -1)): C.append(p); O.append(r * (a * u + c * v) + end)
        i = np.arange(n - 1)
        for k in range(4): a, c = n0 + k * n + i, n0 + (k + 1) % 4 * n + i; F += [np.c_[a, a + 1, c + 1], np.c_[a, c + 1, c]]
        F += [np.array([[n0, n0 + n, n0 + 2 * n], [n0, n0 + 2 * n, n0 + 3 * n]]), np.array([[n0 + n - 1, n0 + 3 * n - 1, n0 + 2 * n - 1], [n0 + n - 1, n0 + 4 * n - 1, n0 + 3 * n - 1]])]; n0 += 4 * n
    return np.concatenate(C), np.concatenate(O), np.concatenate(F)

def skin(step):
    """triangles of the faces that look up from the bed, for the faint glass under the lines (mm, CAD axes)"""
    import gmsh
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); gmsh.model.occ.importShapes(step); gmsh.model.occ.synchronize()
    for k, v in (('Mesh.MeshSizeMax', 7), ('Mesh.MeshSizeMin', 1), ('Mesh.MeshSizeFromCurvature', 12), ('Mesh.Algorithm', 6), ('Mesh.MeshSizeExtendFromBoundary', 0)): gmsh.option.setNumber(k, v)
    gmsh.model.mesh.generate(2); ids, co, _ = gmsh.model.mesh.getNodes(); xyz = dict(zip(ids.tolist(), co.reshape(-1, 3))); P, F, n0 = [], [], 0
    for dim, tag in gmsh.model.getEntities(2):
        et, _, en = gmsh.model.mesh.getElements(2, tag); tri = [np.asarray(e).reshape(-1, 3) for t, e in zip(et, en) if t == 2]
        if not tri: continue
        u, inv = np.unique(np.concatenate(tri), return_inverse=True); p = np.array([xyz[int(t)] for t in u]); f = inv.reshape(-1, 3); n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]).sum(0)
        if n[1] > .5 * np.linalg.norm(n): P.append(p); F.append(f + n0); n0 += len(u)
    gmsh.finalize(); return np.concatenate(P), np.concatenate(F)

def bed_picture(title, line2, v, px=9):
    """the bed's top as a picture: title, colour scale and the lift next to every corner and side"""
    from PIL import Image, ImageDraw, ImageFont
    W, H = int(2 * BED['x'] * px), int((BED['top'] + BED['bottom']) * px); im = Image.new('RGB', (W, H), '#2a2e33'); d = ImageDraw.Draw(im)
    ft = lambda mm, w='SemiBold': ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-%s.otf' % w, int(mm * px))
    X = lambda x: (BED['x'] + x) * px; Y = lambda z: (BED['top'] - z) * px                                         # x to the right, z away from the viewer, mm from the plate's centre
    ink, soft = '#f1f3f5', '#aab1b9'
    f = ft(7.2); put = lambda x, z, t, a: d.text((X(x), Y(z)), t, font=f, fill=ink, anchor=a); s = lambda q: '%.2f' % max(q, 0)
    # seen from the back, so the plate's left (seen from the front) is on the right here; the far row stands a little further off, so the lifted corners do not hide it
    put(58, 111.5, s(v['TL']), 'mm'); put(-58, 111.5, s(v['TR']), 'mm'); put(90, -101.5, s(v['BL']), 'rm'); put(-90, -101.5, s(v['BR']), 'lm')
    put(0, 111.5, s(v['top']), 'mm'); put(0, -101.5, s(v['bottom']), 'mm')
    for x, k in ((102.5, 'left'), (-102.5, 'right')): put(x, 0, s(v[k]), 'mm')
    d.text((X(-108), Y(-121)), title, font=ft(7.8, 'Bold'), fill=ink, anchor='lm'); d.text((X(-108), Y(-131.5)), line2, font=ft(6.6, 'Medium'), fill=ink, anchor='lm')
    d.text((X(-108), Y(-141.5)), 'Shape drawn %g times larger' % EXAG, font=ft(6.0, 'Medium'), fill=soft, anchor='lm')
    x0, x1, z0, z1 = 24, 104, -119, -127; n = int((x1 - x0) * px); bar = (colour(np.linspace(0, 1, n)) * 255).round().astype(np.uint8); im.paste(Image.fromarray(np.repeat(bar[None], int((z0 - z1) * px), 0)), (int(X(x0)), int(Y(z0))))
    for t in np.arange(0, VMAX + 1e-9, .2): d.text((X(x0 + (x1 - x0) * t / VMAX), Y(-132.5)), '%.1f' % t if t else '0', font=ft(5.6, 'Medium'), fill=ink, anchor='mm')
    d.text((X((x0 + x1) / 2), Y(-141.5)), 'Lift off the bed, mm' if '65' in line2 else 'Lift off a flat table, mm', font=ft(6.0, 'Medium'), fill=soft, anchor='mm')
    d.rounded_rectangle((int(2.2 * px), int(2.2 * px), W - int(2.2 * px), H - int(2.2 * px)), radius=3 * px, outline='#ff8248' if '65' in line2 else '#7fb0dd', width=int(.9 * px))
    b = io.BytesIO(); im.quantize(128, dither=Image.Dither.NONE).save(b, 'PNG'); return b.getvalue()

def build(step, npz, state, out, title, line2, edge_mm=.95, grid_mm=.48, glass=.16):
    edges, grid = wires(step); w = Warp(npz, state); Ce, Oe, Fe = tubes(edges, edge_mm); Cg, Og, Fg = tubes(grid, grid_mm); GP, GF = skin(step); x0 = GP[:, 0].min()
    turn = lambda A: np.c_[-(A[:, 0] - x0 - 90.0), A[:, 1] + 7.0, -A[:, 2]] * 1e-3                                    # half a turn about the vertical: no mirroring
    def warp(A): q = w.at(A[:, 0] - x0, A[:, 2] + 90.0); h = A[:, 1] + 7.0; return np.c_[-h * q[:, 3], q[:, 2], -h * q[:, 4]] * 1e-3 * EXAG, np.clip(q[:, 2], 0, None) / VMAX
    blob, views, acc = bytearray(), [], []
    def add(a, kind, comp, target=None, mm=False, norm=False):
        while len(blob) % 4: blob.append(0)
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes, **({'target': target} if target else {}))); blob.extend(a.tobytes())
        acc.append(dict(bufferView=len(views) - 1, componentType=comp, count=len(a) if kind != 'SCALAR' else a.size, type=kind, **({'normalized': True} if norm else {}), **(dict(min=[float(v) for v in np.atleast_1d(a.min(0))], max=[float(v) for v in np.atleast_1d(a.max(0))]) if mm else {}))); return len(acc) - 1
    f4 = lambda a: np.ascontiguousarray(a, '<f4')
    def part(centre, offset, F, material, dim=1.0, alpha=1.0):
        """one primitive: position, colour by lift (a smooth gradient, the graphics card blends it along every line) and the warp as morph target"""
        D, lift = warp(centre); col = np.c_[srgb2lin(colour(lift)) * dim, np.full(len(centre), alpha)]
        return dict(attributes=dict(POSITION=add(f4(turn(centre) + (offset * [-1, 1, -1]) * 1e-3), 'VEC3', 5126, 34962, True), COLOR_0=add((col * 65535).round().astype('<u2'), 'VEC4', 5123, 34962, norm=True)),
                    indices=add(F.astype('<u4').ravel(), 'SCALAR', 5125, 34963), material=material, targets=[dict(POSITION=add(f4(D), 'VEC3', 5126, 34962, True))])
    plate = [part(Ce, Oe, Fe, 0), part(Cg, Og, Fg, 0, .78), part(GP, np.zeros_like(GP), GF, 3, 1.0, glass)]
    X, t, b, y = BED['x'] * 1e-3, -BED['top'] * 1e-3, BED['bottom'] * 1e-3, -2e-5; th = 2.2e-3                       # bed: a slab with the picture on its top
    bp = np.array([[-X, y, t], [X, y, t], [X, y, b], [-X, y, b]]); bi = np.array([[0, 2, 1], [0, 3, 2]]); uv = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float)
    bP = add(f4(bp), 'VEC3', 5126, 34962, True); bN = add(f4(np.tile([0, 1, 0], (4, 1))), 'VEC3', 5126, 34962); bU = add(f4(uv), 'VEC2', 5126, 34962); bI = add(bi.astype('<u4').ravel(), 'SCALAR', 5125, 34963)
    sp, sn, si = [], [], []; low = bp - [0, th, 0]
    for k in range(4):
        a, c = k, (k + 1) % 4; n = np.cross(bp[c] - bp[a], [0, 1, 0]); n = n / np.linalg.norm(n); m0 = len(sp); sp += [bp[a], bp[c], low[c], low[a]]; mid = (bp[a] + bp[c]) / 2; n = n if n @ (mid - bp.mean(0)) > 0 else -n; sn += [n] * 4
        tri = [[0, 1, 2], [0, 2, 3]]; tri = tri if np.cross(sp[m0 + 1] - sp[m0], sp[m0 + 2] - sp[m0]) @ n > 0 else [[0, 2, 1], [0, 3, 2]]; si += [[m0 + i for i in q_] for q_ in tri]
    m0 = len(sp); sp += list(low); sn += [[0, -1, 0]] * 4; si += [[m0 + i for i in q_] for q_ in ([0, 1, 2], [0, 2, 3])]
    sP = add(f4(np.array(sp)), 'VEC3', 5126, 34962, True); sN = add(f4(np.array(sn)), 'VEC3', 5126, 34962); sI = add(np.array(si, '<u4').ravel(), 'SCALAR', 5125, 34963)
    ease = lambda s: s * s * (3 - 2 * s)                          # starts warped (the poster is the first frame), goes flat, warps again: 6 s, loops
    tt = np.array([0, 1.6] + [1.6 + 1.2 * k / 10 for k in range(1, 11)] + [3.4] + [3.4 + 2.0 * k / 16 for k in range(1, 17)] + [6.0]); ww = np.array([1, 1] + [1 - ease(k / 10) for k in range(1, 11)] + [0] + [ease(k / 16) for k in range(1, 17)] + [1])
    aT = add(f4(tt), 'SCALAR', 5126, None, True); a1 = add(f4(ww), 'SCALAR', 5126); a2 = add(f4(ww / EXAG), 'SCALAR', 5126)
    pic = bed_picture(title, line2, w.places())
    while len(blob) % 4: blob.append(0)
    views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(pic))); blob.extend(pic); iv = len(views) - 1
    while len(blob) % 4: blob.append(0)
    ch = lambda i: dict(sampler=0, target=dict(node=1, path='weights')); samp = lambda o: dict(input=aT, output=o, interpolation='LINEAR')
    g = dict(asset=dict(version='2.0', generator='make_glb.py, AQI Board'), extensionsUsed=['KHR_materials_unlit'], scene=0, scenes=[dict(nodes=[0, 1])],
      nodes=[dict(name='Bed', mesh=0), dict(name='Plate', mesh=1)],
      meshes=[dict(name='Bed', primitives=[dict(attributes=dict(POSITION=bP, NORMAL=bN, TEXCOORD_0=bU), indices=bI, material=1), dict(attributes=dict(POSITION=sP, NORMAL=sN), indices=sI, material=2)]),
              dict(name='Plate', primitives=plate, weights=[1.0], extras=dict(targetNames=['Warp %g times larger' % EXAG]))],
      materials=[dict(name='Wires, coloured by lift', pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, 1], metallicFactor=0, roughnessFactor=1), extensions=dict(KHR_materials_unlit={})), dict(name='Bed picture', pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=.95)), dict(name='Bed', pbrMetallicRoughness=dict(baseColorFactor=[.022, .027, .033, 1], metallicFactor=0, roughnessFactor=.9)), dict(name='Glass', alphaMode='BLEND', doubleSided=True, pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, 1], metallicFactor=0, roughnessFactor=1), extensions=dict(KHR_materials_unlit={}))],
      textures=[dict(source=0, sampler=0)], images=[dict(mimeType='image/png', bufferView=iv, name='Lift labels')], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)],
      animations=[dict(name='Warp %g times larger' % EXAG, samplers=[samp(a1)], channels=[ch(0)]), dict(name='Warp real size', samplers=[samp(a2)], channels=[ch(0)])],
      accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(blob))])
    js = json.dumps(g, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(out, 'wb') as fh: fh.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + bytes(blob))
    print(os.path.basename(out), '%d vertices, %d triangles, %.2f MB' % (len(Ce) + len(Cg) + len(GP), len(Fe) + len(Fg) + len(GF), os.path.getsize(out) / 1e6), {k: round(float(v), 2) for k, v in w.places().items()})

if __name__ == '__main__':
    build(*sys.argv[1:7])
