"""STEP of the assembly, STEP and STL of every printed part. STL files are turned the way they are printed, standing on z = 0."""
import os, time
import cadquery as cq
import params as P, model as M, store
V = cq.Vector
TURN = dict(Shell=((1, 0, 0), 180), Plate_side=((0, 1, 0), -90), Plate_rear=((1, 0, 0), 90), Button_pusher=((1, 0, 0), -90), Grille=((1, 0, 0), -90), Pack_gland_TPU=((1, 0, 0), 180), Knob=((1, 0, 0), 180))
if __name__ == '__main__':
    t = time.time(); p, _ = store.get()
    for d in ('step', 'stl'):
        os.makedirs(os.path.join(P.HERE, d), exist_ok=True)
    for n in M.PRINTED:
        s = p[n].shape; f = n.replace('Foot_1', 'Foot_x4').replace('Knob', 'Knob_optional')
        s.exportStep(os.path.join(P.HERE, 'step', f + '.step'))
        if n in TURN:
            s = s.rotate(V(), V(*TURN[n][0]), TURN[n][1])
        b = s.BoundingBox(); s = s.translate(V(-b.center.x, -b.center.y, -b.zmin)); s.exportStl(os.path.join(P.HERE, 'stl', f + '.stl'), .05, .2)
    a = cq.Assembly(name='DesktopSpeaker_v17')
    for n, q in p.items():
        if n.startswith('Bend_'):
            continue
        if q.group == 'board' and n != 'PCB':
            b = q.shape.BoundingBox()
            if b.xlen * b.ylen * b.zlen < 60 or b.zlen < 1.2:
                continue                          # small chips are left out to keep the file small; the checks use them all
        a.add(q.shape, name=n, color=cq.Color(*q.col, q.alpha))
    f = os.path.join(P.HERE, 'step', 'DesktopSpeaker_v17_assembly.step'); a.export(f)
    print('assembly %.1f MB, %d parts' % (os.path.getsize(f) / 1e6, len(a.children)), round(time.time() - t, 1), 's')
