# STEP files

The three wall mounts of the AQI Board (thermometer, VOC, hygrometer): every printed part, all the hardware, and the assemblies.

![The three wall mounts from the back, rendered in Blender](../../Pictures/Blender%20Renders/With%20Hardware/Assemblies/Assembly_AQI_Board_Wall_Mounts_WithHardware_Back.jpg)

*The pictures of the full assembly don't show the two gap fillers yet.*

```
Step Files/
├── With Hardware/
│   ├── Assemblies/              # Full assembly
│   │   └── Sub-Assemblies/          # One for each mount
│   ├── Parts/                   # Thermometer Mount/, VOC Mount/, Hygrometer Mount/, Gap Filler/
│   └── Hardware/                # Pogo connectors, screws, nut, magnet
└── Without Hardware/            # Same layout, printed parts only
```

Every part keeps its place, so parts opened together line up as in the assembly. The front faces -Y and the top is +Z. Left and right are as seen from the front.

The three plates are 180 x 180 mm and hang 3 mm apart, with a gap filler in each of the two gaps. The whole board is 546 x 180 mm.

## Assemblies

| | With hardware | Without hardware |
| :--- | :---: | :---: |
| Full assembly, all three mounts and both gap fillers | [STEP](With%20Hardware/Assemblies/Assembly_AQI_Board_Wall_Mounts_WithHardware.step) | [STEP](Without%20Hardware/Assemblies/Assembly_AQI_Board_Wall_Mounts_WithoutHardware.step) |
| Thermometer mount | [STEP](With%20Hardware/Assemblies/Sub-Assemblies/SubAssembly_Thermometer_Mount_WithHardware.step) | [STEP](Without%20Hardware/Assemblies/Sub-Assemblies/SubAssembly_Thermometer_Mount_WithoutHardware.step) |
| VOC mount | [STEP](With%20Hardware/Assemblies/Sub-Assemblies/SubAssembly_VOC_Mount_WithHardware.step) | [STEP](Without%20Hardware/Assemblies/Sub-Assemblies/SubAssembly_VOC_Mount_WithoutHardware.step) |
| Hygrometer mount | [STEP](With%20Hardware/Assemblies/Sub-Assemblies/SubAssembly_Hygrometer_Mount_WithHardware.step) | [STEP](Without%20Hardware/Assemblies/Sub-Assemblies/SubAssembly_Hygrometer_Mount_WithoutHardware.step) |

The full assembly with hardware is also there as a [GLB for the web](../GLTF%20Files/3D_models/Full%20Assembly/Assembly_AQI_Board_Wall_Mounts_WithHardware.glb).

Every assembly with hardware has pictures with the same name as its STEP file, in the same folders, from the front and from the back: rendered in Blender under [`Pictures/Blender Renders`](../../Pictures/Blender%20Renders), and in CAD style from FreeCAD under [`Pictures/FreeCAD Renders`](../../Pictures/FreeCAD%20Renders).

## Printed parts

| Part | Thermometer | VOC | Hygrometer | Qty per mount | Printed in |
| :--- | :---: | :---: | :---: | :---: | :--- |
| Plate | [Thermometer_Mount](Without%20Hardware/Parts/Thermometer%20Mount/Thermometer_Mount.step) | [VOC_Mount](Without%20Hardware/Parts/VOC%20Mount/VOC_Mount.step) | [Hygrometer_Mount](Without%20Hardware/Parts/Hygrometer%20Mount/Hygrometer_Mount.step) | 1 | Marble PLA |
| Bracket | [Thermometer_Bracket](Without%20Hardware/Parts/Thermometer%20Mount/Thermometer_Bracket.step) | [VOC_Bracket](Without%20Hardware/Parts/VOC%20Mount/VOC_Bracket.step) | [Hygrometer_Bracket](Without%20Hardware/Parts/Hygrometer%20Mount/Hygrometer_Bracket.step) | 1 | Black PETG |
| Fixture | [Thermometer_Fixture](Without%20Hardware/Parts/Thermometer%20Mount/Thermometer_Fixture.step) | [VOC_Fixture](Without%20Hardware/Parts/VOC%20Mount/VOC_Fixture.step) | [Hygrometer_Fixture](Without%20Hardware/Parts/Hygrometer%20Mount/Hygrometer_Fixture.step) | 2 | Copper silk PLA |
| Glue-on frame, top and sides | [GlueOn_Thermometer](Without%20Hardware/Parts/Thermometer%20Mount/GlueOn_Thermometer.step) | [GlueOn_VOC](Without%20Hardware/Parts/VOC%20Mount/GlueOn_VOC.step) | [GlueOn_Hygrometer](Without%20Hardware/Parts/Hygrometer%20Mount/GlueOn_Hygrometer.step) | 1 | Black |
| Glue-on strip, bottom left | [GlueOn_Thermometer_BottomParts_Left](Without%20Hardware/Parts/Thermometer%20Mount/GlueOn_Thermometer_BottomParts_Left.step) | [GlueOn_VOC_BottomParts_Left](Without%20Hardware/Parts/VOC%20Mount/GlueOn_VOC_BottomParts_Left.step) | [GlueOn_Hygrometer_BottomParts_Left](Without%20Hardware/Parts/Hygrometer%20Mount/GlueOn_Hygrometer_BottomParts_Left.step) | 1 | Black |
| Glue-on strip, bottom right | [GlueOn_Thermometer_BottomParts_Right](Without%20Hardware/Parts/Thermometer%20Mount/GlueOn_Thermometer_BottomParts_Right.step) | [GlueOn_VOC_BottomParts_Right](Without%20Hardware/Parts/VOC%20Mount/GlueOn_VOC_BottomParts_Right.step) | [GlueOn_Hygrometer_BottomParts_Right](Without%20Hardware/Parts/Hygrometer%20Mount/GlueOn_Hygrometer_BottomParts_Right.step) | 1 | Black |

Between the mounts go two **gap fillers**, printed in black: [GapFiller](Without%20Hardware/Parts/Gap%20Filler/GapFiller.step). Each one is a T-shaped strip, 180 mm long. Its 3 mm wide web fills the gap over the full 7 mm depth, and its cap on the front, 7 mm wide and 0.6 mm thick, covers 2 mm of each plate.

The thermometer and hygrometer fixtures are the same part. The glue-on pieces fill up the thin edge that keeps the plates flat while they print.

## Hardware

| Item | Thermometer | VOC | Hygrometer | Total | Where it goes | File |
| :--- | :---: | :---: | :---: | :---: | :--- | :---: |
| Neodymium magnet, 15 x 5 mm | 6 | 9 | 7 | **22** | Round pockets on the back of the plate | [STEP](With%20Hardware/Hardware/Magnets/Magnet_15x5_Neodymium.step) |
| 5-pin magnetic pogo connector, male | 1 | 1 | 1 | **3** | Slot in the front face | [STEP](With%20Hardware/Hardware/Electronics/Pogo_5Pin_Male.step) |
| 5-pin magnetic pogo connector, female, with screw ears | 1 | 1 | 1 | **3** | Bottom edge | [STEP](With%20Hardware/Hardware/Electronics/Pogo_5Pin_Female_with_Mount.step) |
| M2 x 4 mm screw | 7 | 8 | 6 | **21** | Bracket to plate | [STEP](With%20Hardware/Hardware/Fasteners/Screws/Screw_M2x4_Phillips.step) |
| M2.5 x 2 mm screw | 2 | 2 | 2 | **6** | Beside the front slot, the heads hold the male connector | [STEP](With%20Hardware/Hardware/Fasteners/Screws/Screw_M2.5x2_Phillips.step) |
| M1.6 x 6 mm screw | 2 | 2 | 2 | **6** | Up through the bottom edge into the female connector | [STEP](With%20Hardware/Hardware/Fasteners/Screws/Screw_M1.6x6_Phillips.step) |
| M2 nut | 10 | | 10 | **20** | Hexagonal pockets in the fixtures | [STEP](With%20Hardware/Hardware/Fasteners/Nuts/Nut_M2_Hex.step) |

The two versions of each plate from the warp study, original and modified, are in [3D Simulation and Analysis/Wall Mount Warp/Step Files](../3D%20Simulation%20and%20Analysis/Wall%20Mount%20Warp/Step%20Files).
