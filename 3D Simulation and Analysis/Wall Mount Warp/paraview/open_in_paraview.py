"""open_in_paraview.py - shows one mount in ParaView: warped, coloured by lift, FreeCAD next to the layer-by-layer model.

ParaView window: View > Python Shell, press Run Script, pick this file. Or in a terminal, from this folder:
paraview --script=open_in_paraview.py
Change the settings below and run it again for another mount. Written and tested with ParaView 6.2.
"""
PLATE = 'Thermometer_Original'      # 'Thermometer_Original', 'Thermometer_Modified', 'VOC_Original', 'VOC_Modified',
                                    # 'Hygrometer_Original', 'Hygrometer_Modified'
STATES = ['Bed65', 'Cooled30']      # on the 65 C bed; cooled to 30 C and lying on a flat table
MODELS = ['FreeCAD', 'layers']      # FreeCAD's result; the layer-by-layer model's
SCALE = 15                          # the warp is drawn this many times larger; 1 = real size
FOLDER = ''                         # folder with the .vtu files; empty: the folder this script is in
PICTURE = ''                        # optional: save the view as this .png

import os
from paraview.simple import *
paraview.simple._DisableFirstRenderCameraReset()

try:
    here = FOLDER or os.path.dirname(os.path.abspath(__file__))
except NameError:
    here = os.getcwd()
if not os.path.isfile(os.path.join(here, '%s_%s.vtu' % (PLATE, STATES[0]))):
    raise RuntimeError("The .vtu files were not found in '%s': put the folder they are in into FOLDER at the top of this script, "
                       "e.g. FOLDER = r'C:\\...\\Wall Mount Warp\\paraview'" % here)

TITLE = {'Bed65': 'on the 65 C bed', 'Cooled30': 'cooled to 30 C'}
COLOURS = ['#d5d1c8', '#f0cf86', '#ee9c47', '#d85a32', '#a0222d', '#560e2e']           # 0 to 1.2 mm, the same as in the GLB files
points = []
for i, c in enumerate(COLOURS):
    points += [1.2 * i / 5, int(c[1:3], 16) / 255.0, int(c[3:5], 16) / 255.0, int(c[5:7], 16) / 255.0]

layout = CreateLayout('Warp of ' + PLATE.replace('_', ' '))
views = []
for state in STATES:
    reader = XMLUnstructuredGridReader(registrationName='%s_%s.vtu' % (PLATE, state), FileName=[os.path.join(here, '%s_%s.vtu' % (PLATE, state))])
    for model in MODELS:
        tail = '' if model == 'FreeCAD' else 'layers_'
        view = CreateView('RenderView')
        view.ViewSize = [800, 560]; view.OrientationAxesVisibility = 0; view.UseColorPaletteForBackground = 0
        view.BackgroundColorMode = 'Single Color'; view.Background = [1.0, 1.0, 1.0]
        views.append(view)
        warp = WarpByVector(registrationName='%s %s, warp x %g' % (state, model, SCALE), Input=reader)
        warp.Vectors = ['POINTS', 'Displacement_%smm' % tail]
        warp.ScaleFactor = SCALE
        shown = Show(warp, view, 'UnstructuredGridRepresentation')
        shown.Representation = 'Surface'
        field = 'Lift_%smm' % tail
        ColorBy(shown, ('POINTS', field))
        lut = GetColorTransferFunction(field)
        lut.ColorSpace = 'RGB'; lut.RGBPoints = points; lut.UseAboveRangeColor = 0; lut.UseBelowRangeColor = 0; lut.AutomaticRescaleRangeMode = 'Never'
        x0, x1, y0, y1, z0, z1 = reader.GetDataInformation().GetBounds()
        bed = Plane(registrationName='Bed or table')                                     # the flat face the plate should lie on
        bed.Origin = [x0 - 15, y0 - 0.15, z0 - 15]; bed.Point1 = [x1 + 15, y0 - 0.15, z0 - 15]; bed.Point2 = [x0 - 15, y0 - 0.15, z1 + 15]
        b = Show(bed, view); b.ColorArrayName = ['POINTS', '']; b.DiffuseColor = b.AmbientColor = [0.2, 0.23, 0.26]
        text = Text(registrationName='Label'); text.Text = '%s, %s' % ('FreeCAD' if model == 'FreeCAD' else 'Layer by layer', TITLE[state])
        t = Show(text, view); t.Color = [0.1, 0.1, 0.1]; t.FontSize = 16; t.WindowLocation = 'Upper Center'
        bar = GetScalarBar(lut, view); bar.Title = 'Lift, mm'; bar.ComponentTitle = ''; bar.TitleColor = bar.LabelColor = [0.1, 0.1, 0.1]
        bar.TitleFontSize = 14; bar.LabelFontSize = 13; bar.ScalarBarLength = 0.33; bar.WindowLocation = 'Any Location'; bar.Position = [0.88, 0.58]; bar.UseCustomLabels = 1
        bar.CustomLabels = [0.2, 0.4, 0.6, 0.8, 1.0]; bar.LabelFormat = bar.RangeLabelFormat = '{:.1f}' if GetParaViewVersion() >= (6, 1) else '%-#6.1f'
        shown.SetScalarBarVisibility(view, True)
        # you look at the back of the plate as it lies on the bed, its bottom edge towards you
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        view.CameraFocalPoint = [cx, y0 + 4, cz - 4]; view.CameraPosition = [cx + 185, y0 + 368, cz - 358]; view.CameraViewUp = [0, 1, 0]; view.CameraViewAngle = 26

if len(views) == 4:
    layout.SplitHorizontal(0, 0.5); layout.SplitVertical(1, 0.5); layout.SplitVertical(2, 0.5)
    for v, cell in zip(views, (3, 5, 4, 6)):
        AssignViewToLayout(view=v, layout=layout, hint=cell)
else:
    for k, v in enumerate(views):
        AssignViewToLayout(view=v, layout=layout, hint=k)
for k, v in enumerate(views[1:]):
    AddCameraLink(views[0], v, 'same view %d' % (k + 1))                                 # turn one, all turn
RenderAllViews()
if PICTURE:
    SaveScreenshot(PICTURE, layout, ImageResolution=[1600, 1120])
