# -*- coding: utf-8 -*-
"""WallMount_Warp_FEM.FCMacro - FreeCAD FEM (CalculiX) set-up for the warp of the AQI Board wall mounts.

Six plates, 180 x 180 x 7 mm, PLA, printed front face down: Thermometer, VOC and Hygrometer, each as Original (full thickness
to the edge) and Modified (a 1.6 mm thin edge all round). For each it builds two analyses:
  * Bed65    - the print has just finished and still lies on the 65 C bed. The bed heats from below, 30 C air cools the rest.
               Original: the bed holds the middle, the four corners have let go over @LEG@ mm along each side.
               Modified: the thin edge pulls less than the bed's grip, so the bed holds the whole plate.
  * Cooled30 - bed and plate have cooled to 30 C and the plate has come off. It lies free on a flat table.
The corners that let go, and the whole of a modified plate, are cut into @NSLAB@ slabs. Every slab has its own expansion coefficient,
taken from LOAD_SHEET.md: that is how the shrinkage that builds up layer by layer gets into one FEM run.

Needs FreeCAD 1.0 or newer; Gmsh and CalculiX come with the FreeCAD installers.
@TESTED@

How to use
  1. Keep this file in 'AQI-Board/CAD/3D Simulation and Analysis/Wall Mount Warp/freecad', so it finds the plates in
     'AQI-Board/CAD/Step Files'; or set STEPS_DIR below.
  2. Choose PLATES and STATES below.
  3. FreeCAD window: Macro > Macros... > select this file > Execute. The analyses appear in the model tree, meshed.
     For each one: double-click its CalculiX solver > Write .inp file > Run CalculiX, then open the result.
     Or set RUN = True: the macro solves them all and prints the lift of every corner and side (Report view), and with
     VTU_DIR set it also writes a file for ParaView for each analysis.
  4. Headless: freecadcmd WallMount_Warp_FEM.FCMacro, with RUN = True.
Coordinates are the ones of your CAD file: y = -7 is the front face (on the bed), y = 0 the back, z points up the wall.
"""
import os, json, math, time
import FreeCAD
import Part
import ObjectsFem
from FreeCAD import Vector
from BOPTools import SplitAPI

# ------------------------------------------------------------------ settings
STEPS_DIR = ''                      # folder with the plates' STEP files; empty: 'CAD/Step Files' is searched near this macro
PLATES = ['Thermometer_Original']   # any of 'Thermometer_Original', 'Thermometer_Modified', 'VOC_Original', 'VOC_Modified',
                                    # 'Hygrometer_Original', 'Hygrometer_Modified'
STATES = ['Bed65', 'Cooled30']      # which of the two analyses to build
BED_TEMP = None                     # C, bed temperature of the Bed65 analysis; None: the load sheet's
ROOM_TEMP = None                    # C, air temperature, and the temperature of the cooled plate; None: the load sheet's
SHRINK_SCALE = 1.0                  # makes the locked-in shrinkage larger or smaller, to match a lift you measured
MESH_MAX = @MESHMAX@                      # mm, largest element (middle of the plate)
MESH_CORNER = @MESHCORNER@                   # mm, in the corners
MESH_NOW = True                     # True: mesh every analysis right away
RUN = False                         # True: also solve every analysis with CalculiX and print the lifts
RETAG_OPEN_DOCUMENT = False         # True: build nothing; prepare the mesh groups of the open document again (after re-meshing by hand)
FAST_LOOKUP = True                  # True: FreeCAD takes the nodes of picked faces and solids from Gmsh's mesh groups (seconds, not minutes)
SAVE_AS = ''                        # optional .FCStd path to save the document at the end
RESULTS_CSV = ''                    # optional .csv path for the RUN = True lifts
VTU_DIR = ''                        # optional folder for ParaView files (.vtu) of the RUN = True results
WORK_DIR = ''                       # optional folder for the CalculiX files; empty: a temporary folder

DATA = json.loads(r'''@JSON@''')
SIDES = ('top', 'bottom', 'left', 'right')            # seen from the front of the mounted plate: left = low x, top = high z
CORNERS = ('top left', 'top right', 'bottom left', 'bottom right')
OLD_FREECAD = tuple(int(''.join(c for c in v if c.isdigit()) or 0) for v in FreeCAD.Version()[:2]) < (1, 1)


def log(text):
    FreeCAD.Console.PrintMessage(text + '\n')


# ------------------------------------------------------------------ geometry
def steps_dir():
    if STEPS_DIR:
        return STEPS_DIR
    here = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
    for up in ('', '..', os.path.join('..', '..'), os.path.join('..', '..', '..')):
        for name in (os.path.join('CAD', 'Step Files'), 'Step Files'):
            cand = os.path.normpath(os.path.join(here, up, name))
            if os.path.isfile(os.path.join(cand, DATA['plates']['Thermometer_Original']['step'])):
                return cand
    raise RuntimeError("The plates' STEP files were not found ('CAD/Step Files' up to three folders above this macro): set STEPS_DIR")


def cut_plate(name):
    """The plate as one body of glued pieces. Original: the middle, and four corners cut into slabs. Modified: the whole plate cut
    into slabs. Returns the shape and, for every solid in it, (zone, slab number); zone is 'middle', 'plate' or a corner's name."""
    sh = Part.read(os.path.join(steps_dir(), DATA['plates'][name]['step'])).Solids[0]
    b, leg, h, o = sh.BoundBox, DATA['corner_leg_mm'], DATA['slab_heights_mm'], 5.0
    let_go = DATA['plates'][name]['corners_let_go']
    lo, hi = b.YMin - 1.0, b.YMax + 1.0
    slab = lambda k: (lo if k == 0 else b.YMin + h[k], hi if k == len(h) - 2 else b.YMin + h[k + 1])
    def prism(corner, y0, y1):                        # triangle with its right angle at the corner, a little larger than the plate
        x, sx = (b.XMin, 1.0) if 'left' in corner else (b.XMax, -1.0)
        z, sz = (b.ZMin, 1.0) if 'bottom' in corner else (b.ZMax, -1.0)
        p = [Vector(x - sx * o, y0, z - sz * o), Vector(x + sx * (leg + o), y0, z - sz * o), Vector(x - sx * o, y0, z + sz * (leg + o))]
        return Part.Face(Part.makePolygon(p + p[:1])).extrude(Vector(0, y1 - y0, 0))
    pieces = []
    if let_go:
        pieces += sh.cut([prism(c, lo, hi) for c in CORNERS]).Solids
        for c in CORNERS:
            for k in range(len(h) - 1):
                pieces += sh.common(prism(c, *slab(k))).Solids
    else:
        for k in range(len(h) - 1):
            y0, y1 = slab(k)
            pieces += sh.common(Part.makeBox(b.XLength + 2 * o, y1 - y0, b.ZLength + 2 * o, Vector(b.XMin - o, y0, b.ZMin - o))).Solids
    body = SplitAPI.booleanFragments(pieces, 'CompSolid', 0.0)
    kinds = []
    for s in body.Solids:
        g = s.CenterOfMass
        k = max(i for i in range(len(h) - 1) if g.y > b.YMin + h[i])
        x, z = min(g.x - b.XMin, b.XMax - g.x), min(g.z - b.ZMin, b.ZMax - g.z)
        if not let_go:
            kinds.append(('plate', k))
        elif x + z < leg and s.BoundBox.XLength < leg + 1.0:
            kinds.append((('top ' if g.z > b.Center.z else 'bottom ') + ('left' if g.x < b.Center.x else 'right'), k))
        else:
            kinds.append(('middle', 0))
    if abs(sum(s.Volume for s in body.Solids) - sh.Volume) > 1e-3 * sh.Volume:
        raise RuntimeError('%s: the cut pieces do not add up to the plate' % name)
    return body, kinds, b


def sort_faces(shape, kinds, bed):
    """names of the outside faces: on the bed under the middle, on the bed under the corners, and all the others"""
    solids_of = {}
    for i, s in enumerate(shape.Solids):
        for f in s.Faces:
            solids_of.setdefault(f.hashCode(), []).append((i, f))
    held, loose, air = [], [], []
    for i, f in enumerate(shape.Faces):
        own = [k for k, g in solids_of.get(f.hashCode(), []) if g.isSame(f)]
        if len(own) != 1:
            continue                                  # a cut between two pieces, inside the plate
        fb = f.BoundBox
        if abs(fb.YMin - bed) < 1e-4 and abs(fb.YMax - bed) < 1e-4:
            (held if kinds[own[0]][0] in ('middle', 'plate') else loose).append('Face%d' % (i + 1))
        else:
            air.append('Face%d' % (i + 1))
    return held, loose, air


# ------------------------------------------------------------------ FEM objects
def material(doc, an, name, alpha, E, refs=None):
    m = ObjectsFem.makeMaterialSolid(doc, name)
    p, mat = DATA['pla'], m.Material
    mat['Name'] = name
    mat['YoungsModulus'] = '%g MPa' % E
    mat['PoissonRatio'] = '%g' % p['nu']
    mat['Density'] = '%g kg/m^3' % p['density_kg_m3']
    mat['ThermalConductivity'] = '%g W/m/K' % p['conductivity_W_mK']
    mat['SpecificHeat'] = '%g J/kg/K' % p['specific_heat_J_kgK']
    mat['ThermalExpansionCoefficient'] = '%.6g mm/mm/K' % (alpha * 1e-6)
    m.Material = mat
    if refs:
        m.References = refs
    an.addObject(m)
    return m


def heat_film(doc, an, name, refs, temp_C, film):
    c = ObjectsFem.makeConstraintHeatflux(doc, name)
    c.References = refs
    c.ConstraintType = 'Convection'
    c.AmbientTemp = '%g K' % (temp_C + 273.15)
    c.FilmCoef = '%g W/m^2/K' % film
    an.addObject(c)
    return c


def point_support(doc, an, name, obj, vertex, axes):
    d = ObjectsFem.makeConstraintDisplacement(doc, name)
    d.References = [(obj, vertex)]
    for ax in 'xyz':
        if ax in axes:
            setattr(d, ax + 'Free', False); setattr(d, ax + 'Displacement', 0.0)
    an.addObject(d)
    return d


def solver(doc, an, name):
    s = ObjectsFem.makeSolverCalculiXCcxTools(doc, name)
    s.AnalysisType = 'thermomech'
    s.ThermoMechSteadyState = True
    s.ThermoMechType = 'uncoupled'                    # temperatures first, then the shape: same result here, far less memory
    for prop, val in (('TimeInitialIncrement', 1.0), ('TimePeriod', 1.0), ('TimeInitialStep', 1.0), ('TimeEnd', 1.0)):
        if hasattr(s, prop):
            setattr(s, prop, val)                     # steady state: one step is enough (names differ between FreeCAD versions)
    if hasattr(s, 'MatrixSolverType'):
        s.MatrixSolverType = 'default'
    an.addObject(s)
    return s


def build(doc, plate, obj, kinds, faces, box, state):
    d, tag = DATA['states'][state], '%s_%s' % (plate, state)
    held, loose, air = faces
    an = ObjectsFem.makeAnalysis(doc, tag)
    set_C = DATA['set_temp_C']
    room = DATA['room_C'] if ROOM_TEMP is None else ROOM_TEMP
    bed = DATA['bed_C'] if BED_TEMP is None else BED_TEMP
    corners = [i for i, q in enumerate(kinds) if q[0] in CORNERS]
    h = DATA['slab_heights_mm']
    alphas = d['alpha_corner_1e-6'] if corners else d['alpha_plate_1e-6']
    zone = 'corners' if corners else 'plate'
    if corners:                                       # no reference shape: it takes every element that is not in a corner slab
        material(doc, an, 'PLA_middle_' + tag, d['alpha_middle_1e-6'], d['E_MPa'])
    for k, a in enumerate(alphas):
        ids = tuple('Solid%d' % (i + 1) for i, q in enumerate(kinds) if q[0] != 'middle' and q[1] == k)
        a = alphas[0] + SHRINK_SCALE * (a - alphas[0])
        material(doc, an, 'PLA_%s_%gto%gmm_%s' % (zone, h[k], h[k + 1], tag), a, d['E_MPa'], None if k == 0 and not corners else [(obj, ids)])
    t0 = ObjectsFem.makeConstraintInitialTemperature(doc, 'SetTemperature_' + tag)
    setattr(t0, 'InitialTemperature' if hasattr(t0, 'InitialTemperature') else 'initialTemperature', '%g K' % (set_C + 273.15))
    an.addObject(t0)
    if state == 'Bed65':
        f = DATA['films_W_m2K']
        fix = ObjectsFem.makeConstraintFixed(doc, 'HeldByBed_' + tag)
        fix.References = [(obj, tuple(held))]; an.addObject(fix)
        heat_film(doc, an, 'HeatFromBed_' + tag, [(obj, tuple(held))], bed, f['bed'])
        if loose:
            heat_film(doc, an, 'HeatThroughGap_' + tag, [(obj, tuple(loose))], bed, f['under_loose_corners'])
        heat_film(doc, an, 'RoomAir_' + tag, [(obj, tuple(air))], room, f['air'])
    else:
        t = ObjectsFem.makeConstraintTemperature(doc, 'Room_' + tag)
        t.References = [(obj, tuple(held + loose))]
        t.Temperature = '%g K' % (room + 273.15); an.addObject(t)
        # three points of the front face's outline hold the plate in space without bending it
        leg = DATA['corner_leg_mm'] if corners else 0.0
        def vertex(x, z):
            v = min(range(len(obj.Shape.Vertexes)), key=lambda i: (obj.Shape.Vertexes[i].Point - Vector(x, box.YMin, z)).Length)
            return 'Vertex%d' % (v + 1)
        point_support(doc, an, 'Point_xyz_' + tag, obj, vertex(box.XMin + leg, box.ZMin), 'xyz')
        point_support(doc, an, 'Point_yz_' + tag, obj, vertex(box.XMax - leg, box.ZMin), 'yz')
        point_support(doc, an, 'Point_y_' + tag, obj, vertex(box.XMin + leg, box.ZMax), 'y')
    m = ObjectsFem.makeMeshGmsh(doc, 'Mesh_' + tag)
    m.Shape = obj; m.ElementOrder = '2nd'
    if hasattr(m, 'SecondOrderLinear'):
        m.SecondOrderLinear = True                    # straight mid-side nodes: curved ones can stop CalculiX at small rounds
    if hasattr(m, 'MeshSizeFromCurvature'):
        m.MeshSizeFromCurvature = 0                   # small rounds do not matter for the warp
    m.OptimizeNetgen = True                           # removes needle-thin elements, which can stop CalculiX
    m.CharacteristicLengthMax = '%g mm' % MESH_MAX; m.CharacteristicLengthMin = '0.3 mm'
    an.addObject(m)
    if corners:
        r = ObjectsFem.makeMeshRegion(doc, m, MESH_CORNER, 'FinerCorners_' + tag)
        r.References = [(obj, tuple('Solid%d' % (i + 1) for i in corners))]
    if OLD_FREECAD:                                   # 1.0 makes mesh groups only for objects like these (see tag_groups)
        for mat in [o for o in an.Group if o.Name.startswith('PLA_')]:
            g = ObjectsFem.makeMeshGroup(doc, m, False, mat.Name + '_elements')
            g.References = mat.References or [(obj, tuple('Solid%d' % (i + 1) for i, q in enumerate(kinds) if q[0] == 'middle' or (q[0] == 'plate' and q[1] == 0)))]
    s = solver(doc, an, 'CalculiX_' + tag)
    return dict(analysis=an, mesh=m, solver=s, obj=obj, plate=plate, state=state, box=box, kinds=kinds)


# ------------------------------------------------------------------ mesh
def tag_groups(analysis):
    """Give FreeCAD's CalculiX writer mesh groups to read each material's elements and each support's nodes from. Newer
    FreeCAD (1.1 and later) makes a mesh group for every solid and face; the groups '<material>_elements' and
    '<constraint>_nodes' are built from those. FreeCAD 1.0 has no such groups, so there it searches the nodes itself."""
    from femtools.femutils import is_of_type
    meshes = [o for o in analysis.Group if o.isDerivedFrom('Fem::FemMeshObject')]
    if not meshes or not meshes[0].FemMesh.VolumeCount:
        return ''
    fm = meshes[0].FemMesh
    subs = lambda o: [s for _, names in o.References for s in names]
    mats = [o for o in analysis.Group if is_of_type(o, 'Fem::MaterialCommon')]
    groups = {fm.getGroupName(g): g for g in fm.Groups}
    if any(s not in groups for m in mats for s in subs(m)):
        return ''
    for g, n in [(g, fm.getGroupName(g)) for g in fm.Groups]:
        if n.endswith('_elements') or n.endswith('_nodes'):
            fm.removeGroup(g)
    groups = {fm.getGroupName(g): g for g in fm.Groups}
    plan, taken = [], set()
    for m in mats:
        if m.References:
            els = [e for s in subs(m) for e in fm.getGroupElements(groups[s])]
            taken.update(els); plan.append((m, els))
    rest = [e for e in fm.Volumes if e not in taken]
    for m, els in plan + [(m, rest) for m in mats if not m.References]:
        g = fm.addGroup(m.Name + '_elements', 'Volume'); fm.addGroupElements(g, sorted(els))
    for o in analysis.Group:
        if o in mats or o in meshes or not getattr(o, 'References', None) or any(s not in groups for s in subs(o)):
            continue
        nodes = set()
        for s in subs(o):
            for e in fm.getGroupElements(groups[s]):
                nodes.update(fm.getElementNodes(e))
        g = fm.addGroup(o.Name + '_nodes', 'Node'); fm.addGroupElements(g, sorted(nodes))
    return 'tagged'


def install_fast_lookup():
    """Let FreeCAD take a picked face, edge, vertex or solid's nodes from the group Gmsh made for it, when the reference
    belongs to the shape that mesh was made from; otherwise it searches as before. Same nodes, seconds instead of minutes.
    Stays on until FreeCAD is restarted."""
    from femmesh import meshtools
    if getattr(meshtools, '_wallmount_fast_lookup', False):
        return
    original = meshtools.get_femnodes_by_refshape

    def fast(femmesh, ref):
        obj, names, groups = ref[0], tuple(ref[1]) if not isinstance(ref[1], str) else (ref[1],), None
        for m in obj.Document.Objects:
            if m.isDerivedFrom('Fem::FemMeshObject') and getattr(m, 'Shape', None) == obj:
                f = m.FemMesh
                if (f.NodeCount, f.VolumeCount, f.GroupCount) == (femmesh.NodeCount, femmesh.VolumeCount, femmesh.GroupCount):
                    groups = {femmesh.getGroupName(g): g for g in femmesh.Groups}
                    break
        if groups is None or any(n not in groups for n in names):
            return original(femmesh, ref)
        nodes = []
        for n in names:
            g = groups[n]
            if femmesh.getGroupElementType(g) == 'Node':
                nodes += list(femmesh.getGroupElements(g))
            else:
                s = set()
                for e in femmesh.getGroupElements(g):
                    s.update(femmesh.getElementNodes(e))
                nodes += sorted(s)
        return nodes

    meshtools.get_femnodes_by_refshape = fast
    meshtools._wallmount_fast_lookup = True


def mesh_now(item):
    from femmesh.gmshtools import GmshTools
    t0 = time.time()
    err = GmshTools(item['mesh']).create_mesh()
    if err:
        FreeCAD.Console.PrintWarning('Gmsh: %s\n' % err)
    fm = item['mesh'].FemMesh
    tag_groups(item['analysis'])
    log('%s: mesh with %d nodes and %d elements (%.0f s)' % (item['analysis'].Name, fm.NodeCount, fm.VolumeCount, time.time() - t0))


# ------------------------------------------------------------------ solve and read the lift
def resting_plane(x, z, y):
    """The flat table the plate comes to rest on: the highest plane under the plate's centre that no point lies below; it
    touches three points around the centre. Returns a, b, c of y = a x + b z + c."""
    import numpy as np
    cx, cz = 0.5 * (x.min() + x.max()) + 0.31, 0.5 * (z.min() + z.max()) + 0.17       # just off the centre, so no diagonal runs through it
    P = np.column_stack([x - cx, z - cz, np.ones_like(x)])
    far = lambda vx, vz: int(np.argmax(P[:, 0] * vx + P[:, 1] * vz))
    tri = [far(-1, -1), far(1, -1), far(1, 1)]
    if np.linalg.solve(P[tri].T, np.array([0.0, 0.0, 1.0])).min() < 0:
        tri = [far(-1, -1), far(-1, 1), far(1, 1)]
    for _ in range(2000):
        abc = np.linalg.solve(P[tri], y[tri])
        gap = y - P @ abc
        n = int(np.argmin(gap))
        if gap[n] > -1e-7:
            return abc[0], abc[1], abc[2] - abc[0] * cx - abc[1] * cz
        # swap the lowest point in, for the corner of the triangle that keeps the centre inside
        inside = np.linalg.solve(P[tri].T, np.array([0.0, 0.0, 1.0]))
        new = np.linalg.solve(P[tri].T, P[n])
        ratio = np.where(new > 1e-12, inside / np.where(new > 1e-12, new, 1.0), np.inf)
        tri[int(np.argmin(ratio))] = n
    raise RuntimeError('the plate could not be laid on the table')


def read_result(item):
    """node numbers, positions, displacement (cooled plate: as it lies on the table), temperature and von Mises stress"""
    import numpy as np
    r = [o for o in item['analysis'].Group if o.isDerivedFrom('Fem::FemResultObject')][-1]
    ids = np.array(r.NodeNumbers)
    nodes = item['mesh'].FemMesh.Nodes
    X = np.array([tuple(nodes[n]) for n in r.NodeNumbers])
    U = np.array([tuple(v) for v in r.DisplacementVectors])
    T = np.array(r.Temperature) - 273.15 if len(r.Temperature) == len(ids) else np.full(len(ids), np.nan)
    front = np.abs(X[:, 1] - item['box'].YMin) < 1e-6
    if item['state'] == 'Cooled30':
        a, b, c = resting_plane(X[front, 0], X[front, 2], U[front, 1])
        cx, cz = item['box'].Center.x, item['box'].Center.z
        U = U.copy()
        dy = X[:, 1] - item['box'].YMin
        U[:, 1] -= a * X[:, 0] + b * X[:, 2] + c      # lay the plate on the table (a very small rotation)
        U[:, 0] += a * dy; U[:, 2] += b * dy
        U[:, 0] -= U[front, 0].mean(); U[:, 2] -= U[front, 2].mean()
    return ids, X, U, T, np.array(r.vonMises), front


def lifts(item, X, U, front):
    """height of the front face above the bed or table: the four corners, and the highest point in the middle 60 mm of each side"""
    import numpy as np
    b, out = item['box'], {}
    x, z, w = X[front, 0], X[front, 2], U[front, 1]
    for c in CORNERS:
        cx, cz = b.XMin if 'left' in c else b.XMax, b.ZMin if 'bottom' in c else b.ZMax
        out[c] = float(w[np.argmin((x - cx) ** 2 + (z - cz) ** 2)])
    for s, on, along, mid in (('top', np.abs(z - b.ZMax) < 1e-6, x, b.Center.x), ('bottom', np.abs(z - b.ZMin) < 1e-6, x, b.Center.x),
                              ('left', np.abs(x - b.XMin) < 1e-6, z, b.Center.z), ('right', np.abs(x - b.XMax) < 1e-6, z, b.Center.z)):
        out[s] = float(w[on & (np.abs(along - mid) <= 30.0)].max())
    return out


def write_vtu(path, item, ids, X, U, T, vm):
    """the whole result as one compressed .vtu file for ParaView"""
    import numpy as np, base64, zlib, struct
    fm = item['mesh'].FemMesh
    pos = {n: k for k, n in enumerate(ids)}
    con = np.array([[pos[n] for n in fm.getElementNodes(e)] for e in fm.Volumes], dtype=np.int32)
    v = np.einsum('ij,ij->i', np.cross(X[con[:, 1]] - X[con[:, 0]], X[con[:, 2]] - X[con[:, 0]]), X[con[:, 3]] - X[con[:, 0]])
    flip = v < 0                                      # ParaView wants every tetrahedron the same way round
    con[flip] = con[flip][:, [0, 2, 1, 3, 6, 5, 4, 7, 9, 8]]
    piece = np.zeros(len(con), dtype=np.int32)        # 0 = middle, 1.. = slab counted from the bed
    groups = {fm.getGroupName(g): g for g in fm.Groups}
    where = {e: k for k, e in enumerate(fm.Volumes)}
    for i, q in enumerate(item['kinds']):
        if q[0] != 'middle' and 'Solid%d' % (i + 1) in groups:
            for e in fm.getGroupElements(groups['Solid%d' % (i + 1)]):
                piece[where[e]] = q[1] + 1
    def arr(a, name, comps=1):
        kind = {'f': 'Float32', 'i': 'Int32', 'u': 'UInt8'}[a.dtype.kind]
        raw = a.tobytes(); n = 1 << 15; parts = [zlib.compress(raw[i:i + n], 6) for i in range(0, len(raw), n)] or [zlib.compress(b'')]
        head = struct.pack('<%dI' % (3 + len(parts)), len(parts), n, len(raw) % n, *[len(p) for p in parts])
        return '<DataArray type="%s" Name="%s" NumberOfComponents="%d" format="binary">%s%s</DataArray>\n' % (
            kind, name, comps, base64.b64encode(head).decode(), base64.b64encode(b''.join(parts)).decode())
    f4 = lambda a: np.ascontiguousarray(a, dtype='<f4')
    with open(path, 'w') as f:
        f.write('<?xml version="1.0"?>\n<VTKFile type="UnstructuredGrid" version="0.1" byte_order="LittleEndian" compressor="vtkZLibDataCompressor">\n'
                '<UnstructuredGrid><Piece NumberOfPoints="%d" NumberOfCells="%d">\n<PointData Scalars="Lift_mm" Vectors="Displacement_mm">\n' % (len(X), len(con)))
        f.write(arr(f4(U[:, 1]), 'Lift_mm') + arr(f4(U), 'Displacement_mm', 3) + arr(f4(T), 'Temperature_C') + arr(f4(vm), 'vonMises_MPa'))
        f.write('</PointData>\n<CellData Scalars="Piece">\n' + arr(np.ascontiguousarray(piece, dtype='<i4'), 'Piece') + '</CellData>\n<Points>\n' + arr(f4(X), 'Points', 3))
        f.write('</Points>\n<Cells>\n' + arr(np.ascontiguousarray(con.ravel(), dtype='<i4'), 'connectivity')
                + arr(np.ascontiguousarray(np.arange(1, len(con) + 1) * 10, dtype='<i4'), 'offsets')
                + arr(np.full(len(con), 24, dtype=np.uint8), 'types') + '</Cells>\n</Piece></UnstructuredGrid>\n</VTKFile>\n')


def run(item):
    from femtools import ccxtools
    t0 = time.time(); name = item['analysis'].Name
    if not item['mesh'].FemMesh.VolumeCount:
        mesh_now(item)
    fea = ccxtools.FemToolsCcx(item['analysis'], item['solver'])
    fea.update_objects()
    if WORK_DIR:
        wd = os.path.join(WORK_DIR, name); os.makedirs(wd, exist_ok=True); fea.setup_working_dir(wd)
    else:
        fea.setup_working_dir()
    fea.setup_ccx()
    msg = fea.check_prerequisites()
    if msg:
        raise RuntimeError('CalculiX prerequisites: ' + msg)
    fea.write_inp_file(); log('%s: input file written (%.0f s)' % (name, time.time() - t0))
    fea.ccx_run(); log('%s: CalculiX finished (%.0f s)' % (name, time.time() - t0))
    fea.load_results()
    if not [o for o in item['analysis'].Group if o.isDerivedFrom('Fem::FemResultObject') and o.NodeNumbers]:
        raise RuntimeError('no CalculiX result for %s: see the CalculiX output above' % name)
    ids, X, U, T, vm, front = read_result(item)
    out = lifts(item, X, U, front)
    ref = DATA['plates'][item['plate']]['reference'][item['state']]
    log('%s: lift in mm, FreeCAD / layer-by-layer model: %s' % (name, ', '.join('%s %.2f / %.2f' % (k, out[k], ref[k]) for k in CORNERS + SIDES)))
    log('%s: temperature %.1f to %.1f C, %d nodes, %.0f s' % (name, T.min(), T.max(), len(ids), time.time() - t0))
    if VTU_DIR:
        os.makedirs(VTU_DIR, exist_ok=True)
        write_vtu(os.path.join(VTU_DIR, name + '.vtu'), item, ids, X, U, T, vm)
    out.update(plate=item['plate'], state=item['state'], nodes=len(ids), seconds=time.time() - t0, T_min=float(T.min()), T_max=float(T.max()))
    item['result'] = (ids, X, U, T, vm, front)
    return out


def main():
    doc = FreeCAD.newDocument('WallMount_Warp_FEM')
    items = []
    for plate in PLATES:
        shape, kinds, box = cut_plate(plate)
        obj = doc.addObject('Part::Feature', plate); obj.Shape = shape
        faces = sort_faces(obj.Shape, kinds, box.YMin)
        for state in STATES:
            items.append(build(doc, plate, obj, kinds, faces, box, state))
    doc.recompute()
    log('WallMount_Warp_FEM: %d analyses built (%s)' % (len(items), ', '.join(PLATES)))
    if MESH_NOW or RUN:
        for it in items:
            mesh_now(it)
    results = [run(it) for it in items] if RUN else []
    if RESULTS_CSV and results:
        with open(RESULTS_CSV, 'w') as f:
            f.write('plate,state,place,freecad_mm,layer_model_mm,nodes,seconds\n')
            for r in results:
                ref = DATA['plates'][r['plate']]['reference'][r['state']]
                for k in CORNERS + SIDES:
                    f.write('%s,%s,%s,%.3f,%.3f,%d,%.0f\n' % (r['plate'], r['state'], k, r[k], ref[k], r['nodes'], r['seconds']))
    if SAVE_AS:
        doc.saveAs(SAVE_AS)
    return doc, items, results


def retag_open_document():
    for an in [o for o in FreeCAD.ActiveDocument.Objects if o.isDerivedFrom('Fem::FemAnalysis')]:
        log('%s: mesh groups: %s' % (an.Name, tag_groups(an) or 'none (mesh it first)'))


if __name__ in ('__main__', 'WallMount_Warp_FEM'):
    if FAST_LOOKUP:
        install_fast_lookup()
    retag_open_document() if RETAG_OPEN_DOCUMENT else main()
