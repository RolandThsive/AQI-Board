"""warp_layers.py - prints a wall mount layer by layer on a 65 C bed, lets it cool to 30 C and gives the warp.

  python3 warp_layers.py                                    all six plates on the fine grid (about 9 minutes on one core)
  python3 warp_layers.py --coarse Thermometer_Original      one plate on the coarse grid (about half a minute)

For every plate it writes <out>/<plate>.npz (shape on the bed and after cooling, temperatures, locked-in shrinkage) and at the
end <out>/lifts.csv, side_profiles.csv, lift_by_height.csv, pull_by_height.csv and load_sheet_raw.json (see load_sheet()).

How it works (plate model in platewarp.py):
  1. The STEP plate is cut into its 35 print layers of 0.2 mm, each a 0.25 mm raster.
  2. The layers go down one after the other. For every new layer: temperatures with the bed below and 30 C air above; every
     layer is stress-free at the set temperature (65 C) on the shape the plate has at that moment; further cooling pulls.
  3. Original plates: once the print is LET_GO mm high, the four corners come loose from the bed over LEG mm along each side.
     From then on they may lift, and less heat reaches them through the air gap under them. Modified plates stay stuck.
  4. Cooling: everything goes to 30 C, the bed lets go, and the plate is laid on a flat table.
Coordinates: x from the left edge, z from the bottom edge, seen from the front of the mounted plate; h is height above the bed.
Units mm, N, MPa, C. Needs numpy, scipy and cadquery.
"""
import os, sys, csv, json, time, argparse
from dataclasses import replace
import numpy as np
from scipy.spatial import ConvexHull
import platewarp as pw

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'CAD', 'Step Files'))
BED, ROOM, SET = 65.0, 30.0, 65.0                    # bed, room air, temperature at which PLA starts to hold its shape
LET_GO, LEG = 5.0, 85.0                              # the corners of the originals: print height at which they let go, length along each side
P = replace(pw.Par(), Tbed=BED, Tair=ROOM, Ts=SET, lump=1)
E_REF = 2000.0
PLATES = [n + '_' + v for n in ('Thermometer', 'VOC', 'Hygrometer') for v in ('Original', 'Modified')]
CORNERS = {'top left': (0, 180), 'top right': (180, 180), 'bottom left': (0, 0), 'bottom right': (180, 0)}
SIDES = ('top', 'bottom', 'left', 'right')
SLABS = [slice(0, 5), slice(5, 15), slice(15, 25), slice(25, 35)]                                  # 0-1, 1-3, 3-5, 5-7 mm
grid = lambda parts: pw.Mesh(pw.lines(parts), pw.lines(parts))
FINE = [(56, 1.), (68, 2.), (112, 4.), (124, 2.), (180, 1.)]; COARSE = [(14, 1.), (40, 2.), (140, 4.), (166, 2.), (180, 1.)]


# ---------------------------------------------------------------- the plate as print layers
def slice_plate(step):
    """solid[layer, ix, iz] on the 0.25 mm raster, cut at the middle height of every print layer"""
    import cadquery as cq
    from PIL import Image, ImageDraw
    r, n = 0.05, 3600; so = cq.importers.importStep(step).solids().vals()[0]; b = so.BoundingBox(); x0, y0, z0 = b.xmin, b.ymin, b.zmin
    def outline(w):
        parts = []
        for e in w.Edges():
            k = 2 if e.geomType() == 'LINE' else 20; parts.append(np.array([q.toTuple() for q in e.positions(np.linspace(0, 1, k))])[:, [0, 2]])
        out = parts.pop(0); near = lambda p, q: min(np.hypot(*(p - q[0])), np.hypot(*(p - q[-1])))
        if parts and min(near(out[0], q) for q in parts) < min(near(out[-1], q) for q in parts): out = out[::-1]
        while parts:
            q = parts.pop(min(range(len(parts)), key=lambda i: near(out[-1], parts[i]))); q = q[::-1] if np.hypot(*(out[-1] - q[-1])) < np.hypot(*(out[-1] - q[0])) else q; out = np.vstack([out, q[1:]])
        return out
    def fill(m, p, val):
        q = np.c_[(p[:, 0] - x0) / r, (p[:, 1] - z0) / r] - .5; a = np.maximum(np.floor(q.min(0)).astype(int) - 1, 0); c = np.minimum(np.ceil(q.max(0)).astype(int) + 2, n)
        im = Image.new('1', (int(c[0] - a[0]), int(c[1] - a[1])), 0); ImageDraw.Draw(im).polygon([tuple(t) for t in (q - a)], fill=1, outline=0); v = m[a[0]:c[0], a[1]:c[1]]; v[np.asarray(im).T] = val
    levels = sorted({round(f.Center().y, 4) for f in so.Faces() if f.geomType() == 'PLANE' and abs(abs(f.normalAt().y) - 1) < 1e-6}); out = np.zeros((pw.NL, pw.NR, pw.NR), bool)
    for lo, hi in zip(levels[:-1], levels[1:]):                                                    # the section is the same between two levels
        use = (pw.ZMID + y0 >= lo) & (pw.ZMID + y0 < hi)
        if not use.any(): continue
        m = np.zeros((n, n), bool)
        for f in cq.Face.makePlane(400, 400, basePnt=(x0 + 90, (lo + hi) / 2, z0 + 90), dir=(0, 1, 0)).intersect(so).Faces():
            one = np.zeros((n, n), bool); fill(one, outline(f.outerWire()), True)
            for w in f.innerWires(): fill(one, outline(w), False)
            m |= one
        out[use] = m[2::5, 2::5]
    return out


# ---------------------------------------------------------------- heat, with less of it where the plate has come off the bed
def gap_share(m, p, w, loose):
    """share of the bed contact left under loose cells: heat crosses the air gap (0.028 W/mK), plus 6 W/m2K of radiation and 0.05 mm of roughness"""
    g = np.where(loose, np.maximum(w, 0), 0.); gc = g[m.conn].mean(1); lc = loose[m.conn].mean(1); hg = .028 / ((gc + .05) * 1e-3) + 6.
    return np.where(lc > .5, np.minimum(hg, p.hc) / p.hc, 1.)

def heat(m, c, p, nl, share):
    """temperature of every layer and cell for a print nl layers high; as platewarp.heat, with a bed contact per cell"""
    M, DZ = pw.M, pw.DZ; H = nl * DZ; gq, wg = np.polynomial.legendre.leggauss(5); I, J, I1 = np.zeros((nl, M, M)), np.zeros((nl, M, M)), np.zeros((nl, M))
    for l in range(nl):
        z = (l + .5 + gq / 2) * DZ; Pp, Q = pw._poly(z, H); w = wg * DZ / 2; I[l] = np.einsum('g,gm,gn->mn', w, Pp, Pp); J[l] = np.einsum('g,gm,gn->mn', w, Q, Q); I1[l] = w @ Pp
    Pt = pw._poly((np.arange(nl) + 1) * DZ, H)[0]; Pb = pw._poly(np.arange(nl) * DZ, H)[0]; k, h, hc = p.k * 1e-3, p.h * 1e-6, p.hc * 1e-6
    f = c.f[:nl]; up = c.up[:nl].copy(); up[nl - 1] = f[nl - 1]; dn = c.dn[:nl]; sd = c.side[:nl] * p.sidef; PtPt = np.einsum('lm,ln->lmn', Pt, Pt); PbPb = np.einsum('lm,ln->lmn', Pb, Pb)
    ein = lambda s, *a: np.einsum(s, *a, optimize=True); GI = k * ein('lc,lmn->cmn', f, I)
    Rm = k * ein('lc,lmn->cmn', f, J) + hc * (f[0] * share)[:, None, None] * PbPb[0] + h * ein('lc,lmn->cmn', up, PtPt) + .5 * h * ein('lc,lmn->cmn', dn, PbPb) + h * ein('lc,lmn->cmn', sd, I)
    q = h * (p.Tbed - p.Tair) * (up.T @ Pt + .5 * dn.T @ Pb + sd.T @ I1); Kg, Me = (np.array([pw.unit_heat(*t)[i] for t in m.types])[m.ty] for i in (0, 1))
    V = ein('cij,cmn->cimjn', Kg, GI) + ein('cij,cmn->cimjn', Me, Rm); F = np.stack([np.bincount(m.conn.ravel(), np.repeat(q[:, a] * m.area / 4, 4), m.nn) for a in range(M)], 1)
    dat = np.bincount(m.pos, V.ravel(), m.nnz); dat[m.diag] += k * 1e-7; A = pw.sp.csc_matrix((dat, m.rows, m.ptr), shape=(m.nd, m.nd)); Bl = np.zeros((m.nn, 25))
    for i in range(4):
        v = V[:, i, :, i, :].reshape(m.nc, 25)
        for a in range(25): Bl[:, a] += np.bincount(m.conn[:, i], v[:, a], m.nn)
    Bi = np.empty((m.nn, 5, 5)); Bi[m.pnode] = np.linalg.inv(Bl.reshape(m.nn, 5, 5) + k * 1e-7 * np.eye(5)); prec = lambda r: np.einsum('nij,nj->ni', Bi, r.reshape(-1, 5)).ravel()
    b = m.todof(F); x = np.zeros_like(b); r = b.copy(); z_ = prec(r); d = z_.copy(); rz = r @ z_; b0 = np.sqrt(b @ b)
    for _ in range(600):                                                                           # conjugate gradients
        Ad = A @ d; al = rz / (d @ Ad); x += al * d; r -= al * Ad
        if np.sqrt(r @ r) < 1e-8 * b0: break
        z_ = prec(r); rn = r @ z_; d = z_ + rn / rz * d; rz = rn
    return p.Tbed - pw._poly(pw.ZMID[:nl], H)[0] @ m.tonode(x)[m.conn].mean(1).T


# ---------------------------------------------------------------- printing and cooling
def strains(m, U):
    """cell-centre strains of the bed face (exx, ezz, gxz) and their change per mm of height"""
    c = m.conn; dx = np.array([-1, 1, 1, -1]) / 2 / m.a[:, None]; dz = np.array([-1, -1, 1, 1]) / 2 / m.b[:, None]; g = lambda k, d: (U[c, k] * d).sum(1)
    return np.stack([g(0, dx), g(1, dz), g(0, dz) + g(1, dx)]), np.stack([g(3, dx), g(4, dz), g(3, dz) + g(4, dx)])
def stress(E, e, nu): q = E / (1 - nu**2); return np.stack([q * (e[0] + nu * e[1]), q * (nu * e[0] + e[1]), E / (2 * (1 + nu)) * e[2]])
def strain(E, s, nu): return np.stack([(s[0] - nu * s[1]) / E, (s[1] - nu * s[0]) / E, 2 * (1 + nu) / E * s[2]])

def three_points(m, solidn):
    """soft supports that stop the loose plate floating away; the shape is laid on the table afterwards"""
    k = [int(np.argmin((m.X - x)**2 + (m.Z - z)**2 + 1e6 * (~solidn))) for x, z in ((60, 60), (120, 60), (90, 130))]; s = np.zeros((m.nn, 5)); s[k, 2] = 1e5; s[k[0], :2] = 1e5; s[k[1], 1] = 1e5; return m.todof(s)

def print_and_cool(solid, m, p=P, leg=LEG, let_go=LET_GO, end=None, say=False):
    """leg = 0: everything stays stuck. Returns the shape on the bed (hot) and after cooling (cold): u, v, lift and two slopes per node,
    the lift after every layer (hist), the temperatures T, and the shrinkage locked into every layer and cell (eh, ec; for E_REF)"""
    end = p.Tair if end is None else end; pl = pw.Plate(m, solid, p); U = np.zeros((m.nn, 5)); f0 = pl.c.f[0]; An = np.maximum(pl.nodal(f0), 1e-9); solidn = An > .05
    xc, zc = m.X - m.X.min(), m.Z - m.Z.min(); d = np.minimum(xc, xc.max() - xc) + np.minimum(zc, zc.max() - zc); corner = d < leg - 1e-6
    press = np.zeros(m.nn, bool); Fn = np.zeros(m.nn); Ft = np.zeros((m.nn, 2)); Told = None; _, _, _, _, fn, fm = pl.UA; hist = []; sig = np.zeros((3, pw.NL, m.nc)); zz = pw.ZMID[:, None]
    def book(dU, ds, E, nl):
        e0, k = strains(m, dU); sig[:, :nl] += stress(E, e0[:, None, :] + k[:, None, :] * zz[:nl], p.nu); sig[:2, :nl] += ds
    def pulls(fe, ds, nl):
        dn = (fe * ds).sum(0) * pw.DZ; dm = (fe * ds * zz[:nl]).sum(0) * pw.DZ; return m.tonode(np.bincount(m.edof.ravel(), -(dn[:, None] * fn[m.ty] + dm[:, None] * fm[m.ty]).ravel(), m.nd))
    for nl in range(1, pw.NL + 1):
        stuck = solidn & ~(corner & (nl * pw.DZ > let_go + 1e-9)); loose = solidn & ~stuck; T = heat(m, pl.c, p, nl, gap_share(m, p, U[:, 2], loose)); ds = pw.sig_of(T, p).copy()
        if nl > 1: ds[:nl - 1] -= pw.sig_of(Told, p)
        A, B, Dd, S, kt, fe = pl.props(T); load = pulls(fe, ds, nl); kn, kt = pl.nodal(pl.kn_cell * f0), pl.nodal(kt * f0); F0n, F0t, U0 = Fn.copy(), Ft.copy(), U.copy()
        for _ in range(12):                                                                        # loose parts may lift, but not sink into the bed
            pr = press & loose; V, dg = pl.matrix(A, B, Dd, S, np.where(stuck | pr, kn, 0.), np.where(stuck, kt, 0.)); Rr = load.copy(); Rr[loose, 2] += F0n[loose]; Rr[loose, :2] += F0t[loose]; Rr[pr, 2] -= kn[pr] * U0[pr, 2]
            U = U0 + m.tonode(m.factor(V, dg).solve(m.todof(Rr))); new = loose & (U[:, 2] < 0)
            if (new != pr).sum() <= 2: break
            press = new
        book(U - U0, ds, pw.E_of(T, p), nl); Fn = np.where(stuck, F0n + kn * (U[:, 2] - U0[:, 2]), np.where(press & loose, kn * np.minimum(U[:, 2], 0), 0.)); Ft = np.where(stuck[:, None], F0t + kt[:, None] * (U[:, :2] - U0[:, :2]), 0.)
        hist.append(U[:, 2].astype(np.float32).copy()); Told = T
        if say: print('   %.1f mm printed, highest lift %.2f mm' % (nl * pw.DZ, max(U[solidn, 2].max(), 0)), flush=True)
    locked = lambda U: (lambda e0, k: e0[:, None, :] + k[:, None, :] * zz - strain(E_REF, sig, p.nu))(*strains(m, U))
    hot = U.copy(); eh = locked(hot); Tc = np.full_like(Told, end); ds = pw.sig_of(Tc, p) - pw.sig_of(Told, p); A, B, Dd, S, kt, fe = pl.props(Tc); Rr = pulls(fe, ds, pw.NL); Rr[:, 2] += Fn; Rr[:, :2] += Ft
    V, dg = pl.matrix(A, B, Dd, S, np.zeros(m.nn), np.zeros(m.nn)); cold = U + m.tonode(m.factor(V, dg + three_points(m, solidn)).solve(m.todof(Rr))); book(cold - hot, ds, pw.E_of(Tc, p), pw.NL)
    return dict(hot=hot, cold=cold, T=Told, hist=np.array(hist), eh=eh, ec=locked(cold), solid=solidn, stuck=stuck, fe=pl.c.f.astype(float))


# ---------------------------------------------------------------- reading the shapes
def on_table(m, w, solidn):
    """height above a flat table: the supporting plane below the middle of the plate"""
    h = ConvexHull(np.c_[m.X[solidn], m.Z[solidn], w[solidn]]); best = None
    for a, b, c, d in h.equations:
        if c < -1e-9:
            z0 = -(a * 90 + b * 90 + d) / c
            if best is None or z0 > best[0]: best = (z0, -a / c, -b / c, -d / c)
    return w - (best[1] * m.X + best[2] * m.Z + best[3])
def face(m, r, state): return on_table(m, r['cold'][:, 2], r['solid']) if state == 'Cooled30' else r['hot'][:, 2]
def edge(m, side): on, al = dict(top=(m.Z > 179.9, m.X), bottom=(m.Z < .1, m.X), left=(m.X < .1, m.Z), right=(m.X > 179.9, m.Z))[side]; i = np.where(on)[0]; return i[np.argsort(al[i])], al
def lifts(m, r, state):
    """the four corners, and the highest point in the middle 60 mm of each side"""
    w = face(m, r, state); o = {k: float(w[int(np.argmin((m.X - x)**2 + (m.Z - z)**2))]) for k, (x, z) in CORNERS.items()}
    for s in SIDES: i, al = edge(m, s); o[s] = float(w[i][(np.abs(al[i] - 90) <= 30.01) & r['solid'][i]].max())
    return o
def pull_by_height(solid, m, p=P):
    """highest pull on the bed (2 x 2 mm average) at the corners and along the whole outline, everything stuck, after every layer"""
    pl = pw.Plate(m, solid, p).build(); out = []
    for h, q in pl.hist:
        a = pw.patch_map(m, q); c = max(float(np.nanmax(a[i, j])) for i in (slice(None, 24), slice(-24, None)) for j in (slice(None, 24), slice(-24, None))); out.append((h, c, max(float(np.nanmax(v[1])) for v in pw.perimeter(a).values())))
    return out


# ---------------------------------------------------------------- the same shrinkage as a few numbers, for FreeCAD
def load_sheet(m, res):
    """Expansion coefficients (1e-6 per C) per 1-2 mm slab that carry the locked-in shrinkage into one FEM run, averaged over the plates in res:
    corners on the bed, corners and middle after cooling, whole modified plate after cooling. A slab's coefficient is its mean shrinkage divided by
    (its temperature - 65 C). FreeCAD's plates are 3D, so the part above the lowest slab is scaled afterwards until FreeCAD's mean corner lift
    matches the one of this model (freecad/LOAD_SHEET.md has the final numbers)."""
    xm, zm = m.X[m.conn].mean(1), m.Z[m.conn].mean(1); corner = np.minimum(xm, 180 - xm) + np.minimum(zm, 180 - zm) < LEG
    def mean(e, fe, mask): return np.array([float((.5 * (e[0][g] + e[1][g]) * fe[g] * m.area * mask).sum() / (fe[g] * m.area * mask).sum()) for g in SLABS])
    def at_E(r, E):                                                                                # same stress, FreeCAD's stiffness at 30 C
        e0, k = strains(m, r['cold']); t = e0[:, None, :] + k[:, None, :] * pw.ZMID[:, None]; return t - (t - r['ec']) * (E_REF / E)
    o = [r for n, r in res.items() if n.endswith('Original')]; q = [r for n, r in res.items() if n.endswith('Modified')]; out = {}
    if o:
        T = np.mean([[float((r['T'][g] * r['fe'][g] * m.area * corner).sum() / (r['fe'][g] * m.area * corner).sum()) for g in SLABS] for r in o], 0); out['corner slab temperatures on the bed, C'] = T.round(1).tolist()
        out['corners on the bed'] = (np.mean([mean(r['eh'], r['fe'], corner) for r in o], 0) / (T - SET) * 1e6).round(1).tolist(); c = [at_E(r, pw.E_of(np.array(ROOM), P)) for r in o]
        out['corners cooled'] = (np.mean([mean(a, r['fe'], corner) for a, r in zip(c, o)], 0) / (ROOM - SET) * 1e6).round(1).tolist(); out['middle cooled'] = (np.mean([mean(a, r['fe'], ~corner) for a, r in zip(c, o)], 0) / (ROOM - SET) * 1e6).round(1).tolist()
    if q: out['modified plate cooled'] = (np.mean([mean(at_E(r, pw.E_of(np.array(ROOM), P)), r['fe'], np.ones(m.nc, bool)) for r in q], 0) / (ROOM - SET) * 1e6).round(1).tolist()
    return out


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('plates', nargs='*', default=PLATES); a.add_argument('--coarse', action='store_true'); a.add_argument('--steps', default=STEPS); a.add_argument('--out', default='results'); a = a.parse_args()
    m = grid(COARSE if a.coarse else FINE); os.makedirs(a.out, exist_ok=True); res, rows = {}, {k: [] for k in ('lifts', 'side_profiles', 'lift_by_height', 'pull_by_height')}
    for n in a.plates:
        t = time.time(); solid = slice_plate(os.path.join(a.steps, '%s_Mount_%s.step' % tuple(n.split('_')))); r = res[n] = print_and_cool(solid, m, leg=LEG if n.endswith('Original') else 0.); plate, ver = n.split('_')
        np.savez_compressed(os.path.join(a.out, n + '.npz'), xl=m.xl, zl=m.zl, **{k: v.astype(np.float32) if k in ('T', 'eh', 'ec') else v for k, v in r.items()})
        for st in ('Bed65', 'Cooled30'):
            q = lifts(m, r, st); w = face(m, r, st); rows['lifts'].append([plate, ver, st] + ['%.3f' % max(v, 0) for v in q.values()] + ['%.3f' % w[r['solid']].max()]); print(n, st, {k: round(v, 2) for k, v in q.items()}, '(%.0f s)' % (time.time() - t), flush=True)
            for s in SIDES: i, al = edge(m, s); g = np.arange(0, 181, 2.); rows['side_profiles'] += [[plate, ver, st, s, '%g' % x, '%.4f' % max(y, 0)] for x, y in zip(g, np.interp(g, al[i], w[i]))]
        c = [int(np.argmin((m.X - x)**2 + (m.Z - z)**2)) for x, z in CORNERS.values()]; rows['lift_by_height'] += [[plate, ver, '%.1f' % ((i + 1) * pw.DZ)] + ['%.4f' % max(v, 0) for v in h[c]] for i, h in enumerate(r['hist'])]
        rows['pull_by_height'] += [[plate, ver, '%.1f' % h, '%.3f' % c_, '%.3f' % e_] for h, c_, e_ in pull_by_height(solid, m)]
    head = dict(lifts=['plate', 'version', 'state'] + [k + ' corner_mm' for k in CORNERS] + [k + ' side, highest in its middle 60 mm_mm' for k in SIDES] + ['highest anywhere_mm'], side_profiles=['plate', 'version', 'state', 'side', 'distance_from_left_or_bottom_corner_mm', 'lift_mm'],
                lift_by_height=['plate', 'version', 'printed_height_mm'] + [k + ' corner_mm' for k in CORNERS], pull_by_height=['plate', 'version', 'printed_height_mm', 'highest pull at the corners_MPa', 'highest pull along the outline_MPa'])
    for k, v in rows.items():
        with open(os.path.join(a.out, k + '.csv'), 'w', newline='') as fh: csv.writer(fh).writerows([head[k]] + v)
    json.dump(load_sheet(m, res), open(os.path.join(a.out, 'load_sheet_raw.json'), 'w'), indent=1)
