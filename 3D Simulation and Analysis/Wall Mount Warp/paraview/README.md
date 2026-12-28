# ParaView files: warp of the wall mounts

One `.vtu` file per plate and analysis: `Thermometer`, `VOC` and `Hygrometer`, each `Original` and `Modified`, on the 65 °C bed (`Bed65`) and cooled to 30 °C on a flat table (`Cooled30`). Every file holds FreeCAD's result and the layer-by-layer model's, on the same mesh. What the two are is in [the report](../README.md).

## The quick way

In ParaView: View > Python Shell, press **Run Script** and pick `open_in_paraview.py`. It opens the original thermometer mount in four linked views: FreeCAD left, the layer-by-layer model right, on the bed at the top, cooled at the bottom, warp drawn 15 times larger. For another plate change `PLATE` at the top of the script and run it again. If it can't find the files, put this folder's path into `FOLDER`.

## By hand

1. File > Open, pick a `.vtu`, Apply.
2. Filters > Alphabetical > Warp By Vector. Vectors `Displacement_mm` (FreeCAD) or `Displacement_layers_mm` (layer-by-layer model), scale factor 15, Apply. Scale factor 1 is the real size.
3. Colour by `Lift_mm` or `Lift_layers_mm`.

y points up from the bed: y = −7 is the front face, which lies on the bed, y = 0 is the back. z runs up the wall.

## What is in the files

| Field | What it is |
|---|---|
| `Lift_mm`, `Displacement_mm` | FreeCAD: height gained, and the whole movement as a vector |
| `Lift_layers_mm`, `Displacement_layers_mm` | the same from the layer-by-layer model. These are the numbers of the report and of the GLB models |
| `Temperature_C` | FreeCAD's temperature |
| `vonMises_MPa` | FreeCAD's stress. Don't read it as the stress in your print: the shrinkage goes in as four slabs, so it jumps where they meet |
| `Piece` (on the cells) | 0 = middle, 1 to 4 = the slabs counted from the bed (see [`../freecad/LOAD_SHEET.md`](../freecad/LOAD_SHEET.md)) |

The files were made with the macro in [`../freecad`](../freecad) and `../scripts/add_layer_model.py`.
