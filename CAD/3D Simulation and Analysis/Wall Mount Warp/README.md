# Warp of the wall mounts: on the 65 °C bed, and cooled to 30 °C

This is the warp analysis of the three AQI Board wall mounts (thermometer, VOC, hygrometer). Each is a flat plate of 180 × 180 × 7 mm in solid PLA, printed with its front face down. Each comes in two versions:

- **Original**: 7 mm thick right up to the edge.
- **Modified**: a 1.6 mm thin edge all round. The missing strips are printed on their own and glued on later; they are not part of this analysis.

Every plate is analysed twice:

1. **On the 65 °C bed.** The print has just finished. How far have the four corners and the four sides lifted off the bed?
2. **Cooled to 30 °C.** Bed and plate have cooled to room temperature and the plate has come off. How does the whole plate warp, lying on a flat table?

> **Status:** a computer model, tuned to what two prints did: the original thermometer mount warped at its four corners only, by about 1 mm, and the modified hygrometer mount came out with no warp at all. The other four plates are computed the same way and have not been checked against a print.

The animated models are in [`CAD/GLTF Files`](../../GLTF%20Files/README.md), the plates in [`Step Files`](Step%20Files). Today's plates, with all their parts and hardware, are in [`CAD/Step Files`](../../Step%20Files/README.md).

![The lift of all six plates](pictures/01_lift_maps.png)

*Figure 1. Height of the front face above the bed (or above the table, once cooled), seen from the front of the mounted plate. The numbers are the four corners and the highest point in the middle 60 mm of each side, in mm.*

## Contents

1. [Summary](#1-summary)
2. [What was measured and what is computed](#2-what-was-measured-and-what-is-computed)
3. [Method](#3-method)
4. [Results](#4-results)
5. [Checks](#5-checks)
6. [Limits](#6-limits)
7. [How to reproduce](#7-how-to-reproduce)
8. [Files in this folder](#8-files-in-this-folder)

## 1. Summary

| Lift in mm | Thermometer | VOC | Hygrometer |
|---|---:|---:|---:|
| **Original**, on the 65 °C bed: four corners | 1.10 to 1.15 | 1.12 to 1.17 | 1.10 to 1.16 |
| sides, highest in the middle 60 mm | 0.15 to 0.16 | 0.14 to 0.16 | 0.15 to 0.16 |
| **Original**, cooled to 30 °C: four corners | 0.82 to 0.86 | 0.81 to 0.85 | 0.84 to 0.86 |
| sides, highest in the middle 60 mm | 0.18 to 0.21 | 0.17 to 0.20 | 0.19 to 0.21 |
| **Modified**, on the 65 °C bed: highest point anywhere | 0.01 | 0.01 | 0.01 |
| **Modified**, cooled to 30 °C: four corners | 0.14 to 0.18 | 0.14 to 0.15 | 0.12 to 0.20 |
| sides, highest in the middle 60 mm | 0.06 to 0.15 | 0.05 to 0.10 | 0.07 to 0.15 |
| **Pull on the bed, MPa** | | | |
| Original: corners at 5 mm of height, where they let go | 4.3 | 4.3 | 4.3 |
| Modified: highest along the outline, print finished | 2.7 | 3.1 | 2.7 |

- **The originals curl at the four corners, not along the sides.** The corners end 1.10 to 1.17 mm above the bed. Halfway along each side the plate still sits on the bed.
- **Cooling takes about 0.3 mm of that back.** On the bed the bottom of the plate is warmer than the top (64 °C against 52 °C in the middle), so when everything goes to 30 °C the bottom shrinks more and pulls the corners down, to 0.81 to 0.86 mm.
- **The modified plates stay flat on the bed.** Once cooled and off the bed they become a very shallow dish, 0.20 mm at the most.
- **Why the thin edge works:** every new layer shrinks as it cools and pulls the edge of the plate upwards. The thicker the edge, the harder the pull. At 5 mm of height the corners of the originals pull with 4.3 MPa, and that is where they let go. The thin edge never pulls with more than 2.7 MPa (thermometer, hygrometer) or 3.1 MPa (VOC).
- **The VOC mount has the least in hand** of the three modified plates. Its highest pull is on the bottom side, 34 mm and 146 mm from the left. If it ever lifts, that is the place to look first.

## 2. What was measured and what is computed

| On the printer (Bambu Lab A2L, marble PLA, 100 % infill, no brim) | What it is used for |
|---|---|
| Original thermometer mount: only the four corners warped, by around 1 mm | sets when the corners let go (5 mm of height) and how far (85 mm along each side) |
| Modified hygrometer mount: no warp at all | the bed holds at least the 2.7 MPa that the thin edge pulls with |

Everything else on this page is computed. The two numbers are not free to choose, the prints pin them down between them:

- The modified hygrometer mount did not lift, so the bed holds more than 2.7 MPa. The corners of the originals pull that hard at 4 mm of height, so they let go later than that.
- The sides of the original did not lift either. If everything stays stuck they pull with up to 3.9 MPa, which the corners reach at 4.8 mm.
- Corners that let go later than about 5.2 mm would have to come loose past the middle of the sides to end about 1 mm high, and then the sides would have lifted too.

That leaves about 5 mm. It isn't noted whether the 1 mm was measured on the bed or on the cooled plate, so the length was set for the average of the two: 1.15 mm on the bed and 0.86 mm cooled.

## 3. Method

### 3.1 The layer-by-layer model

The numbers and the GLB models come from [`scripts/warp_layers.py`](scripts/warp_layers.py). It follows the print:

1. The STEP file is cut into its 35 print layers of 0.2 mm, with every slot, hole and rib.
2. The layers go down one after the other on the 65 °C bed, in 30 °C air. After each layer the temperatures are worked out again.
3. A new layer has no stress when it goes down, on the shape the plate has at that moment. From 65 °C downwards the PLA is firm and shrinks by 70 millionths per °C. The layers below hold it back, so it pulls on them.
4. The plate bends as a flexible plate on a stiff bed. Where it is stuck it cannot lift. Where it has come loose it can lift but not sink in, and less heat reaches it through the air gap.
5. At the end everything goes to 30 °C, the bed lets go and the plate is laid on a flat table.

In the originals the four corners come loose when the print is 5 mm high, over 85 mm along each side. In the modified plates nothing comes loose.

| | |
|---|---|
| PLA | stiffness 3000 MPa at 25 °C, 0.5 % less per °C above that, soft above 65 °C; Poisson 0.36; heat conductivity 0.16 W/mK |
| Cooling by air, with a 10 % fan | 15 W/m²K on the top and the side faces |
| Contact with the bed | 500 W/m²K where the plate sits on it; through the air gap under a loose corner about 200 W/m²K on average |
| Grid | 18 225 cells in the plane, 1 mm fine along the edges, 35 layers |

The even shrinkage in the plane (0.2 mm on every side once cooled) is left out of the lift numbers and of the GLB models. It makes the plate smaller, not bent.

### 3.2 The FreeCAD set-up

[`freecad/WallMount_Warp_FEM.FCMacro`](freecad) builds the same two analyses as normal FreeCAD FEM models with CalculiX, for all six plates: 3D solid elements on the real CAD plate, with the bed, the air and the shrinkage as standard FreeCAD objects. FreeCAD cannot add layers one by one, so the shrinkage that builds up in the print is handed over as expansion coefficients for four slabs, from [`freecad/LOAD_SHEET.md`](freecad/LOAD_SHEET.md). How well the two agree is in section 5 and in [`freecad/README.md`](freecad/README.md).

![FreeCAD and the layer-by-layer model in ParaView](pictures/04_freecad_and_layers.png)

*Figure 2. The original thermometer mount in ParaView, warp drawn 15 times larger. Left FreeCAD, right the layer-by-layer model; top on the bed, bottom cooled. You look at the back of the plate as it lies on the bed. This view is what [`paraview/open_in_paraview.py`](paraview) shows.*

## 4. Results

### 4.1 Corners and sides

Left and right are seen from the front of the mounted plate. A side's number is the highest point in its middle 60 mm. All in mm, from [`data/lifts.csv`](data/lifts.csv).

| Plate | State | Top left | Top right | Bottom left | Bottom right | Top | Right | Bottom | Left |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Thermometer, original | 65 °C bed | 1.15 | 1.15 | 1.10 | 1.11 | 0.16 | 0.15 | 0.15 | 0.15 |
| Thermometer, original | cooled | 0.86 | 0.86 | 0.82 | 0.84 | 0.20 | 0.21 | 0.18 | 0.21 |
| Thermometer, modified | 65 °C bed | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Thermometer, modified | cooled | 0.14 | 0.15 | 0.17 | 0.18 | 0.08 | 0.15 | 0.06 | 0.14 |
| VOC, original | 65 °C bed | 1.17 | 1.17 | 1.13 | 1.12 | 0.16 | 0.16 | 0.14 | 0.16 |
| VOC, original | cooled | 0.85 | 0.85 | 0.81 | 0.81 | 0.20 | 0.19 | 0.17 | 0.19 |
| VOC, modified | 65 °C bed | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| VOC, modified | cooled | 0.15 | 0.15 | 0.14 | 0.14 | 0.09 | 0.10 | 0.05 | 0.10 |
| Hygrometer, original | 65 °C bed | 1.15 | 1.16 | 1.10 | 1.10 | 0.16 | 0.15 | 0.15 | 0.15 |
| Hygrometer, original | cooled | 0.84 | 0.85 | 0.86 | 0.84 | 0.19 | 0.21 | 0.20 | 0.21 |
| Hygrometer, modified | 65 °C bed | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Hygrometer, modified | cooled | 0.12 | 0.13 | 0.20 | 0.18 | 0.07 | 0.14 | 0.08 | 0.15 |

### 4.2 Along all four sides

![Lift along all four sides](pictures/02_all_four_sides.png)

*Figure 3. Lift of the front face's edge, walking clockwise round the plate from its top left corner. One line per mount.*

On the bed the originals sit down again about 85 mm from each corner. After cooling, the middle of each side ends 0.08 to 0.13 mm above the table, because the middle of the plate, no longer held flat, bends a little as well. The three mounts are within 0.06 mm of each other everywhere on the outline: their slots, holes and ribs differ, but the edge is the same. The points are in [`data/side_profiles.csv`](data/side_profiles.csv).

### 4.3 While printing

![Pull on the bed and lift against printed height](pictures/03_while_printing.png)

*Figure 4. Left: the pull that the bed has to hold (average over 2 × 2 mm) as the plate grows. Right: the highest corner of the originals after each layer.*

### 4.4 What if

| Original thermometer mount, one thing changed | Bed: worst corner | Bed: highest side | Cooled: worst corner | Cooled: highest side |
|---|---:|---:|---:|---:|
| as analysed | 1.17 | 0.17 | 0.87 | 0.21 |
| bed at 60 °C, corners let go at 4.2 mm | 1.69 | 0.25 | 1.45 | 0.33 |
| bed at 70 °C, corners let go at 5.8 mm | 0.87 | 0.13 | 0.53 | 0.13 |
| room at 25 °C, corners let go at 4.6 mm | 1.53 | 0.22 | 1.20 | 0.27 |
| corners loose over 75 mm | 0.96 | 0.09 | 0.72 | 0.16 |
| corners loose over 65 mm | 0.76 | 0.03 | 0.59 | 0.13 |
| let go at 4 mm of height | 1.61 | 0.23 | 1.32 | 0.28 |
| let go at 6 mm of height | 0.79 | 0.12 | 0.47 | 0.16 |

At another bed or room temperature the corners are taken to let go at the same pull, 4.3 MPa. A cooler bed or a cooler room makes the layers pull harder, so the corners let go earlier and curl further: 5 °C less on the bed costs about half a millimetre, 5 °C more saves a third. Every millimetre of height that the corners hold on longer saves about 0.4 mm.

## 5. Checks

- **Against a hand calculation.** A strip of the same 35 layers that bends only across the let-go line, over the 60 mm from that line to the corner, comes to 0.96 mm on the bed and 0.68 mm cooled. The model with a plain slab without slots and with no cooling at the side faces gives 1.02 mm and 0.73 mm.
- **Finer grid.** From 6241 to 18 225 cells the worst corner of the original thermometer mount goes from 1.17 to 1.15 mm on the bed and from 0.87 to 0.86 mm cooled.
- **Thicker layers.** With 0.4 mm layers instead of 0.2 mm the corners come out about 4 % lower on the bed and 6 % lower after cooling.
- **All at once.** Giving a plate the final shrinkage of every layer in one go, instead of layer by layer, gives the same cooled corners within 0.02 mm (original thermometer) and 0.04 mm (modified hygrometer).
- **FreeCAD.** After its shrinkage was scaled to match the average corner lift, the single corners agree within 0.12 mm. On the bed the sides agree within 0.05 mm. After cooling FreeCAD puts the sides of the originals 0.03 to 0.21 mm too high, because a FreeCAD material can only shrink equally in all directions. For the sides after cooling, use the layer-by-layer numbers.

## 6. Limits

- **When and how far the corners let go is put in, not worked out.** The model says what follows from it. Another bed, another plate surface or a brim would change both numbers.
- **The measured lift is "around 1 mm"** on one plate, and that print may have run on a 60 °C bed. Take the lifts as good to about a quarter of a millimetre, and the comparison between original and modified as the firmer result.
- **All four corners let go together** in the model. A real bed is not perfectly even, so one corner usually goes first and ends higher.
- **PLA slowly gives way near 60 °C.** The model leaves that out. A plate that stays long on the hot bed may end a little flatter than computed.
- **The modified plates are flat on the bed because their pull stays below what the bed held.** The hygrometer mount proved that on the printer. The VOC mount pulls 14 % harder and has not been checked against a print yet.

## 7. How to reproduce

```
pip install numpy scipy pandas matplotlib cadquery gmsh pillow vtk
cd "CAD/3D Simulation and Analysis/Wall Mount Warp/scripts"
python warp_layers.py --out results                    # all six plates, about 9 minutes; also writes the tables of ../data
python make_all_glbs.py results glb                    # the 24 GLB models and their settings files
python make_pictures.py pictures results               # figures 1, 3 and 4
```

FreeCAD: see [`freecad/README.md`](freecad/README.md). For the ParaView files, run the macro with `RUN = True` and a `VTU_DIR`, then `python add_layer_model.py <VTU_DIR> results <output folder>`.

## 8. Files in this folder

| Folder | What is in it |
|---|---|
| [`Step Files`](Step%20Files) | the six plates that were analysed: every mount as Original and as Modified |
| [`freecad`](freecad) | the FreeCAD FEM macro, its load sheet, and FreeCAD's results next to the layer-by-layer model |
| [`paraview`](paraview) | a `.vtu` result file for every plate and state, and a script that opens them warped and coloured |
| [`data`](data) | `lifts.csv` (corners and sides), `side_profiles.csv` (every 2 mm along all four sides), `lift_by_height.csv` and `pull_by_height.csv` (after every layer), `what_if.csv` |
| [`pictures`](pictures) | the figures |
| [`scripts`](scripts) | everything that made them: `platewarp.py` and `warp_layers.py` (the model), `make_glb.py` (wireframe), `make_glb_surface.py` (whole surface) and `make_all_glbs.py`, `make_pictures.py`, `add_layer_model.py`, and the template of the FreeCAD macro with `build_macro.py` |
