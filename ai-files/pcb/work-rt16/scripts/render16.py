#!/usr/bin/env python3
"""render16.py GEO x0 y0 x1 y1 OUT.png [NET,NET,...] [layers=F,B,In2] : region plot for planning hand edits (RT-16).
F.Cu red, B.Cu blue, In2.Cu green (tracks), pads grey with ref-num, vias black rings; highlighted nets drawn yellow on top.
Zone fills: In2 GND light green, In2 other nets light orange, F/B pours faint. Axis in board mm, y down."""
import sys, json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MP, Circle

geo, x0, y0, x1, y1, out = sys.argv[1], *map(float, sys.argv[2:6]), sys.argv[6]
hl = set(sys.argv[7].split(',')) if len(sys.argv) > 7 and sys.argv[7] not in ('', '-') else set()
lay = sys.argv[8].split('=')[1].split(',') if len(sys.argv) > 8 else ['F', 'B', 'In2']
D = json.load(open(geo))


def inside(x, y, m=2):
    return x0 - m <= x <= x1 + m and y0 - m <= y <= y1 + m


w = x1 - x0; h = y1 - y0
import os
SC = float(os.environ.get("RSC", "0.9"))
fig, ax = plt.subplots(figsize=(max(6, w * SC), max(6, h * SC)), dpi=110)
ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_aspect('equal')
PPM = fig.get_size_inches()[0] * 72 / w * 0.9
ax.set_xticks([x0 + i for i in range(int(w) + 1)]); ax.set_yticks([y0 + i for i in range(int(h) + 1)])
ax.tick_params(labelsize=6); ax.grid(True, lw=0.2, color='#bbb')
for z in D['zones']:
    for L, pl in z['fills'].items():
        short = L.replace('.Cu', '')
        if short not in lay or z['teardrop']:
            continue
        if L == 'In2.Cu':
            col = '#cdeccd' if z['net'] == 'GND' else '#f6d9b0'
        elif L == 'F.Cu':
            col = '#f3d0d0' if z['net'] != 'GND' else '#f7e6e6'
        else:
            col = '#d0dcf3' if z['net'] != 'GND' else '#eef2fa'
        for rings in pl:
            if not any(inside(x, y, 20) for x, y in rings[0]):
                continue
            ax.add_patch(MP(rings[0], closed=True, fc=col, ec='none', alpha=0.6, zorder=1))
            for hole in rings[1:]:
                ax.add_patch(MP(hole, closed=True, fc='white', ec='none', alpha=0.9, zorder=1.1))
        if z['net'] != 'GND' and L == 'In2.Cu':
            pass
for p in D['pads']:
    if not inside(p['x'], p['y'], 3):
        continue
    for L, pl in p['poly'].items():
        short = L.replace('.Cu', '')
        if short not in ('F', 'B') or short not in lay:
            continue
        for rings in pl:
            ax.add_patch(MP(rings[0], closed=True, fc='#ffd400' if p['net'] in hl else '#999', ec='k', lw=0.2, alpha=0.9, zorder=3))
    ax.text(p['x'], p['y'], '%s-%s' % (p['ref'], p['num']), fontsize=3.2 * SC / 0.9, ha='center', va='center', zorder=6)
cols = {'F.Cu': '#d22', 'B.Cu': '#24c', 'In2.Cu': '#2a2', 'In1.Cu': '#a2a'}
for t in D['tracks']:
    if t['layer'].replace('.Cu', '') not in lay:
        continue
    if not (inside(t['x1'], t['y1']) or inside(t['x2'], t['y2'])):
        continue
    lw = t['w'] * PPM
    ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=cols.get(t['layer'], 'k'), lw=lw, solid_capstyle='round', alpha=0.75, zorder=4)
    if t['net'] in hl:
        ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color='#ffd400', lw=lw * 0.45, solid_capstyle='round', zorder=5)
for v in D['vias']:
    if inside(v['x'], v['y']):
        ax.add_patch(Circle((v['x'], v['y']), v['d'] / 2, fc='#ffd400' if v['net'] in hl else ('#9c9' if v['net'] == 'GND' else '#555'), ec='k', lw=0.3, zorder=7))
lab = {}
for t in D['tracks']:
    if t['layer'].replace('.Cu', '') in lay and inside((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2, -0.5) and t['net'] != 'GND':
        k = (t['net'], t['layer'])
        if k not in lab and ((t['x1'] - t['x2']) ** 2 + (t['y1'] - t['y2']) ** 2) > 4:
            lab[k] = 1
            ax.text((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2, t['net'].split('/')[-1].replace('Net-(', '')[:14], fontsize=3.5 * SC / 0.9,
                    color=cols.get(t['layer'], 'k'), zorder=8, bbox=dict(fc='white', ec='none', alpha=0.6, pad=0.1))
for a in D['areas']:
    for rings in a['outline']:
        if any(inside(x, y, 5) for x, y in rings[0]):
            ax.add_patch(MP(rings[0], closed=True, fc='none', ec='#f0a', lw=0.5, ls='--', zorder=2))
plt.tight_layout(); plt.savefig(out); print('wrote', out)
