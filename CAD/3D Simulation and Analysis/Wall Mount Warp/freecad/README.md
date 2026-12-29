# FreeCAD FEM set-up: warp of the wall mounts

This folder sets up the two warp analyses of [the report](../README.md) in FreeCAD FEM with CalculiX, for all six plates: thermometer, VOC and hygrometer mount, each original and modified.

| File | What it is |
|---|---|
| `WallMount_Warp_FEM.FCMacro` | FreeCAD macro: loads the plates, cuts them, applies the bed, the air, the shrinkage and the supports, meshes and (optionally) solves. |
| `LOAD_SHEET.md` | Every material, support and temperature, to check the macro or to set an analysis up by hand. |
| `load_sheet.csv` | The stiffness and the expansion coefficient of every piece as a table. |
| `load_sheet.json` | The same data for scripts; the macro carries a copy of it, so it needs nothing but the STEP files. |
| `freecad_check.csv` | The macro's lifts for every plate next to the layer-by-layer model's (the table below). |

| Analysis | What it is |
|---|---|
| `Bed65` | The print has just finished and lies on the 65 °C bed. On the originals the four corners have let go over 85 mm along each side; the modified plates are held everywhere. |
| `Cooled30` | Bed and plate have cooled to 30 °C and the plate has come off. It lies free on a flat table. |

## Quick start (FreeCAD window)

1. Keep this folder as it is: the macro finds the plates in [`Step Files`](../Step%20Files), looking up to three folders above itself. Elsewhere, set `STEPS_DIR` at the top of the macro to that folder.
2. Use FreeCAD 1.0 or newer; Gmsh and CalculiX come with the FreeCAD installers.
3. Open the macro (Macro > Macros..., pick `WallMount_Warp_FEM.FCMacro`, Edit), set `PLATES` and `STATES` at the top, then Execute.
4. The model tree gets one analysis per plate and state, already meshed. For each: double-click its CalculiX solver, press **Write .inp file**, then **Run CalculiX**, close, and double-click the result. Show the displacement and pull the slider to draw the warp larger.
5. Or set `RUN = True`: the macro then solves every analysis itself and prints the lift of every corner and side, FreeCAD next to the layer-by-layer model, in the Report view (View > Panels > Report view). With a folder in `VTU_DIR` it also writes one ParaView file per analysis.

Headless: `freecadcmd WallMount_Warp_FEM.FCMacro` with `RUN = True` (and `SAVE_AS`, `RESULTS_CSV`, `VTU_DIR` to keep the document, a table and the ParaView files).

Time and size: 70 000 to 100 000 nodes per plate, 49 to 79 s to solve each analysis on 2 CPU cores, about 13 minutes for all twelve. CalculiX needed up to 2.5 GB of memory.

## Settings at the top of the macro

| Setting | Default | What it does |
|---|---|---|
| `STEPS_DIR` | empty | folder with the plates' STEP files; empty: found from the macro's location |
| `PLATES` | `['Thermometer_Original']` | any of `Thermometer_Original`, `Thermometer_Modified`, `VOC_Original`, `VOC_Modified`, `Hygrometer_Original`, `Hygrometer_Modified` |
| `STATES` | both | `Bed65`, `Cooled30` or both |
| `BED_TEMP`, `ROOM_TEMP` | None | another bed or room temperature in °C; None takes 65 and 30 |
| `SHRINK_SCALE` | 1.0 | makes the bend that is locked into the corners larger or smaller, to match a lift you measured (see below) |
| `MESH_MAX`, `MESH_CORNER` | 6, 4 mm | element size overall, and in the corners of the originals |
| `MESH_NOW` | True | mesh every analysis right away |
| `RUN` | False | also solve every analysis and print the lifts |
| `SAVE_AS`, `RESULTS_CSV`, `VTU_DIR`, `WORK_DIR` | empty | optional: save the document, a table of the lifts, ParaView files, and keep the CalculiX files |
| `FAST_LOOKUP`, `RETAG_OPEN_DOCUMENT` | True, False | see "Keeping FreeCAD fast" below |

## Use it for something else

- **You measured another lift.** Change `SHRINK_SCALE`. The corners of the original thermometer mount then lift by 0.60 + 0.53 × `SHRINK_SCALE` mm on the bed and by 0.84 × `SHRINK_SCALE` mm after cooling (checked at 1.0 and 1.5).
- **Another bed or room temperature.** Set `BED_TEMP` or `ROOM_TEMP`. This changes the temperatures and how far everything still shrinks. It does not change what was locked in while printing; for that, run `../scripts/warp_layers.py` with the new temperatures and put its coefficients into the load sheet.
- **Another plate.** Add its STEP file and an entry under `plates` in the `DATA` block of the macro. The front face must be at the lowest y, and the outline a rectangle.

## Check: FreeCAD against the layer-by-layer model

All twelve analyses with the macro's default mesh, run headless here with the conda-forge FreeCAD 26.3.0 development build (16 Sep 2026) and CalculiX 2.21. Each cell is **FreeCAD / layer-by-layer model**, lift in mm. A side's number is the highest point in its middle 60 mm. The same table is in `freecad_check.csv`. The original thermometer mount and the modified hygrometer mount were also run in the stable FreeCAD 1.1.3 with CalculiX 2.24: the same lifts to a thousandth of a millimetre.

| Plate | Analysis | Top left | Top right | Bottom left | Bottom right | Top | Right | Bottom | Left |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Thermometer, original | Bed65 | 1.17 / 1.15 | 1.16 / 1.15 | 1.09 / 1.10 | 1.09 / 1.11 | 0.12 / 0.16 | 0.10 / 0.15 | 0.11 / 0.15 | 0.10 / 0.15 |
| Thermometer, original | Cooled30 | 0.89 / 0.86 | 0.90 / 0.86 | 0.77 / 0.82 | 0.80 / 0.84 | 0.34 / 0.20 | 0.32 / 0.21 | 0.31 / 0.18 | 0.30 / 0.21 |
| Thermometer, modified | Bed65 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.01 | 0.00 / 0.00 |
| Thermometer, modified | Cooled30 | 0.17 / 0.14 | 0.16 / 0.15 | 0.15 / 0.17 | 0.15 / 0.18 | 0.09 / 0.08 | 0.08 / 0.15 | 0.10 / 0.06 | 0.08 / 0.14 |
| VOC, original | Bed65 | 1.20 / 1.17 | 1.20 / 1.17 | 1.14 / 1.13 | 1.14 / 1.12 | 0.12 / 0.16 | 0.11 / 0.16 | 0.11 / 0.14 | 0.11 / 0.16 |
| VOC, original | Cooled30 | 0.97 / 0.85 | 0.94 / 0.85 | 0.84 / 0.81 | 0.80 / 0.81 | 0.35 / 0.20 | 0.36 / 0.19 | 0.33 / 0.17 | 0.40 / 0.19 |
| VOC, modified | Bed65 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.01 | 0.00 / 0.00 |
| VOC, modified | Cooled30 | 0.16 / 0.15 | 0.16 / 0.15 | 0.15 / 0.14 | 0.15 / 0.14 | 0.09 / 0.09 | 0.08 / 0.10 | 0.10 / 0.05 | 0.08 / 0.10 |
| Hygrometer, original | Bed65 | 1.17 / 1.15 | 1.17 / 1.16 | 1.09 / 1.10 | 1.09 / 1.10 | 0.12 / 0.17 | 0.10 / 0.15 | 0.11 / 0.15 | 0.10 / 0.15 |
| Hygrometer, original | Cooled30 | 0.85 / 0.84 | 0.81 / 0.85 | 0.87 / 0.86 | 0.72 / 0.84 | 0.30 / 0.19 | 0.23 / 0.20 | 0.36 / 0.20 | 0.30 / 0.21 |
| Hygrometer, modified | Bed65 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.01 | 0.00 / 0.00 |
| Hygrometer, modified | Cooled30 | 0.17 / 0.12 | 0.17 / 0.13 | 0.14 / 0.20 | 0.16 / 0.18 | 0.10 / 0.07 | 0.08 / 0.14 | 0.10 / 0.08 | 0.08 / 0.15 |

- **Corners:** within 0.12 mm. Their average was matched once with the expansion coefficients, so this shows that one set of numbers serves all three mounts; it is not an independent proof of the lift itself.
- **Sides on the bed:** within 0.05 mm.
- **Sides of the originals after cooling:** FreeCAD puts them 0.03 to 0.21 mm higher. A loose corner of the print bends mostly in one direction, around the line where it let go. A FreeCAD material can only shrink equally in all directions, so the corner also bends along that line and takes the middle of the sides up with it. Use the layer-by-layer numbers there.
- **Modified plates after cooling:** a very shallow dish in both. FreeCAD's sides differ by up to 0.07 mm.
- **Mesh:** with 5 mm and 2.5 mm elements (194 000 nodes) the lifts of the cooled thermometer original change by 0.01 mm.

## Keeping FreeCAD fast

Writing the CalculiX input means finding the mesh nodes of every picked face and solid, which FreeCAD does by testing nodes against the geometry one at a time. The macro avoids that wait:

- The largest piece's material has no reference shape, so it takes every element that no other material has picked.
- After meshing, `tag_groups` adds a mesh group for each material, support and temperature. FreeCAD 1.1 and newer make a group for every face and solid, and these are built from them. The groups are saved with the document, but a new mesh drops them: after re-meshing by hand, run the macro once with `RETAG_OPEN_DOCUMENT = True`.
- `FAST_LOOKUP` lets FreeCAD take the nodes of a picked face or solid from Gmsh's own group. It stays on until FreeCAD is restarted.

## Viewing the results in ParaView

The finished files are in [`../paraview`](../paraview), with a script that opens them warped and coloured. Your own runs: set `VTU_DIR`, or select a result object in the tree and use File > Export, type "FEM result VTK". In ParaView: Filters > Alphabetical > Warp By Vector, vectors `Displacement_mm`, scale factor 15, and colour by `Lift_mm`.
