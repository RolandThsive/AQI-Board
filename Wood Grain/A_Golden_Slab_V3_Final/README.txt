WOOD PLANK V3 - FINAL PALETTE AND PRINTING GUIDE
================================================
Date: 30 November 2026

OBJECTIVE
Produce a convincing as-printed wood effect using the A1 mini, AMS Lite,
0.4 mm nozzle and four Bambu Lab PLA Wood colours, with no planned paint,
stain or sanding. This is a physical-print prototype, not a validated
claim that the result is indistinguishable from real timber.

LOCKED PALETTE - BUY THESE FOUR
All three designs use the same four spools (1.75 mm Bambu PLA Wood).
Suggested starting purchase: one 1 kg spool per colour. Actual consumption
and purge waste must be estimated in Bambu Studio after slicing.

Suggested AMS slot | Colour       | Code  | HEX     | Material prefix
1                  | Ochre Yellow | 13403 | #C98935 | OCHRE_YELLOW_
2                  | Clay Brown   | 13801 | #995F11 | CLAY_BROWN_
3                  | Black Walnut | 13107 | #4F3F24 | BLACK_WALNUT_
4                  | White Oak    | 13106 | #D6CCA3 | WHITE_OAK_

Ochre Yellow: golden dominant timber tone and single-colour substrate.
Clay Brown: warm secondary colour and heartwood transitions.
Black Walnut: darker streaks, knots and growth structures.
White Oak: pale sapwood and highlight regions.

This original palette was selected after comparing Classic Birch and
Rosewood variants. It retains the warmth and contrasts of the approved
Golden Slab V2 reference, with the V3 rounded geometry. The alternative
palettes are not used. The suggested slot order is not mandatory; match
names and colours to the actual AMS slots when sending a print.

COMPLETE PUBLISHED BAMBU PLA WOOD COLOUR RANGE
Colour       | Code  | Manufacturer HEX | Purchase for current sets?
Ochre Yellow | 13403 | #C98935          | YES
Clay Brown   | 13801 | #995F11          | YES
Black Walnut | 13107 | #4F3F24          | YES
White Oak    | 13106 | #D6CCA3          | YES
Rosewood     | 13204 | #4C241C          | Optional; not used
Classic Birch| 13505 | #918669          | Optional; not used

Official Bambu Lab product page:
https://us.store.bambulab.com/products/pla-wood
Asia regional storefront:
https://asia.store.bambulab.com/products/pla-wood
Manufacturer product catalogue and published HEX table (Shopify storefront):
https://bambulab-us.myshopify.com/products/pla-wood
Official technical data sheet:
https://store.bblcdn.com/s4/default/6fda0ae88e5a4e66bb5d58f2968eee42/Bambus_PLA_Wood_Technical_Data_Sheet.pdf
Official OBJ import documentation:
https://wiki.bambulab.com/en/software/bambu-studio/import_obj

The manufacturer catalogue confirms the HEX table and 0.4 mm stainless
steel nozzle / AMS Lite compatibility. Direct regional store stock and
shipping to India could not be confirmed. Verify local availability and
product code before purchase; catalogue listing is not a stock guarantee.
HEX values are nominal digital swatches, not measured printed colours.
Batch, drying, lighting and extrusion texture affect physical appearance.

DESIGN OPTIONS
A Golden Slab: broad golden figure and irregular dark streaks, based on
  the approved live-edge table reference.
B Figured Hardwood: elongated flowing grain; suitable for the first trial
  if the goal is long, continuous growth lines.
C Wood049 Grain: fine longitudinal grain based on ambientCG Wood049.
  Reference: https://ambientcg.com/view?id=Wood049
Each set has its own continuous grain field, not three repeated tiles.

V3 GEOMETRY
Master: 540 x 180 x 10 mm maximum.
Panels: 180 x 180 x 10 mm maximum, three panels with local origins.
Master placement: X = 0, 180, 360 mm.
Decorative region: 0.96 mm; substrate: 9.04 mm.
Physical relief: 0.12 and 0.24 mm recessed terraces.
Quadratic B-spline rounded material boundaries; no image decal required.
Colour-labelled complementary CAD bodies. No palette or CAD changes in
this documentation revision.

PRINTING / BAMBU STUDIO
1. Extract the full ZIP. Print Panel_1, Panel_2 and Panel_3 separately;
   MasterPanel is an assembled reference, not an A1 mini print plate.
2. Import STEP as a multipart object and assign filament by colour prefix.
   If an OBJ/MTL export is present, keep the MTL next to its OBJ and import
   the OBJ; inspect the detected colours and map them to the four PLA Wood
   filament profiles. OBJ is a triangulated mesh, not editable spline CAD.
   A standard 3MF, if present, is geometry with material data, not a sliced
   Bambu printer project. Confirm that all four colours are retained.
3. Start with the manufacturer's PLA Wood profile and drying instructions.
   Trial settings: 0.12 mm layer height, 0.42 mm top line width, Arachne,
   25-30 mm/s top speed, monotonic lines aligned to the grain, ironing OFF.
   These settings are experimental, not a certified production profile.
4. Slice and inspect all decorative layers for missed thin regions,
   incorrect colour mapping, gaps, unexpected repairs and purge artefacts.
5. Full panels occupy the nominal A1 mini bed area. Check usable print
   boundaries, prime tower, brim, startup clearance and purge behaviour.
   Do not bypass printer safety or boundary checks. Use a smaller coupon
   if full-size slicing or adhesion cannot be verified.
6. Validate a physical sample in neutral daylight before printing all nine
   panels. Use the same filament batches and settings across each set.

LIMITATIONS
Four discrete filament colours do not reproduce continuous optical tone.
Relief is stepped in Z. Minimum printable local width is not guaranteed
at every tapered grain feature. CAD checks do not establish printability.
Bambu Studio slicing, AMS mapping, actual finish and physical print
quality still require user-side verification.

SET-SPECIFIC DATA: A_Golden_Slab
A_Golden_Slab V3
540 x 180 x 10 mm master; 3 x 180 x 180 x 10 mm panels. Four colour prefixes; base 9.04 mm; relief 0.12/0.24 mm. True quadratic B-spline corner rounding on shared curves, directional gap closing. Counts [[54, 89, 115, 7], [52, 115, 160, 26], [47, 71, 102, 76]]; spline chains [264, 352, 295]. Individual solids validated; area totals checked. Slicing and physical print not validated. Minimum local width not guaranteed; check prime tower clearance.

Mesh export: 0.035 mm linear and 0.25 rad angular deflection, per-solid vertex welding at six decimals. OBJ and 3MF contain actual material-body meshes; internal contact faces retained. Mesh edge-incidence test results below. This is not a slicer or self-intersection test.
[
  {
    "panel": 1,
    "solids": 266,
    "triangles": 668434,
    "closed_edge_failures": [],
    "counts": {
      "OCHRE_YELLOW": 116,
      "BLACK_WALNUT": 54,
      "CLAY_BROWN": 89,
      "WHITE_OAK": 7
    }
  },
  {
    "panel": 2,
    "solids": 354,
    "triangles": 947120,
    "closed_edge_failures": [
      "OCHRE_YELLOW_0003_Z1000"
    ],
    "counts": {
      "OCHRE_YELLOW": 161,
      "BLACK_WALNUT": 52,
      "CLAY_BROWN": 115,
      "WHITE_OAK": 26
    }
  },
  {
    "panel": 3,
    "solids": 297,
    "triangles": 770988,
    "closed_edge_failures": [],
    "counts": {
      "OCHRE_YELLOW": 103,
      "BLACK_WALNUT": 47,
      "CLAY_BROWN": 71,
      "WHITE_OAK": 76
    }
  }
]
