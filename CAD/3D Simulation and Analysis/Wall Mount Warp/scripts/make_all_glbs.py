"""make_all_glbs.py - the GLBs of the wall mounts' warp, each with its model-viewer settings: 12 wireframes and 12 with the colour over the whole surface

  python3 make_all_glbs.py <folder with warp_layers.py's .npz files> <output folder>

Writes NAME.glb (wireframe), NAME_Surface.glb (whole surface) and a NAME.txt for each, sorted into <mount>/<version> folders like CAD/GLTF Files (the 47 settings of the Model Viewer Editor, one "attribute = value" per line). The posters come
from the editor itself: open the GLB together with its .txt there and press "Download Poster + Parameters".
Needs numpy, scipy, cadquery, gmsh and Pillow, and the Inter font for the labels (or change the font path in make_glb.py).
"""
import os, sys
from make_glb import build as wireframe
from make_glb_surface import build as surface
HERE = os.path.dirname(os.path.abspath(__file__)); STEPS = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'Step Files'))
KEYS = """loading reveal camera-orbit camera-target field-of-view min-camera-orbit max-camera-orbit min-field-of-view
max-field-of-view interpolation-decay camera-controls disable-pan disable-tap disable-zoom orbit-sensitivity
zoom-sensitivity pan-sensitivity touch-action interaction-prompt interaction-prompt-style interaction-prompt-threshold
auto-rotate auto-rotate-delay rotation-per-second exposure tone-mapping shadow-intensity shadow-softness
environment-image skybox-image skybox-height autoplay animation-name animation-crossfade-duration variant-name
orientation scale ar ar-modes ar-scale ar-placement ios-src xr-environment alt bounds with-credentials generate-schema""".split()
VIEW = {'camera-orbit': '-28.0deg 44.0deg 0.6500m', 'camera-target': '-0.0090m 0.0080m 0.0550m', 'field-of-view': '30.0deg', 'camera-controls': 'true', 'touch-action': 'pan-y',
        'shadow-intensity': '1', 'shadow-softness': '0', 'autoplay': 'true', 'animation-name': 'Warp 15 times larger'}

npz, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
for mount in ('Thermometer', 'VOC', 'Hygrometer'):
    for version in ('Original', 'Modified'):
        folder = os.path.join(out, mount + ' Mount', version); os.makedirs(folder, exist_ok=True)
        for state, tag, line, words in (('hot', 'Warp_65C_Bed', 'On the 65 °C bed', 'on the 65 °C bed'), ('cold', 'Warp_Cooled_30C', 'Cooled to 30 °C, off the bed', 'after cooling to 30 °C')):
            for look, end in ((wireframe, ''), (surface, '_Surface')):
                name = '%s_Mount_%s_%s%s' % (mount, version, tag, end)
                look(os.path.join(STEPS, '%s_Mount_%s.step' % (mount, version)), os.path.join(npz, '%s_%s.npz' % (mount, version)), state, os.path.join(folder, name + '.glb'), '%s mount, %s' % (mount, version.lower()), line)
                s = dict(VIEW, alt='3D animated model of the %s %s mount, warp %s' % (version.lower(), mount if mount == 'VOC' else mount.lower(), words))
                with open(os.path.join(folder, name + '.txt'), 'w', newline='\n', encoding='utf-8') as fh: fh.write(''.join('%s = %s\n' % (k, s.get(k, 'none')) for k in KEYS))
