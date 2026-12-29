# FreeCAD FEM load sheet: warp of the wall mounts

Everything that `WallMount_Warp_FEM.FCMacro` puts on the plates, to check it or to set it up by hand. The same numbers are in `load_sheet.csv` and `load_sheet.json`; the macro carries its own copy.

## Conventions

- **Coordinates** are those of the STEP files in [`Step Files`](../Step%20Files): x along the plate, z up the wall, y through the thickness. The front face is at y = −7 and lies on the print bed, the back is at y = 0. The thermometer mount runs from x = −360 to −180, the VOC mount from −180 to 0 and the hygrometer mount from 0 to 180; z runs from −90 to 90 on all of them.
- **Left and right** are seen from the front of the mounted plate: left is low x, top is high z.
- **Units**: mm, MPa, °C. FreeCAD's temperature fields want K (30 °C = 303.15 K, 65 °C = 338.15 K).

## Cut the plate

| Version | Pieces |
|---|---|
| Original | the **middle**, and the four **corners**: triangles over the full thickness with their right angle at the plate's corner and two legs of 85 mm. Each corner is cut again into four slabs. |
| Modified | the **whole plate** is cut into the same four slabs. |

The slabs are, in height above the bed: 0 to 1 mm, 1 to 3 mm, 3 to 5 mm, 5 to 7 mm (y = -7 to -6, -6 to -4, -4 to -2, -2 to 0). Join all pieces again with Part > Boolean > Boolean fragments, mode CompSolid, so that they share their nodes.

## Material

PLA everywhere: Poisson 0.36, heat conductivity 0.16 W/m/K, density 1240 kg/m³, specific heat 1800 J/kg/K. The stiffness depends on the analysis, the expansion coefficient on the piece as well:

| Piece | `Bed65` (stiffness 2000 MPa) | `Cooled30` (stiffness 2925 MPa) |
|---|---:|---:|
| Original, middle | 70 | 64 |
| Original, corners, 0 to 1 mm | 89.6 | 64.5 |
| Original, corners, 1 to 3 mm | 84.4 | 68.1 |
| Original, corners, 3 to 5 mm | 108.7 | 80.7 |
| Original, corners, 5 to 7 mm | 189.1 | 111.6 |
| Modified, whole plate, 0 to 1 mm | 70.0 | 64.1 |
| Modified, whole plate, 1 to 3 mm | 70.0 | 64.3 |
| Modified, whole plate, 3 to 5 mm | 70.0 | 65.5 |
| Modified, whole plate, 5 to 7 mm | 70.0 | 67.9 |

Expansion coefficients in millionths per °C (type `70e-6 1/K`).

**What they mean.** A piece shrinks by its coefficient times the drop from 65 °C to its temperature. Plain PLA has 70. The upper slabs of a loose corner have more, because in the print those layers went down on a corner that had already lifted: they were laid flat on a bent plate, and that bend is locked in. This is how a print that grows layer by layer fits into one FEM run. The numbers come from `../scripts/warp_layers.py` (`load_sheet`); the part above the lowest slab was then scaled once, so that FreeCAD's average corner lift matches that model's.

## Analysis 1, `Bed65`: the print has just finished and lies on the 65 °C bed

| FreeCAD object | On | Values |
|---|---|---|
| Fixed constraint | Original: the front face under the middle. Modified: the whole front face | all three directions 0 |
| Heat flux constraint, convection | the same faces | 65 °C, 500 W/m²/K |
| Heat flux constraint, convection | Original only: the front faces of the four loose corners | 65 °C, 200 W/m²/K (through the air gap) |
| Heat flux constraint, convection | every other outside face | 30 °C, 15 W/m²/K |
| Initial temperature | everything | 65 °C, the temperature without any shrinkage |

## Analysis 2, `Cooled30`: cooled to 30 °C and off the bed

| FreeCAD object | On | Values |
|---|---|---|
| Temperature constraint | the front face | 30 °C, so the whole plate ends at 30 °C |
| Displacement constraints on three points | the vertices of the front face nearest to (left + 85, bottom), (right − 85, bottom) and (left + 85, top); on the modified plates the plate's own corners | x, y, z = 0; y, z = 0; y = 0. They only stop the plate floating away |
| Initial temperature | everything | 65 °C |

The result still hangs on its three points. The macro then lays it on a flat table: the plane that touches the plate from below in three points round its centre. Lifts are heights above that table.

## Solver and mesh

CalculiX, analysis type thermomechanical, uncoupled, steady state, one step. Gmsh, second-order tetrahedra with straight mid-side nodes (Second Order Linear), at most 6 mm, 4 mm in the corners of the originals, Netgen optimisation on (needle-thin elements at the small rounds can stop CalculiX).
