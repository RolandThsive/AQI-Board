"""make_pictures.py - the report's pictures 01 to 03 from the tables in ../data and the shapes of warp_layers.py

  python3 make_pictures.py <output folder> [<folder with warp_layers.py's .npz files>]      without the second folder: 02 and 03 only

Needs numpy, pandas, matplotlib and, for 01, scipy. Picture 04 is a screenshot of ../paraview/open_in_paraview.py.
"""
import os, sys
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.colors import LinearSegmentedColormap
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '..', 'data'); OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); read = lambda n: pd.read_csv(os.path.join(DATA, n + '.csv'))
MOUNTS = ('Thermometer', 'VOC', 'Hygrometer'); DASH = dict(zip(MOUNTS, ('-', (0, (5, 2)), (0, (1.5, 1.5))))); ORIGINAL, MODIFIED = '#C2410C', '#1D6FA5'
LIFT = LinearSegmentedColormap.from_list('lift', ['#d5d1c8', '#f0cf86', '#ee9c47', '#d85a32', '#a0222d', '#560e2e'])
plt.rcParams.update({'font.size': 11, 'axes.titlesize': 11, 'axes.titlelocation': 'left', 'axes.labelsize': 11, 'legend.fontsize': 10, 'xtick.labelsize': 9, 'ytick.labelsize': 9, 'axes.spines.top': False, 'axes.spines.right': False, 'legend.frameon': False, 'savefig.dpi': 200, 'savefig.bbox': 'tight'})
def rules(a): a.yaxis.grid(True, color='#e6e6e6', lw=.7); a.set_axisbelow(True)

# 01: height of the whole front face, twelve maps
if len(sys.argv) > 2:
    from make_glb import Warp
    fig, ax = plt.subplots(3, 4, figsize=(10.4, 8.1), layout='constrained')
    for i, n in enumerate(MOUNTS):
        for j, (v, st, head) in enumerate((('Original', 'hot', 'Original, on the 65 °C bed'), ('Original', 'cold', 'Original, cooled to 30 °C'), ('Modified', 'hot', 'Modified, on the 65 °C bed'), ('Modified', 'cold', 'Modified, cooled to 30 °C'))):
            a = ax[i, j]; f = os.path.join(sys.argv[2], '%s_%s.npz' % (n, v)); w = Warp(f, st); z = np.where(np.load(f)['solid'].reshape(w.U.shape[:2]), w.U[..., 2], np.nan); q = {k: '%.2f' % max(x, 0) for k, x in w.places().items()}
            im = a.pcolormesh(w.xl, w.zl, np.clip(z.T, 0, None), cmap=LIFT, vmin=0, vmax=1.2, shading='gouraud', rasterized=True)
            for k, x, y, ha, va in (('TL', 0, 185, 'left', 'bottom'), ('TR', 180, 185, 'right', 'bottom'), ('BL', 0, -5, 'left', 'top'), ('BR', 180, -5, 'right', 'top'), ('top', 90, 185, 'center', 'bottom'), ('bottom', 90, -5, 'center', 'top')): a.text(x, y, q[k], ha=ha, va=va, fontsize=9)
            a.text(-6, 90, q['left'], ha='right', va='center', fontsize=9, rotation=90); a.text(186, 90, q['right'], ha='left', va='center', fontsize=9, rotation=90)
            a.set(aspect='equal', xlim=(-22, 202), ylim=(-22, 202), xticks=[], yticks=[]); [s.set_visible(False) for s in a.spines.values()]
            if i == 0: a.set_title(head, loc='center')
            if j == 0: a.set_ylabel(n)
    cb = fig.colorbar(im, ax=ax, location='bottom', shrink=.5, aspect=40, pad=.02, ticks=[0, .2, .4, .6, .8, 1., 1.2]); cb.set_label('Lift of the front face, mm'); cb.outline.set_visible(False); fig.savefig(os.path.join(OUT, '01_lift_maps.png')); plt.close(fig)

# 02: all four sides, walking clockwise round the plate from its top left corner
s = read('side_profiles'); fig, ax = plt.subplots(2, 1, figsize=(9.6, 5.8), sharex=True, sharey=True, layout='constrained')
for a, st, t in ((ax[0], 'Bed65', 'On the 65 °C bed, print just finished'), (ax[1], 'Cooled30', 'Cooled to 30 °C, off the bed, lying on a flat table')):
    for v, c in (('Original', ORIGINAL), ('Modified', MODIFIED)):
        for n in MOUNTS:
            x, y = [], []
            for k, (side, back) in enumerate((('top', False), ('right', True), ('bottom', True), ('left', False))):
                q = s[(s.plate == n) & (s.version == v) & (s.state == st) & (s.side == side)]; d = q.distance_from_left_or_bottom_corner_mm.to_numpy(float); w = q.lift_mm.to_numpy(float); x += list(180 * k + (180 - d[::-1] if back else d)); y += list(w[::-1] if back else w)
            a.plot(x, y, color=c, ls=DASH[n], lw=1.5)
    for x in range(0, 721, 180): a.axvline(x, color='#d4d4d4', lw=.8, zorder=0)
    for x, w in ((90, 'top side'), (270, 'right side'), (450, 'bottom side'), (630, 'left side')): a.text(x, 1.24, w, ha='center', va='center', fontsize=10)
    a.set(title=t, ylabel='Lift, mm', ylim=(-.04, 1.32), xlim=(-8, 728)); rules(a)
ax[1].set_xticks(range(0, 721, 60)); ax[1].set_xlabel('Distance round the plate, clockwise from the top left corner, mm')
fig.legend(handles=[Line2D([], [], color=ORIGINAL, lw=2.4, label='Original'), Line2D([], [], color=MODIFIED, lw=2.4, label='Modified')] + [Line2D([], [], color='#444', ls=DASH[n], lw=1.5, label=n) for n in MOUNTS], loc='outside lower center', ncols=5); fig.savefig(os.path.join(OUT, '02_all_four_sides.png')); plt.close(fig)

# 03: pull on the bed and lift of the corners while the plate grows
p, h, l = read('pull_by_height'), read('lift_by_height'), read('lifts'); corner = [k + ' corner_mm' for k in ('top left', 'top right', 'bottom left', 'bottom right')]; fig, ax = plt.subplots(1, 2, figsize=(9.6, 4.0), layout='constrained'); a, b = ax
for n in MOUNTS:
    o = p[(p.plate == n) & (p.version == 'Original')]; H = o.printed_height_mm.to_numpy(float); y = o['highest pull at the corners_MPa'].to_numpy(float); a.plot(H[H < 5.01], y[H < 5.01], color=ORIGINAL, lw=1.8); a.plot(H[H > 4.99], y[H > 4.99], color=ORIGINAL, lw=1.4, ls=(0, (1.5, 1.5)))
    m = p[(p.plate == n) & (p.version == 'Modified')]; a.plot(m.printed_height_mm, m['highest pull along the outline_MPa'], color=MODIFIED, lw=1.8)
    q = h[(h.plate == n) & (h.version == 'Original')]; b.plot(q.printed_height_mm, q[corner].max(axis=1), color=ORIGINAL, ls=DASH[n], lw=1.8, label=n); b.plot([7.75], [l[(l.plate == n) & (l.version == 'Original') & (l.state == 'Cooled30')][corner].to_numpy(float).max()], 'o', color='#7A8FA6', ms=7, zorder=4)
line = dict(arrowstyle='-', color='#666', lw=.8); a.plot([5], [4.31], 'o', color=ORIGINAL, ms=7, zorder=5); a.annotate('corners let go\nat 5 mm, 4.3 MPa', (5, 4.31), xytext=(2.0, 5.6), fontsize=10, ha='center', arrowprops=dict(line, shrinkB=5))
for x, y, t, c in ((6.55, 8.35, 'if still held', ORIGINAL), (3.0, 2.45, 'original,\ncorners', ORIGINAL), (7.12, .52, 'modified,\nhighest along the outline', MODIFIED)): a.text(x, y, t, color=c, fontsize=10, ha='right', va='center')
a.set(xlim=(0, 7.3), ylim=(-.15, 9), xlabel='Printed height, mm', ylabel='Pull on the bed, MPa', title='Pull that has to be held by the bed'); rules(a)
b.annotate('after cooling\nto 30 °C,\noff the bed', (7.75, .855), xytext=(7.98, .42), fontsize=10, ha='right', va='center', arrowprops=dict(line, shrinkB=6)); b.plot([7, 7], [1.19, 1.3], color='#9a9a9a', lw=.8); b.text(6.93, 1.25, 'print done', fontsize=10, ha='right', va='center', color='#6B6B6B')
b.set(xlim=(0, 8.1), ylim=(-.03, 1.32), xticks=range(8), xlabel='Printed height, mm', ylabel='Highest corner, mm', title='Lift of the original plates’ corners'); b.legend(loc='upper left'); rules(b); fig.savefig(os.path.join(OUT, '03_while_printing.png')); plt.close(fig)
