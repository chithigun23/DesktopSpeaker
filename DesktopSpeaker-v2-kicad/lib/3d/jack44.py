"""4.4 mm socket G-Switch GT-3321667P-01, from drawing C-GT03321667P-01 A0. Origin as in the footprint: on the axis, front face of the body, z = 0 board top. Nose to +x, KiCad's y turned over. Run: python jack44.py"""
import os
import cadquery as cq
b = cq.Workplane().box(17, 8.3, 6.5).translate((-8.5, 0, 3.25)).edges("|X and >Z").chamfer(.3)
b = b.union(cq.Workplane("YZ").center(0, 3.25).circle(3.25).extrude(3.5)).cut(cq.Workplane("YZ", origin=(-15.5, 0, 0)).center(0, 3.25).circle(2.25).extrude(20))
for x, y in ((6, 0), (13.5, -1.65)):
    b = b.union(cq.Workplane(origin=(-x, y, -.8)).circle(.5).extrude(.9))
ring = cq.Workplane("YZ", origin=(3.3, 0, 0)).center(0, 3.25).circle(2.7).circle(2.25).extrude(.25)
a = cq.Assembly(name="GT-3321667P-01"); a.add(b, name="body", color=cq.Color(.08, .08, .09)); a.add(ring, name="socket", color=cq.Color(.8, .65, .3))
for i, (x, y) in enumerate([(2.6, 3.25), (5.3, 3.25), (8, 3.25), (3.1, -3.25), (5.8, -3.25), (8.5, -3.25), (11.75, 4.05), (11.75, -4.05), (16.5, 3.45), (16.5, 1.95), (16.5, -1.6), (16.5, -3.45)]):
    a.add(cq.Workplane().box(1, .2, 1.6).translate((-x, -y, -.2)), name=f"pin{i}", color=cq.Color(.8, .7, .4))
n = "G-Switch_GT-3321667P-01.step"; a.export(os.path.join(os.path.dirname(os.path.abspath(__file__)), n)); q = a.toCompound().BoundingBox(); print(n, [round(v, 2) for v in (q.xmin, q.xmax, q.ymin, q.ymax, q.zmin, q.zmax)])
