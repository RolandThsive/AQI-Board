"""platewarp.py - second-opinion warping model: a 2D shear-flexible plate on a bed of springs.

Every point of the plate carries its real through-thickness stack (0.2 mm print layers read
from the STEP).  Steps for one design:
  1 heat   : bed below, air above and round the sides.  Temperature is written as
             T(x,z,y) = Tbed - sum_m a_m(x,z) P_m(y) (polynomials through the thickness,
             a_m on the 2D mesh), solved for each stage of the print.
  2 shrink : a layer is stress-free at the softening point when it is laid, on the shape the
             plate has at that moment; cooling below that point builds in-plane tension.
             Its sum and its lever arm above the bed are the shrink force and moment.
  3 plate  : 5 unknowns per node (u, v in the bed face, lift w, two rotations), membrane and
             bending coupled because the bed face, not mid-thickness, is the reference.
  4 bed    : springs against lifting and sliding under every node.  All stuck -> pull map.
             Optional: springs let go above a limit (see letgo()).
Units: mm, N, MPa, degC, W.
"""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla, time
from dataclasses import dataclass, replace

HERE = os.path.dirname(os.path.abspath(__file__))
RES, DZ, NL, SIDE, NR = 0.25, 0.2, 35, 180.0, 720
ZMID = (np.arange(NL) + 0.5) * DZ
M = 5                       # polynomials through the thickness (0..4)

@dataclass(frozen=True)
class Par:
    Tbed: float = 60.0      # bed setting, degC
    Tair: float = 26.5      # room air
    h: float = 15.0         # heat loss to air incl. radiation and a 10 % fan, W/m2K
    hc: float = 500.0       # contact bed -> plate, W/m2K
    k: float = 0.16         # PLA conductivity, W/mK
    Ts: float = 58.5        # softening point: half the stiffness is gone
    width: float = 1.2      # how sharp the softening is, degC
    E25: float = 3000.0     # stiffness at 25 degC, MPa
    dE: float = 0.005       # stiffness lost per degC below softening (fraction)
    Efloor: float = 0.002   # fraction of the stiffness left when soft
    nu: float = 0.36
    alpha: float = 70e-6    # shrinkage per degC
    kn: float = 1600.0      # bed spring against lifting under hard PLA, N/mm3 (matched to slice2d.py)
    bs: float = 0.25        # how much of the extra give of softened PLA counts in that spring (matched to slice2d.py)
    ktb: float = 3000.0     # bed coating against sliding, N/mm3 (in series with soft PLA)
    ktres: bool = True      # count only shear give that the plate rotation leaves out
    lump: int = 5           # print layers added per stage
    onestep: bool = False   # True: whole plate appears at once, then cools
    infill: float = 1.0     # solid fraction of the core
    sidef: float = 1.0      # heat loss of upright side faces relative to the top face
    qnoz: float = 0.0       # heat carried in by fresh plastic on the growing face, W/m2

# ---------------------------------------------------------------- material laws
def E_of(T, p):
    return p.E25 * (1 - p.dE * (T - 25.0)) * (p.Efloor + (1 - p.Efloor) / (1 + np.exp((T - p.Ts) / p.width)))

_cache = {}
def sig_of(T, p):
    """in-plane stress (equal in x and z) after cooling to T with no in-plane movement"""
    key = (p.Ts, p.width, p.E25, p.dE, p.Efloor, p.nu, p.alpha)
    if key not in _cache:
        t = np.linspace(-20, 100, 6001); e = E_of(t, p) * p.alpha / (1 - p.nu)
        c = np.concatenate([[0], np.cumsum(0.5 * (e[1:] + e[:-1]) * np.diff(t))])
        _cache[key] = (t, c[-1] - c)
    t, s = _cache[key]
    return np.interp(T, t, s)

# ---------------------------------------------------------------- geometry
def raster(name):
    """solid[l, ix, iz] for the 35 print layers on the 0.25 mm raster (iz=0 is the bottom edge)"""
    d = np.load(f"{HERE}/stack_{name}.npz"); sl, m = d["slabs"], d["masks"]
    out = np.zeros((NL, NR, NR), bool)
    for l, z in enumerate(ZMID):
        k = np.where((sl[:, 0] <= z) & (z < sl[:, 1]))[0]
        if len(k): out[l] = m[k[0]]
    return out

def lines(parts):
    """parts: list of (end, step) -> grid lines from 0 (steps are multiples of 0.25)"""
    out = [0.0]
    for end, step in parts:
        n = int(round((end - out[-1]) / step)); out += list(out[-1] + (np.arange(n) + 1) * (end - out[-1]) / n)
    return np.array(out)

def _nd(ix0, ix1, iz0, iz1, nz1, out):
    """nested dissection of the node box [ix0,ix1) x [iz0,iz1)"""
    wx, wz = ix1 - ix0, iz1 - iz0
    if wx <= 0 or wz <= 0: return
    if wx * wz <= 24 or max(wx, wz) <= 3:
        g = np.add.outer(np.arange(ix0, ix1) * nz1, np.arange(iz0, iz1)); out.append(g.ravel()); return
    if wx >= wz:
        m = (ix0 + ix1) // 2
        _nd(ix0, m, iz0, iz1, nz1, out); _nd(m + 1, ix1, iz0, iz1, nz1, out)
        out.append(m * nz1 + np.arange(iz0, iz1))
    else:
        m = (iz0 + iz1) // 2
        _nd(ix0, ix1, iz0, m, nz1, out); _nd(ix0, ix1, m + 1, iz1, nz1, out)
        out.append(np.arange(ix0, ix1) * nz1 + m)

class Mesh:
    """tensor grid of rectangular cells; lines in mm measured from the left / bottom edge"""
    def __init__(self, xl, zl):
        self.xl, self.zl = np.asarray(xl, float), np.asarray(zl, float)
        self.nx, self.nz = len(xl) - 1, len(zl) - 1
        self.nn = (self.nx + 1) * (self.nz + 1)
        i, j = np.meshgrid(np.arange(self.nx), np.arange(self.nz), indexing="ij"); i, j = i.ravel(), j.ravel()
        n = lambda a, b: a * (self.nz + 1) + b
        self.conn = np.c_[n(i, j), n(i + 1, j), n(i + 1, j + 1), n(i, j + 1)]
        self.a, self.b = np.diff(self.xl)[i], np.diff(self.zl)[j]
        self.nc = len(i); self.area = self.a * self.b
        self.X = np.repeat(self.xl, self.nz + 1); self.Z = np.tile(self.zl, self.nx + 1)
        self.nodeA = np.bincount(self.conn.ravel(), np.repeat(self.area / 4, 4), self.nn)
        out = []; _nd(0, self.nx + 1, 0, self.nz + 1, self.nz + 1, out); order = np.concatenate(out)
        self.pnode = np.empty(self.nn, int); self.pnode[order] = np.arange(self.nn)
        d = 5; self.nd = d * self.nn
        e = (self.pnode[self.conn][:, :, None] * d + np.arange(d)).reshape(self.nc, 20)   # permuted dofs
        self.edof = e
        r = np.repeat(e, 20, axis=1).ravel(); c = np.tile(e, (1, 20)).ravel()
        key = c.astype(np.int64) * self.nd + r
        u, inv = np.unique(key, return_inverse=True)
        self.pos = inv; self.nnz = len(u)
        self.rows = (u % self.nd).astype(np.int32)
        self.ptr = np.searchsorted(u // self.nd, np.arange(self.nd + 1)).astype(np.int32)
        dk = np.arange(self.nd, dtype=np.int64) * self.nd + np.arange(self.nd)
        self.diag = np.searchsorted(u, dk)
        ab = np.round(np.c_[self.a, self.b], 6); self.types, self.ty = np.unique(ab, axis=0, return_inverse=True)
        self.ty = self.ty.ravel()
        # raster block edges
        self.rx = np.round(self.xl / RES).astype(int); self.rz = np.round(self.zl / RES).astype(int)

    def factor(self, cellvals, diagadd):
        dat = np.bincount(self.pos, cellvals.ravel(), self.nnz)
        dat[self.diag] += diagadd
        A = sp.csc_matrix((dat, self.rows, self.ptr), shape=(self.nd, self.nd))
        return sla.splu(A, permc_spec="NATURAL", diag_pivot_thresh=0.0,
                        options=dict(SymmetricMode=True, Equil=False))
    def todof(self, nodal):                       # (nn, 5) -> permuted vector
        v = np.empty(self.nd); v[(self.pnode[:, None] * 5 + np.arange(5)).ravel()] = nodal.ravel(); return v
    def tonode(self, v):
        return v[(self.pnode[:, None] * 5 + np.arange(5))]

def block_sum(img, mesh):
    s = np.add.reduceat(img[..., mesh.rx[0]:mesh.rx[-1], :], mesh.rx[:-1] - mesh.rx[0], axis=-2)
    s = np.add.reduceat(s[..., mesh.rz[0]:mesh.rz[-1]], mesh.rz[:-1] - mesh.rz[0], axis=-1)
    return s.reshape(img.shape[:-2] + (-1,))

class Cells:
    """per cell and per print layer: solid fraction, exposed top, exposed side length"""
    def __init__(self, solid, mesh):
        nr = (mesh.area / RES**2)
        self.f = block_sum(solid.astype(np.float32), mesh) / nr
        pad = np.zeros((1, NR, NR), bool)
        up = solid & ~np.concatenate([solid[1:], pad]); dn = solid & ~np.concatenate([np.ones((1, NR, NR), bool), solid[:-1]])
        self.up = block_sum(up.astype(np.float32), mesh) / nr
        self.dn = block_sum(dn.astype(np.float32), mesh) / nr
        side = np.zeros(solid.shape, np.float32)
        side[:, 1:, :] += solid[:, 1:, :] & ~solid[:, :-1, :]; side[:, :-1, :] += solid[:, :-1, :] & ~solid[:, 1:, :]
        side[:, :, 1:] += solid[:, :, 1:] & ~solid[:, :, :-1]; side[:, :, :-1] += solid[:, :, :-1] & ~solid[:, :, 1:]
        side[:, 0, :] += solid[:, 0, :]; side[:, -1, :] += solid[:, -1, :]
        side[:, :, 0] += solid[:, :, 0]; side[:, :, -1] += solid[:, :, -1]
        self.side = block_sum(side, mesh) * RES / mesh.area          # mm of side face per mm2 of cell

# ---------------------------------------------------------------- unit element matrices
_G = np.array([-1, 1]) / np.sqrt(3)
def _shape(xi, et):
    xs, es = np.array([-1, 1, 1, -1]), np.array([-1, -1, 1, 1])
    N = 0.25 * (1 + xi * xs) * (1 + et * es)
    return N, 0.25 * xs * (1 + et * es), 0.25 * es * (1 + xi * xs)

def unit_plate(a, b, nu):
    """20x20 matrices for unit A, B, D, S and 20-vectors for unit n and m (dofs u v w px py)"""
    Q = np.array([[1, nu, 0], [nu, 1, 0], [0, 0, (1 - nu) / 2]])
    KA, KB, KD = (np.zeros((20, 20)) for _ in range(3)); fn, fm = np.zeros(20), np.zeros(20)
    for xi in _G:
        for et in _G:
            N, dx, dy = _shape(xi, et); dx, dy = dx * 2 / a, dy * 2 / b; w = a * b / 4
            Bm, Bb = np.zeros((3, 20)), np.zeros((3, 20))
            for i in range(4):
                Bm[0, 5*i] = dx[i]; Bm[1, 5*i+1] = dy[i]; Bm[2, 5*i] = dy[i]; Bm[2, 5*i+1] = dx[i]
                Bb[0, 5*i+3] = dx[i]; Bb[1, 5*i+4] = dy[i]; Bb[2, 5*i+3] = dy[i]; Bb[2, 5*i+4] = dx[i]
            KA += w * Bm.T @ Q @ Bm; KD += w * Bb.T @ Q @ Bb; KB += w * (Bm.T @ Q @ Bb + Bb.T @ Q @ Bm)
            fn += w * (Bm[0] + Bm[1]); fm += w * (Bb[0] + Bb[1])
    # shear, tied at mid-sides (MITC4)
    gb, gt, gl, gr = (np.zeros(20) for _ in range(4))
    gb[2], gb[7], gb[3], gb[8] = -1/a, 1/a, .5, .5
    gt[17], gt[12], gt[18], gt[13] = -1/a, 1/a, .5, .5
    gl[2], gl[17], gl[4], gl[19] = -1/b, 1/b, .5, .5
    gr[7], gr[12], gr[9], gr[14] = -1/b, 1/b, .5, .5
    o = np.outer
    KS = a * b * ((o(gb, gb) + o(gt, gt) + o(gl, gl) + o(gr, gr)) / 3 + (o(gb, gt) + o(gt, gb) + o(gl, gr) + o(gr, gl)) / 6)
    return KA, KB, KD, KS, fn, fm

def unit_heat(a, b):
    Kg, Me = np.zeros((4, 4)), np.zeros((4, 4))
    for xi in _G:
        for et in _G:
            N, dx, dy = _shape(xi, et); dx, dy = dx * 2 / a, dy * 2 / b; w = a * b / 4
            Kg += w * (np.outer(dx, dx) + np.outer(dy, dy)); Me += w * np.outer(N, N)
    return Kg, Me

# ---------------------------------------------------------------- heat
def _poly(z, H):
    """shifted Legendre polynomials 0..4 and slopes on [0, H]"""
    s = 2 * np.asarray(z, float) / H - 1
    P = np.stack([np.ones_like(s), s, (3*s**2 - 1)/2, (5*s**3 - 3*s)/2, (35*s**4 - 30*s**2 + 3)/8], -1)
    Q = np.stack([np.zeros_like(s), np.ones_like(s), 3*s, (15*s**2 - 3)/2, (140*s**3 - 60*s)/8], -1) * 2 / H
    return P, Q

def heat(mesh, cells, p, nl, kfac):
    """temperature at the middle of every active print layer of every cell, for a print nl layers high"""
    H = nl * DZ; g, wg = np.polynomial.legendre.leggauss(5)
    I = np.zeros((nl, M, M)); J = np.zeros((nl, M, M)); I1 = np.zeros((nl, M))
    for l in range(nl):
        z = (l + 0.5 + g / 2) * DZ; P, Q = _poly(z, H); w = wg * DZ / 2
        I[l] = np.einsum("g,gm,gn->mn", w, P, P); J[l] = np.einsum("g,gm,gn->mn", w, Q, Q); I1[l] = w @ P
    Pt = _poly((np.arange(nl) + 1) * DZ, H)[0]; Pb = _poly(np.arange(nl) * DZ, H)[0]
    k, h, hc = p.k * 1e-3, p.h * 1e-6, p.hc * 1e-6
    f = cells.f[:nl]; up = cells.up[:nl].copy(); up[nl-1] = f[nl-1]; dn = cells.dn[:nl]; sd = cells.side[:nl] * p.sidef
    fk = f * kfac[:nl]
    PtPt = np.einsum("lm,ln->lmn", Pt, Pt); PbPb = np.einsum("lm,ln->lmn", Pb, Pb)
    GI = k * np.einsum("lc,lmn->cmn", fk, I, optimize=True)
    R = k * np.einsum("lc,lmn->cmn", fk, J, optimize=True) + hc * f[0][:, None, None] * PbPb[0] \
        + h * np.einsum("lc,lmn->cmn", up, PtPt, optimize=True) + 0.5 * h * np.einsum("lc,lmn->cmn", dn, PbPb, optimize=True) \
        + h * np.einsum("lc,lmn->cmn", sd, I, optimize=True)
    TH = p.Tbed - p.Tair
    q = h * TH * (up.T @ Pt + 0.5 * dn.T @ Pb + sd.T @ I1)
    if p.qnoz: q -= p.qnoz * 1e-6 * np.outer(f[nl-1], Pt[nl-1])
    Kg = np.array([unit_heat(*t)[0] for t in mesh.types])[mesh.ty]; Me = np.array([unit_heat(*t)[1] for t in mesh.types])[mesh.ty]
    V = np.einsum("cij,cmn->cimjn", Kg, GI, optimize=True) + np.einsum("cij,cmn->cimjn", Me, R, optimize=True)
    F = np.zeros((mesh.nn, 5))
    for m_ in range(M): F[:, m_] = np.bincount(mesh.conn.ravel(), np.repeat(q[:, m_] * mesh.area / 4, 4), mesh.nn)
    dat = np.bincount(mesh.pos, V.ravel(), mesh.nnz); dat[mesh.diag] += k * 1e-7
    A = sp.csc_matrix((dat, mesh.rows, mesh.ptr), shape=(mesh.nd, mesh.nd))
    Bl = np.zeros((mesh.nn, 25))
    for i in range(4):
        v = V[:, i, :, i, :].reshape(mesh.nc, 25)
        for q_ in range(25): Bl[:, q_] += np.bincount(mesh.conn[:, i], v[:, q_], mesh.nn)
    Bl = Bl.reshape(mesh.nn, 5, 5) + k * 1e-7 * np.eye(5)
    Bi = np.empty_like(Bl); Bi[mesh.pnode] = np.linalg.inv(Bl)
    prec = lambda r: np.einsum("nij,nj->ni", Bi, r.reshape(-1, 5)).ravel()
    b = mesh.todof(F); x = np.zeros_like(b); r = b.copy(); z_ = prec(r); d_ = z_.copy(); rz = r @ z_; b0 = np.sqrt(b @ b)
    for it in range(400):
        Ad = A @ d_; al = rz / (d_ @ Ad); x += al * d_; r -= al * Ad
        if np.sqrt(r @ r) < 1e-8 * b0: break
        z_ = prec(r); rn = r @ z_; d_ = z_ + rn / rz * d_; rz = rn
    heat.iterations = it + 1
    a = mesh.tonode(x)
    ac = a[mesh.conn].mean(1)                                    # cell centre
    Pm = _poly(ZMID[:nl], H)[0]
    return p.Tbed - Pm @ ac.T                                    # (nl, cells)

# ---------------------------------------------------------------- plate
class Plate:
    def __init__(self, mesh, solid, p, sym=(False, False, False, False), cells=None, core=None):
        """sym: symmetry lines at x-low, x-high, z-low, z-high of the mesh"""
        self.m, self.p, self.sym = mesh, p, sym
        self.c = cells or Cells(solid, mesh)
        self.core = core                                          # (layers, cells) solid share of the material, for sparse infill
        self.UA = [np.array(v) for v in zip(*[unit_plate(a, b, p.nu) for a, b in mesh.types])]
        self.fix = np.zeros((mesh.nn, 5), bool)
        X, Z = mesh.X, mesh.Z
        if sym[0]: self.fix[X == mesh.xl[0]] |= np.array([1, 0, 0, 1, 0], bool)
        if sym[1]: self.fix[X == mesh.xl[-1]] |= np.array([1, 0, 0, 1, 0], bool)
        if sym[2]: self.fix[Z == mesh.zl[0]] |= np.array([0, 1, 0, 0, 1], bool)
        if sym[3]: self.fix[Z == mesh.zl[-1]] |= np.array([0, 1, 0, 0, 1], bool)

    def props(self, T):
        """section numbers of every cell for the layers present"""
        p = self.p; nl = len(T); f = self.c.f[:nl].astype(float)
        E = E_of(T, p); G = E / (2 * (1 + p.nu)); z = ZMID[:nl, None]
        if self.core is not None: fe = f * self.core[:nl]
        else: fe = f
        Eb = E / (1 - p.nu**2)
        A = (fe * Eb).sum(0) * DZ; B = (fe * Eb * z).sum(0) * DZ; Dd = (fe * Eb * (z**2 + DZ**2 / 12)).sum(0) * DZ
        # shear stiffness from the shear-stress profile of the real stack (gives 5/6 G t for an even one)
        Am = np.maximum(A, 1e-9); zc = B / Am; Dc = np.maximum(Dd - B**2 / Am, 1e-9)
        Gf = np.maximum(G * fe, 1e-6)
        mom = fe * Eb * (z - zc) * DZ; gb = (np.cumsum(mom[::-1], 0)[::-1] - 0.5 * mom) / Dc
        on = fe > 1e-3
        S = 1 / np.maximum((np.where(on, gb**2 / Gf, 0)).sum(0) * DZ, 1e-9)
        S = np.where(A > 1e-3 * p.E25 * DZ, S, 1e-6)
        # sliding: coating in series with the part of the section's shear give that the plate rotation does not already hold
        up = np.cumsum((fe * Eb)[::-1], 0)[::-1] - 0.5 * fe * Eb
        g = up * DZ / Am
        comp = np.maximum(np.where(on, g**2 / Gf, 0).sum(0) * DZ - zc**2 / S, 0) if p.ktres else np.where(on, g**2 / Gf, 0).sum(0) * DZ
        kt = 1 / (1 / p.ktb + comp)
        hard = p.E25 * (1 - p.dE * (T - 25.0))
        self.kn_cell = 1 / (1 / p.kn + p.bs * (f * (1 / E - 1 / hard)).sum(0) * DZ)
        return A, B, Dd, S, kt, fe

    def matrix(self, A, B, Dd, S, kn_nodes, kt_nodes):
        m = self.m; KA, KB, KD, KS, _, _ = self.UA; t = m.ty
        V = A[:, None, None] * KA[t] + B[:, None, None] * KB[t] + Dd[:, None, None] * KD[t] + S[:, None, None] * KS[t]
        d = np.zeros((m.nn, 5)); d[:, 0] = d[:, 1] = kt_nodes; d[:, 2] = kn_nodes
        d += 1e-9 * self.p.E25                                     # holes: keep the matrix regular
        d[self.fix] += 1e12
        return V.reshape(m.nc, 400), m.todof(d)

    def nodal(self, cellvals):
        m = self.m
        return np.bincount(m.conn.ravel(), np.repeat(cellvals * m.area / 4, 4), m.nn)

    def build(self, verbose=False, keep=False):
        """print the plate stage by stage with everything stuck; returns bed pulls (MPa) at the nodes"""
        p, m = self.p, self.m; t0 = time.time()
        stages = [NL] if p.onestep else list(range(p.lump, NL, p.lump)) + [NL]
        Told = None; nold = 0; U = np.zeros((m.nn, 5)); tn = np.zeros(m.nn); tt = np.zeros((m.nn, 2)); hist = []
        _, _, _, _, fn, fm = self.UA
        for nl in stages:
            kfac = np.ones((NL, 1)) if self.core is None else self.kcore
            T = heat(m, self.c, p, nl, kfac)
            s = sig_of(T, p); ds = s.copy()
            if nold: ds[:nold] -= sig_of(Told, p)
            A, B, Dd, S, kt, fe = self.props(T)
            dn = (fe * ds).sum(0) * DZ; dm = (fe * ds * ZMID[:nl, None]).sum(0) * DZ
            F = -(dn[:, None] * fn[m.ty] + dm[:, None] * fm[m.ty])
            f0 = self.c.f[0]
            kn_n, kt_n = self.nodal(self.kn_cell * f0), self.nodal(kt * f0)
            V, d = self.matrix(A, B, Dd, S, kn_n, kt_n)
            lu = m.factor(V, d)
            b = np.bincount(m.edof.ravel(), F.ravel(), m.nd)
            dU = m.tonode(lu.solve(b)); U += dU
            An = np.maximum(self.nodal(f0), 1e-9)
            tn += kn_n * dU[:, 2] / An; tt += (kt_n / An)[:, None] * dU[:, :2]
            hist.append((nl * DZ, tn.copy())); Told, nold = T, nl
            if verbose: print("   stage %.1f mm  T %.1f..%.1f  pull max %.2f MPa  %.1fs" % (nl*DZ, T[self.c.f[:nl] > .5].min(), T[self.c.f[:nl] > .5].max(), tn.max(), time.time()-t0))
        self.T, self.U, self.tn, self.tt, self.hist = T, U, tn, tt, hist
        self.final = (A, B, Dd, S, kn_n, kt_n, An, dn, dm)
        return self

# ---------------------------------------------------------------- reading the edge
PATCH = 2.0                                                      # mm, side of the square over which a pull is averaged
def fine_map(mesh, tn):
    """bed pull on the 0.25 mm raster of the whole plate; a half plate (x 0..90) is mirrored, missing parts are NaN"""
    c = (np.arange(int(round((mesh.xl[-1] - mesh.xl[0]) / RES))) + .5) * RES + mesh.xl[0]
    d = (np.arange(int(round((mesh.zl[-1] - mesh.zl[0]) / RES))) + .5) * RES + mesh.zl[0]
    F = tn.reshape(mesh.nx + 1, mesh.nz + 1)
    ix = np.clip(np.searchsorted(mesh.xl, c) - 1, 0, mesh.nx - 1); iz = np.clip(np.searchsorted(mesh.zl, d) - 1, 0, mesh.nz - 1)
    u = ((c - mesh.xl[ix]) / (mesh.xl[ix+1] - mesh.xl[ix]))[:, None]; v = ((d - mesh.zl[iz]) / (mesh.zl[iz+1] - mesh.zl[iz]))[None, :]
    a = F[np.ix_(ix, iz)]*(1-u)*(1-v) + F[np.ix_(ix+1, iz)]*u*(1-v) + F[np.ix_(ix, iz+1)]*(1-u)*v + F[np.ix_(ix+1, iz+1)]*u*v
    full = np.full((NR, NR), np.nan); i0, j0 = int(round(mesh.xl[0] / RES)), int(round(mesh.zl[0] / RES))
    full[i0:i0 + len(c), j0:j0 + len(d)] = a
    if mesh.xl[-1] == 90.0: full[NR // 2:] = full[:NR // 2][::-1]
    return full

def patch_map(mesh, tn, size=None):
    """bed pull averaged over 2 x 2 mm squares; entry [i, j] is the square whose low corner is (i, j)*0.25 mm"""
    a = fine_map(mesh, tn); n = int((size or PATCH) / RES)
    C = np.zeros((NR + 1, NR + 1)); C[1:, 1:] = np.nan_to_num(a, nan=1e6).cumsum(0).cumsum(1)
    m = (C[n:, n:] - C[:-n, n:] - C[n:, :-n] + C[:-n, :-n]) / n**2
    return np.where(m > 1e3, np.nan, m)

def perimeter(pm):
    """pull of the outermost 2 mm, going round: top edge left->right, right side down, bottom right->left, left side up"""
    s = np.arange(pm.shape[0]) * RES + (SIDE - (pm.shape[0] - 1) * RES) / 2   # distance from the left / bottom edge to the patch middle
    return dict(top=(s, pm[:, -1]), right=(s, pm[-1, :]), bottom=(s, pm[:, 0]), left=(s, pm[0, :]))

STRETCH = {   # name: list of (edge, from, to) in mm from the left / bottom end of that edge
    "top corners":                               [("top", 0, 6), ("top", 174, 180), ("left", 174, 180), ("right", 174, 180)],
    "bottom corners":                            [("bottom", 0, 6), ("bottom", 174, 180), ("left", 0, 6), ("right", 0, 6)],
    "top edge over the slots":                   [("top", 6, 30), ("top", 150, 174)],
    "top edge, ends of thin zone (x 35, 145)":   [("top", 30, 45), ("top", 135, 150)],
    "top edge, middle":                          [("top", 45, 135)],
    "sides beside the wide slot parts":          [("left", 6, 41), ("right", 6, 41), ("left", 139, 174), ("right", 139, 174)],
    "sides, ends of thin zone (z +-40)":         [("left", 41, 57), ("right", 41, 57), ("left", 123, 139), ("right", 123, 139)],
    "sides, middle":                             [("left", 57, 123), ("right", 57, 123)],
    "bottom edge, rib beside the slot (x 6-10)": [("bottom", 6, 10), ("bottom", 170, 174)],
    "bottom edge, slot floors":                  [("bottom", 10, 32), ("bottom", 148, 170)],
    "bottom edge, beside the slot run-outs":     [("bottom", 32, 45), ("bottom", 135, 148)],
    "bottom edge, between slot and channel":     [("bottom", 45, 69), ("bottom", 111, 135)],
    "bottom edge, beside the channel exit":      [("bottom", 69, 78.5), ("bottom", 101.5, 111)],
    "bottom edge, channel floor":                [("bottom", 80, 100)],
}
def stretches(pm):
    """largest pull in each stretch of the edge (MPa)"""
    per = perimeter(pm); out = {}
    for k, segs in STRETCH.items():
        out[k] = float(np.nanmax(np.concatenate([per[e][1][(per[e][0] >= a) & (per[e][0] <= b)] for e, a, b in segs])))
    return out

def inside(pm, near=20.0):
    """largest pull further in than the outer 2 mm but within `near` mm of the outline, and where (x, height above the bottom edge)"""
    n = NR + 1 - pm.shape[0]; q = np.nan_to_num(pm, nan=-9.0); q[:n] = q[-n:] = -9; q[:, :n] = q[:, -n:] = -9
    m = int(near / RES); q[m:-m, m:-m] = -9
    k = np.unravel_index(q.argmax(), q.shape)
    return float(q.max()), k[0] * RES + n * RES / 2, k[1] * RES + n * RES / 2

# ---------------------------------------------------------------- ready-made meshes
def mesh_full(h=1.0):  return Mesh(lines([(40, h), (140, 2.5), (180, h)]), lines([(55, h), (125, 2.5), (180, h)]))
def mesh_half(h=1.0):  return Mesh(lines([(40, h), (90, 2.5)]), lines([(55, h), (125, 2.5), (180, h)]))
HALF = (False, True, False, False)
def mesh_topquarter(h=0.5): return Mesh(lines([(40, h), (90, 2.5)]), 90.0 + lines([(35, 2.5), (90, h)]))
QUART = (False, True, True, False)
