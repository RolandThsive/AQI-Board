"""add_layer_model.py - puts the layer-by-layer model's lift and displacement next to FreeCAD's in the ParaView files

  python3 add_layer_model.py <folder with FreeCAD's .vtu files> <folder with warp_layers.py's .npz files> <output folder>

Every .vtu written by WallMount_Warp_FEM.FCMacro (<plate>_<state>.vtu) gets two more point fields: Lift_layers_mm and
Displacement_layers_mm, the layer-by-layer model at the same points. FreeCAD's own fields keep their names. Coordinates are rounded to 1/1024 mm and
the results to 1/16384 mm or finer, which halves the files. Needs numpy, scipy and vtk.
"""
import sys, os, glob
import numpy as np, vtk
from vtk.util.numpy_support import vtk_to_numpy as n2, numpy_to_vtk
from make_glb import Warp
src, npz, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
step = lambda a, q: (np.round(np.asarray(a, float) * q) / q).astype(np.float32)
for f in sorted(glob.glob(os.path.join(src, '*.vtu'))):
    name = os.path.splitext(os.path.basename(f))[0]; plate, state = name.rsplit('_', 1); r = vtk.vtkXMLUnstructuredGridReader(); r.SetFileName(f); r.Update(); g = r.GetOutput()
    X = n2(g.GetPoints().GetData()).astype(float); pd = g.GetPointData(); w = Warp(os.path.join(npz, plate + '.npz'), 'cold' if state == 'Cooled30' else 'hot'); x0, z0 = X[:, 0].min(), X[:, 2].min()
    q = w.at(X[:, 0] - x0, X[:, 2] - z0); h = X[:, 1] - X[:, 1].min(); D = np.c_[q[:, 0] + h * q[:, 3], q[:, 2], q[:, 1] + h * q[:, 4]]
    if state == 'Cooled30': front = h < 1e-3; D[:, [0, 2]] -= D[front][:, [0, 2]].mean(0)                # cooled: shrinks towards its middle, as in FreeCAD's fields
    o = vtk.vtkUnstructuredGrid(); p = vtk.vtkPoints(); p.SetData(numpy_to_vtk(step(X, 1024), deep=1)); o.SetPoints(p); o.SetCells(vtk.VTK_QUADRATIC_TETRA, g.GetCells())
    old = {k: n2(pd.GetArray(k)) for k in ('Lift_mm', 'Displacement_mm', 'Temperature_C', 'vonMises_MPa')}
    for k, a, s in (('Lift_mm', old['Lift_mm'], 16384), ('Displacement_mm', old['Displacement_mm'], 16384), ('Lift_layers_mm', D[:, 1], 16384), ('Displacement_layers_mm', D, 16384), ('Temperature_C', old['Temperature_C'], 64), ('vonMises_MPa', old['vonMises_MPa'], 256)):
        v = numpy_to_vtk(step(a, s), deep=1); v.SetName(k); o.GetPointData().AddArray(v)
    o.GetPointData().SetActiveScalars('Lift_mm'); o.GetPointData().SetActiveVectors('Displacement_mm')
    c = numpy_to_vtk(n2(g.GetCellData().GetArray('Piece')).astype(np.uint8), deep=1); c.SetName('Piece'); o.GetCellData().AddArray(c)
    W = vtk.vtkXMLUnstructuredGridWriter(); W.SetFileName(os.path.join(out, name + '.vtu')); W.SetInputData(o); W.SetDataModeToAppended(); W.EncodeAppendedDataOff(); W.SetCompressorTypeToZLib(); W.SetCompressionLevel(9); W.SetHeaderTypeToUInt32(); W.Write()
    c4 = lambda a: [round(float(a[int(np.argmin(np.where(h < 1e-3, (X[:, 0] - x0 - x)**2 + (X[:, 2] - z0 - z)**2, 1e9)))]), 2) for x, z in ((0, 180), (180, 180), (0, 0), (180, 0))]
    print('%-28s %.1f -> %.1f MB, %d points | corners (top left, top right, bottom left, bottom right): FreeCAD %s, layers %s' % (name, os.path.getsize(f) / 1e6, os.path.getsize(os.path.join(out, name + '.vtu')) / 1e6, len(X), c4(old['Lift_mm']), c4(D[:, 1])), flush=True)
