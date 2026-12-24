"""Rebuilds the whole v17 enclosure: python ai-files/cad/v17/build.py            (about 8 minutes)
One stage only:                          python ai-files/cad/v17/build.py export
Needs cadquery 2.8, manifold3d, vtk and KiCad 10 (kicad-cli, to export the board; set KICAD_CLI if it is elsewhere)."""
import json, os, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__))
STAGES = [('shapes', ['store.py']), ('export', ['export.py']), ('overlaps', ['check.py', 'overlaps']), ('clearances', ['check.py', 'clear']), ('volumes', ['check.py', 'rest']), ('insertion', ['insertion.py']), ('pictures', ['pictures.py'])]
want = sys.argv[1:]
sys.path.insert(0, H); sys.dont_write_bytecode = True; os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
import boardstep
if not os.environ.get(boardstep.PIN):
    os.environ[boardstep.PIN] = boardstep.export()
print('board export used by every stage:', os.environ[boardstep.PIN], 'key', boardstep.key(), flush=True)
for n, a in STAGES:
    if want and n not in want:
        continue
    t = time.time(); print('==', n, flush=True); subprocess.run([sys.executable] + a, cwd=H, check=True); print('== %s done in %.0f s' % (n, time.time() - t), flush=True)
if not want or 'insertion' in want or 'overlaps' in want:
    c = json.load(open(os.path.join(H, 'out', 'check.json'))); i = json.load(open(os.path.join(H, 'out', 'insertion.json')))
    bad = len(c['overlaps']['unintended']) + len(c['overlaps']['wire_room']) + sum(not m['ok'] for m in i['moves']) + sum(not a['ok'] for a in i['access'])
    if i['control']['ok']:
        bad += 1; print('the control test did not collide: the insertion check is not trustworthy')
    if bad:
        sys.exit('FAILED: %d problems, see out/check.json and out/insertion.json' % bad)
    print('PASSED: 0 unintended overlaps, all assembly paths free, all screws reachable')
