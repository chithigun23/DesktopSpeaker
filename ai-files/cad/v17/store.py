"""Keeps the finished shapes in the temp folder so every stage does not rebuild them. Key = hash of the sources and the board file."""
import hashlib, json, os, tempfile
from collections import OrderedDict
import cadquery as cq
import params as P, boardstep

def folder():
    h = hashlib.sha1()
    for f in ('params.py', 'model.py', 'boardstep.py'):
        h.update(open(os.path.join(P.HERE, f), 'rb').read())
    h.update(boardstep.key().encode()); h.update(boardstep.mic_key().encode())
    return os.path.join(tempfile.gettempdir(), 'speaker-v17', 'parts-' + h.hexdigest()[:12])

def get():
    import model as M
    d = folder(); idx = os.path.join(d, 'index.json')
    if not os.path.exists(idx):
        os.makedirs(d, exist_ok=True)
        p = M.parts(True); rows = []
        for i, (n, q) in enumerate(p.items()):
            q.shape.exportBrep(os.path.join(d, '%03d.brep' % i)); rows.append([n, q.group, q.col, q.alpha])
        json.dump(dict(rows=rows, screws=M.SCREWS), open(idx, 'w'))
    j = json.load(open(idx)); out = OrderedDict()
    for i, (n, g, c, a) in enumerate(j['rows']):
        out[n] = M.Part(cq.Shape.importBrep(os.path.join(d, '%03d.brep' % i)), g, tuple(c), a)
    return out, j['screws']

if __name__ == '__main__':
    print(len(get()[0]), 'parts in', folder())
