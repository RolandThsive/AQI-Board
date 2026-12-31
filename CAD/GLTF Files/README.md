# 3D models for the web

25 GLB models. One is the [full assembly](#full-assembly) of the three wall mounts (thermometer, VOC, hygrometer). The other 24 show how the mounts warp on the print bed. Each mount is there in two versions, original and modified, and in two states: on the 65 °C bed right after printing, and cooled down to 30 °C. And every one comes in two looks: with the colour over the whole surface (`…_Surface.glb`), and as a wireframe.

[STEP files of the board](../Step%20Files) · [STEP files of the warp models](../3D%20Simulation%20and%20Analysis/Wall%20Mount%20Warp/Step%20Files) · [The warp analysis behind them](../3D%20Simulation%20and%20Analysis/Wall%20Mount%20Warp/README.md)

The folders have the same names as in the [VOC meter repo](https://github.com/RolandThsive/Volatile-Organic-Compounds/tree/main/CAD/GLTF%20Files):

- `3D_models`: the GLB files
- `ModelParameters`: the model-viewer settings of each GLB, one text file each
- `Posters`: the still picture that shows while a GLB loads
- `Viewer`: a page that shows all the warp models, with buttons to switch between them

The first three are sorted the same way inside:

```
Full Assembly/
Thermometer Mount/   Original/   Modified/
VOC Mount/           Original/   Modified/
Hygrometer Mount/    Original/   Modified/
```

---

## Full assembly

[Assembly_AQI_Board_Wall_Mounts_WithHardware.glb](3D_models/Full%20Assembly/Assembly_AQI_Board_Wall_Mounts_WithHardware.glb) (1.7 MB): the whole board, seen from the front. It has the same parts, names and places as its [STEP file](../Step%20Files/With%20Hardware/Assemblies/Assembly_AQI_Board_Wall_Mounts_WithHardware.step), with all the hardware, in real size: 546 x 180 mm. The plates are marble PLA, the fixtures copper silk PLA, and the brackets, glue-on pieces and gap fillers are black.

It has no poster yet.

---

## The warp models

You look at the back of the plate as it lies on the bed, with its bottom edge towards you. So its left side, seen from the front on the wall, is on the right here. The colour runs smoothly from blue (flat) to red (1.2 mm up); the wireframes show it on the plate's edges and a 6 mm grid. The numbers next to the plate are millimetres at the four corners and the highest point in the middle 60 mm of each side.

Two animations each:

- `Warp 15 times larger`: the plate goes from warped to flat and back, drawn 15 times larger so you can see it. This one plays by itself.
- `Warp real size`: the same at its real size.

GitHub can't show GLB files. To see them all with buttons, download the repository, open a terminal in this `GLTF Files` folder and run:

```
python -m http.server
```

Then open http://localhost:8000/Viewer/ in your browser. Or drop a single GLB into the [model-viewer editor](https://modelviewer.dev/editor/), or import it into Blender.

---

## Original mounts

7 mm thick right up to the edge. The corners come loose from the bed while printing and curl up.

### On the 65 °C bed

| Thermometer | VOC | Hygrometer |
| :---: | :---: | :---: |
| <a href="3D_models/Thermometer%20Mount/Original/Thermometer_Mount_Original_Warp_65C_Bed_Surface.glb"><img src="Posters/Thermometer%20Mount/Original/Thermometer_Mount_Original_Warp_65C_Bed_Surface.webp" width="250" alt="Thermometer mount, original, on the 65 °C bed"/></a> | <a href="3D_models/VOC%20Mount/Original/VOC_Mount_Original_Warp_65C_Bed_Surface.glb"><img src="Posters/VOC%20Mount/Original/VOC_Mount_Original_Warp_65C_Bed_Surface.webp" width="250" alt="VOC mount, original, on the 65 °C bed"/></a> | <a href="3D_models/Hygrometer%20Mount/Original/Hygrometer_Mount_Original_Warp_65C_Bed_Surface.glb"><img src="Posters/Hygrometer%20Mount/Original/Hygrometer_Mount_Original_Warp_65C_Bed_Surface.webp" width="250" alt="Hygrometer mount, original, on the 65 °C bed"/></a> |
| Corners 1.10 to 1.15 mm up, sides 0.15 to 0.16 mm<br/>[Whole surface, 2.1 MB](3D_models/Thermometer%20Mount/Original/Thermometer_Mount_Original_Warp_65C_Bed_Surface.glb) · [Wireframe, 2.4 MB](3D_models/Thermometer%20Mount/Original/Thermometer_Mount_Original_Warp_65C_Bed.glb) | Corners 1.12 to 1.17 mm up, sides 0.14 to 0.16 mm<br/>[Whole surface, 1.9 MB](3D_models/VOC%20Mount/Original/VOC_Mount_Original_Warp_65C_Bed_Surface.glb) · [Wireframe, 2.4 MB](3D_models/VOC%20Mount/Original/VOC_Mount_Original_Warp_65C_Bed.glb) | Corners 1.10 to 1.16 mm up, sides 0.15 to 0.16 mm<br/>[Whole surface, 1.9 MB](3D_models/Hygrometer%20Mount/Original/Hygrometer_Mount_Original_Warp_65C_Bed_Surface.glb) · [Wireframe, 2.4 MB](3D_models/Hygrometer%20Mount/Original/Hygrometer_Mount_Original_Warp_65C_Bed.glb) |

### Cooled to 30 °C, off the bed

| Thermometer | VOC | Hygrometer |
| :---: | :---: | :---: |
| <a href="3D_models/Thermometer%20Mount/Original/Thermometer_Mount_Original_Warp_Cooled_30C_Surface.glb"><img src="Posters/Thermometer%20Mount/Original/Thermometer_Mount_Original_Warp_Cooled_30C_Surface.webp" width="250" alt="Thermometer mount, original, cooled to 30 °C"/></a> | <a href="3D_models/VOC%20Mount/Original/VOC_Mount_Original_Warp_Cooled_30C_Surface.glb"><img src="Posters/VOC%20Mount/Original/VOC_Mount_Original_Warp_Cooled_30C_Surface.webp" width="250" alt="VOC mount, original, cooled to 30 °C"/></a> | <a href="3D_models/Hygrometer%20Mount/Original/Hygrometer_Mount_Original_Warp_Cooled_30C_Surface.glb"><img src="Posters/Hygrometer%20Mount/Original/Hygrometer_Mount_Original_Warp_Cooled_30C_Surface.webp" width="250" alt="Hygrometer mount, original, cooled to 30 °C"/></a> |
| Corners 0.82 to 0.86 mm up, sides 0.18 to 0.21 mm<br/>[Whole surface, 2.1 MB](3D_models/Thermometer%20Mount/Original/Thermometer_Mount_Original_Warp_Cooled_30C_Surface.glb) · [Wireframe, 2.4 MB](3D_models/Thermometer%20Mount/Original/Thermometer_Mount_Original_Warp_Cooled_30C.glb) | Corners 0.81 to 0.85 mm up, sides 0.17 to 0.20 mm<br/>[Whole surface, 1.9 MB](3D_models/VOC%20Mount/Original/VOC_Mount_Original_Warp_Cooled_30C_Surface.glb) · [Wireframe, 2.4 MB](3D_models/VOC%20Mount/Original/VOC_Mount_Original_Warp_Cooled_30C.glb) | Corners 0.84 to 0.86 mm up, sides 0.19 to 0.21 mm<br/>[Whole surface, 1.9 MB](3D_models/Hygrometer%20Mount/Original/Hygrometer_Mount_Original_Warp_Cooled_30C_Surface.glb) · [Wireframe, 2.4 MB](3D_models/Hygrometer%20Mount/Original/Hygrometer_Mount_Original_Warp_Cooled_30C.glb) |

## Modified mounts

A 1.6 mm thin edge all round. The missing strips are printed on their own and glued on later; they are not in these models.

### On the 65 °C bed

| Thermometer | VOC | Hygrometer |
| :---: | :---: | :---: |
| <a href="3D_models/Thermometer%20Mount/Modified/Thermometer_Mount_Modified_Warp_65C_Bed_Surface.glb"><img src="Posters/Thermometer%20Mount/Modified/Thermometer_Mount_Modified_Warp_65C_Bed_Surface.webp" width="250" alt="Thermometer mount, modified, on the 65 °C bed"/></a> | <a href="3D_models/VOC%20Mount/Modified/VOC_Mount_Modified_Warp_65C_Bed_Surface.glb"><img src="Posters/VOC%20Mount/Modified/VOC_Mount_Modified_Warp_65C_Bed_Surface.webp" width="250" alt="VOC mount, modified, on the 65 °C bed"/></a> | <a href="3D_models/Hygrometer%20Mount/Modified/Hygrometer_Mount_Modified_Warp_65C_Bed_Surface.glb"><img src="Posters/Hygrometer%20Mount/Modified/Hygrometer_Mount_Modified_Warp_65C_Bed_Surface.webp" width="250" alt="Hygrometer mount, modified, on the 65 °C bed"/></a> |
| Flat on the bed (0.01 mm at most)<br/>[Whole surface, 2.2 MB](3D_models/Thermometer%20Mount/Modified/Thermometer_Mount_Modified_Warp_65C_Bed_Surface.glb) · [Wireframe, 2.6 MB](3D_models/Thermometer%20Mount/Modified/Thermometer_Mount_Modified_Warp_65C_Bed.glb) | Flat on the bed (0.01 mm at most)<br/>[Whole surface, 2.1 MB](3D_models/VOC%20Mount/Modified/VOC_Mount_Modified_Warp_65C_Bed_Surface.glb) · [Wireframe, 2.6 MB](3D_models/VOC%20Mount/Modified/VOC_Mount_Modified_Warp_65C_Bed.glb) | Flat on the bed (0.01 mm at most)<br/>[Whole surface, 2.1 MB](3D_models/Hygrometer%20Mount/Modified/Hygrometer_Mount_Modified_Warp_65C_Bed_Surface.glb) · [Wireframe, 2.6 MB](3D_models/Hygrometer%20Mount/Modified/Hygrometer_Mount_Modified_Warp_65C_Bed.glb) |

### Cooled to 30 °C, off the bed

| Thermometer | VOC | Hygrometer |
| :---: | :---: | :---: |
| <a href="3D_models/Thermometer%20Mount/Modified/Thermometer_Mount_Modified_Warp_Cooled_30C_Surface.glb"><img src="Posters/Thermometer%20Mount/Modified/Thermometer_Mount_Modified_Warp_Cooled_30C_Surface.webp" width="250" alt="Thermometer mount, modified, cooled to 30 °C"/></a> | <a href="3D_models/VOC%20Mount/Modified/VOC_Mount_Modified_Warp_Cooled_30C_Surface.glb"><img src="Posters/VOC%20Mount/Modified/VOC_Mount_Modified_Warp_Cooled_30C_Surface.webp" width="250" alt="VOC mount, modified, cooled to 30 °C"/></a> | <a href="3D_models/Hygrometer%20Mount/Modified/Hygrometer_Mount_Modified_Warp_Cooled_30C_Surface.glb"><img src="Posters/Hygrometer%20Mount/Modified/Hygrometer_Mount_Modified_Warp_Cooled_30C_Surface.webp" width="250" alt="Hygrometer mount, modified, cooled to 30 °C"/></a> |
| Corners 0.14 to 0.18 mm up, sides 0.06 to 0.15 mm<br/>[Whole surface, 2.2 MB](3D_models/Thermometer%20Mount/Modified/Thermometer_Mount_Modified_Warp_Cooled_30C_Surface.glb) · [Wireframe, 2.6 MB](3D_models/Thermometer%20Mount/Modified/Thermometer_Mount_Modified_Warp_Cooled_30C.glb) | Corners 0.14 to 0.15 mm up, sides 0.05 to 0.10 mm<br/>[Whole surface, 2.1 MB](3D_models/VOC%20Mount/Modified/VOC_Mount_Modified_Warp_Cooled_30C_Surface.glb) · [Wireframe, 2.6 MB](3D_models/VOC%20Mount/Modified/VOC_Mount_Modified_Warp_Cooled_30C.glb) | Corners 0.12 to 0.20 mm up, sides 0.07 to 0.15 mm<br/>[Whole surface, 2.1 MB](3D_models/Hygrometer%20Mount/Modified/Hygrometer_Mount_Modified_Warp_Cooled_30C_Surface.glb) · [Wireframe, 2.6 MB](3D_models/Hygrometer%20Mount/Modified/Hygrometer_Mount_Modified_Warp_Cooled_30C.glb) |
