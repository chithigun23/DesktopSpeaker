"""Exports the real board with kicad-cli (only when it changed) and returns its solids in the speaker frame."""
import os, subprocess, tempfile, hashlib
import cadquery as cq
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ShapeTool
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.TDataStd import TDataStd_Name
from OCP.TopLoc import TopLoc_Location
import params as P

PCB = os.path.join(P.REPO, 'DesktopSpeaker-v2-kicad', 'DesktopSpeaker-v2.kicad_pcb')
CLI = os.environ.get('KICAD_CLI', r'C:\Program Files\KiCad\10.0\bin\kicad-cli.exe')

PIN = 'SPEAKER_BOARD_STEP'       # build.py exports the board once and pins that file here, so all stages check the same board

def key():
    if os.environ.get(PIN):
        return hashlib.sha1(open(os.environ[PIN], 'rb').read()).hexdigest()[:12]
    lib = os.path.join(os.path.dirname(PCB), 'lib', '3d'); h = hashlib.sha1(open(PCB, 'rb').read())
    for f in sorted(os.listdir(lib)):
        h.update(('%s%d' % (f, os.path.getsize(os.path.join(lib, f)))).encode())
    return h.hexdigest()[:12]

def export():
    if os.environ.get(PIN):
        return os.environ[PIN]
    h = key()
    d = os.path.join(tempfile.gettempdir(), 'speaker-v17'); os.makedirs(d, exist_ok=True)
    f = os.path.join(d, 'board-%s.step' % h)
    if not os.path.exists(f):
        subprocess.run([CLI, 'pcb', 'export', 'step', '--force', '--subst-models', '--user-origin', '50x50mm', '--output', f, PCB], check=True, capture_output=True)
    return f

MIC_DIR = os.path.join(P.REPO, 'DesktopSpeaker-mic-kicad')
MIC_PCB = os.path.join(MIC_DIR, 'DesktopSpeaker-mic.kicad_pcb')

def mic_key():
    h = hashlib.sha1(open(MIC_PCB, 'rb').read()); lib = os.path.join(MIC_DIR, 'lib', '3d')
    for f in sorted(os.listdir(lib)):
        h.update(('%s%d' % (f, os.path.getsize(os.path.join(lib, f)))).encode())
    return h.hexdigest()[:12]

def mic_load():
    """solids of the microphone board, corner at 0,0, bare side at z = 0, parts side up, y towards the rear is negative"""
    d = os.path.join(tempfile.gettempdir(), 'speaker-v17'); os.makedirs(d, exist_ok=True); f = os.path.join(d, 'mic-%s.step' % mic_key())
    if not os.path.exists(f):
        subprocess.run([CLI, 'pcb', 'export', 'step', '--force', '--subst-models', '--user-origin', '50x50mm', '--output', f, MIC_PCB], check=True, capture_output=True)
    s = cq.importers.importStep(f).solids().vals(); b = cq.Compound.makeCompound(s).BoundingBox()
    if len(s) < 8 or abs(b.zmin) > .05 or b.zmax < 4:
        raise RuntimeError('the microphone board did not export completely: %d solids, z %.2f to %.2f' % (len(s), b.zmin, b.zmax))
    return s

def _name(l):
    a = TDataStd_Name()
    return a.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(), a) else ''

def load():
    """[(kind, x0,x1,y0,y1,z0,z1 on the board, solid in the speaker frame)]"""
    d = TDocStd_Document(TCollection_ExtendedString('x'))
    r = STEPCAFControl_Reader(); r.SetNameMode(True); r.ReadFile(export()); r.Transfer(d)
    st = XCAFDoc_DocumentTool.ShapeTool_s(d.Main()); fr = TDF_LabelSequence(); st.GetFreeShapes(fr)
    out = []
    def walk(l, loc):
        if XCAFDoc_ShapeTool.IsAssembly_s(l):
            s = TDF_LabelSequence(); XCAFDoc_ShapeTool.GetComponents_s(l, s)
            for i in range(1, s.Length() + 1):
                c = s.Value(i); ref = TDF_Label(); XCAFDoc_ShapeTool.GetReferredShape_s(c, ref)
                walk(ref, loc.Multiplied(XCAFDoc_ShapeTool.GetLocation_s(c)))
        else:
            sh = cq.Shape.cast(XCAFDoc_ShapeTool.GetShape_s(l).Moved(loc))
            if not sh.Solids():
                return
            b = sh.BoundingBox()
            # board x right, y down (rear) -> speaker X right, Y rear: mirror y by turning the board? KiCad exports y up, so y_speaker = BY0 - y_step
            out.append([_name(l), b.xmin, b.xmax, -b.ymax, -b.ymin, b.zmin, b.zmax, sh])
    for i in range(1, fr.Length() + 1):
        walk(fr.Value(i), TopLoc_Location())
    # an unfinished board must not pass the checks by being empty
    near = lambda x, y: any(abs((r[1] + r[2]) / 2 - x) < 8 and abs((r[3] + r[4]) / 2 - y) < 8 and r[6] > 4 and '_PCB' not in r[0] for r in out)
    missing = [n for n, x, y in (('6.35 mm socket', 92.3, 49), ('4.4 mm socket', 93, 35.2), ('3.5 mm socket', 96.5, 63.9), ('aux socket', 85.6, 86.5), ('USB-C', 31, 87), ('encoder', 87.3, 14.7), ('battery header', 5, 19.1), ('rocker header', 12.3, 38.9),
               ('expansion header', 41, 9.2), ('J8', 29.2, 5), ('J6', 53.5, 5), ('J7', 68.5, 5)) if not near(x, y)]
    if missing or not any('_PCB' in r[0] for r in out) or len(out) < 200:
        raise RuntimeError('the exported board is not complete (%d parts, missing: %s). Is it being edited?' % (len(out), missing))
    return out
