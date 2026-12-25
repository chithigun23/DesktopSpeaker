"""Shaded pictures with VTK. View directions are given as the direction from the model to the camera."""
import os
import numpy as np
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
import cadquery as cq

def poly(shape, tol=.12, ang=.25):
    vs, ts = shape.tessellate(tol, ang)
    if not ts:
        return None
    pts = np.array([v.toTuple() for v in vs]); tri = np.array(ts)
    cells = np.hstack([np.full((len(tri), 1), 3), tri]).astype(np.int64).ravel()
    pd = vtk.vtkPolyData(); p = vtk.vtkPoints(); p.SetData(numpy_to_vtk(pts, deep=1)); pd.SetPoints(p)
    ca = vtk.vtkCellArray(); ca.SetCells(len(tri), numpy_to_vtkIdTypeArray(cells, deep=1)); pd.SetPolys(ca)
    c = vtk.vtkCleanPolyData(); c.SetInputData(pd); n = vtk.vtkPolyDataNormals(); n.SetInputConnection(c.GetOutputPort()); n.SetFeatureAngle(30); n.SplittingOn(); n.Update()
    return n.GetOutput()

def picture(items, path, view, up=(0, 0, 1), size=(1500, 1050), zoom=1.25, cut=None, labels=(), title=None, parallel=False, focus=None):
    """items: [(shape, colour, alpha, offset)]; cut: (point, normal): the half on the side of the normal is removed and capped. focus: (point, height in mm) to look at one spot, parallel only"""
    ren = vtk.vtkRenderer(); ren.SetBackground(1, 1, 1)
    for shape, col, alpha, off in items:
        pd = poly(shape) if isinstance(shape, cq.Shape) else shape
        if pd is None:
            continue
        srcs = [(pd, col)]
        if cut:
            pl = vtk.vtkPlane(); pl.SetOrigin(*cut[0]); pl.SetNormal(*[-c for c in cut[1]])
            clean = vtk.vtkCleanPolyData(); clean.SetInputData(pd); clean.Update()
            pc = vtk.vtkPlaneCollection(); pc.AddItem(pl)
            cl = vtk.vtkClipClosedSurface(); cl.SetInputData(clean.GetOutput()); cl.SetClippingPlanes(pc); cl.SetActivePlaneId(0)
            cl.SetScalarModeToColors(); cl.SetBaseColor(*col); cl.SetClipColor(*[min(1, .45 * c + .5) for c in col]); cl.SetActivePlaneColor(*[min(1, .45 * c + .5) for c in col])
            n = vtk.vtkPolyDataNormals(); n.SetInputConnection(cl.GetOutputPort()); n.SetFeatureAngle(30); n.Update(); srcs = [(n.GetOutput(), None)]
        for q, c in srcs:
            if q.GetNumberOfCells() == 0:
                continue
            m = vtk.vtkPolyDataMapper(); m.SetInputData(q)
            a = vtk.vtkActor(); a.SetMapper(m); a.SetPosition(*off)
            if c is None:
                m.SetScalarModeToUseCellData(); m.ScalarVisibilityOn()
            else:
                m.ScalarVisibilityOff(); a.GetProperty().SetColor(*c)
            pr = a.GetProperty(); pr.SetOpacity(alpha); pr.SetAmbient(.30); pr.SetDiffuse(.72); pr.SetSpecular(.12); pr.SetSpecularPower(20)
            ren.AddActor(a)
            fe = vtk.vtkFeatureEdges(); fe.SetInputData(q); fe.SetFeatureAngle(35); fe.BoundaryEdgesOff(); fe.NonManifoldEdgesOff(); fe.ColoringOff()
            em = vtk.vtkPolyDataMapper(); em.SetInputConnection(fe.GetOutputPort()); em.ScalarVisibilityOff()
            ea = vtk.vtkActor(); ea.SetMapper(em); ea.SetPosition(*off); ea.GetProperty().SetColor(.05, .05, .06); ea.GetProperty().SetLineWidth(1.1); ea.GetProperty().SetOpacity(min(1, alpha + .2) * .7)
            ren.AddActor(ea)
    for text, pos, at in labels:
        ln = vtk.vtkLineSource(); ln.SetPoint1(*pos); ln.SetPoint2(*at); lm = vtk.vtkPolyDataMapper(); lm.SetInputConnection(ln.GetOutputPort())
        la = vtk.vtkActor(); la.SetMapper(lm); la.GetProperty().SetColor(.75, .1, .1); la.GetProperty().SetLineWidth(2); la.GetProperty().LightingOff(); ren.AddActor(la)
        t = vtk.vtkBillboardTextActor3D(); t.SetInput(text); t.SetPosition(*pos)
        tp = t.GetTextProperty(); tp.SetFontSize(21); tp.SetColor(.1, .1, .12); tp.SetBackgroundColor(1, 1, 1); tp.SetBackgroundOpacity(.85); tp.SetJustificationToCentered(); tp.SetVerticalJustificationToCentered()
        g = np.array(at, float) - np.array(pos, float); vv = np.array(view, float); rt = np.cross(-vv, np.array(up, float)); rt /= np.linalg.norm(rt); uu = np.cross(rt, -vv); uu /= np.linalg.norm(uu)
        if abs(g @ rt) > abs(g @ uu):                # the line leaves from the end of the text, not through it
            tp.SetJustificationToRight() if g @ rt > 0 else tp.SetJustificationToLeft()
        else:
            tp.SetVerticalJustificationToTop() if g @ uu > 0 else tp.SetVerticalJustificationToBottom()
        ren.AddActor(t)
    if title:
        t = vtk.vtkTextActor(); t.SetInput(title); t.GetTextProperty().SetFontSize(26); t.GetTextProperty().SetColor(.1, .1, .12); t.SetPosition(24, size[1] - 46); ren.AddActor2D(t)
    b = ren.ComputeVisiblePropBounds(); c = [(b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2]
    cam = ren.GetActiveCamera(); cam.SetFocalPoint(*c); v = np.array(view, float); v /= np.linalg.norm(v); cam.SetPosition(*(np.array(c) + 700 * v)); cam.SetViewUp(*up)
    cam.SetViewAngle(22)
    if parallel:
        cam.ParallelProjectionOn()
    ren.ResetCamera(); cam.Zoom(zoom)
    if focus:
        cam.SetFocalPoint(*focus[0]); cam.SetPosition(*(np.array(focus[0], float) + 700 * v)); cam.SetParallelScale(focus[1] / 2)
    lk = vtk.vtkLightKit(); lk.SetKeyLightIntensity(.95); lk.AddLightsToRenderer(ren)
    w = vtk.vtkRenderWindow(); w.SetOffScreenRendering(1); w.SetMultiSamples(8); w.SetSize(*size); w.AddRenderer(ren); ren.SetUseDepthPeeling(1); w.SetAlphaBitPlanes(1); ren.ResetCameraClippingRange(); w.Render()
    f = vtk.vtkWindowToImageFilter(); f.SetInput(w); f.ReadFrontBufferOff(); f.Update()
    pw = vtk.vtkPNGWriter(); pw.SetFileName(path); pw.SetInputConnection(f.GetOutputPort()); pw.Write()
