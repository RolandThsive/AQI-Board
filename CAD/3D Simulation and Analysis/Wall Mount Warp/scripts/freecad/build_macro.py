"""build_macro.py - puts the load sheet into the FreeCAD macro

  python3 build_macro.py      reads ../../freecad/load_sheet.json, writes ../../freecad/WallMount_Warp_FEM.FCMacro
"""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', '..', 'freecad')
TESTED = ("Tested headless on Linux with FreeCAD 26.3.0 (development build, all 12 analyses) and the stable FreeCAD 1.1.3 (4 of them),\n"
          "with the same lifts. Not tried with 1.0 or on Windows yet.")
sheet = json.load(open(os.path.join(OUT, 'load_sheet.json'))); text = open(os.path.join(HERE, 'WallMount_Warp_FEM_template.py'), encoding='utf-8').read()
for key, value in {'@LEG@': '%g' % sheet['corner_leg_mm'], '@NSLAB@': str(len(sheet['slab_heights_mm']) - 1), '@TESTED@': TESTED, '@MESHMAX@': '6.0', '@MESHCORNER@': '4.0', '@JSON@': json.dumps(sheet, separators=(',', ':'))}.items():
    text = text.replace(key, value)
assert not re.findall('@[A-Z]+@', text)
open(os.path.join(OUT, 'WallMount_Warp_FEM.FCMacro'), 'w', encoding='utf-8').write(text); print('WallMount_Warp_FEM.FCMacro written,', len(text), 'characters')
