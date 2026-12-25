"""4.4 mm socket G-Switch PJ-4R001A-5NGD01, from its drawing, revision A0. Origin as in the footprint: on the axis, front face of the body, z = 0 board top. Nose to +x, KiCad's y turned over. Run: python jack44.py"""
import os
import cadquery as cq
b = cq.Workplane().box(18.7, 8.3, 5.9).translate((-9.35, 0, 3.55)).union(cq.Workplane().box(5, 9.9, 5.9).translate((-13.7, 0, 3.55))).union(cq.Workplane().box(3, 2, .8).translate((-13.7, 0, 6.3))).union(cq.Workplane().box(18.7, 4.6, .7).translate((-9.35, 0, .35)))
b = b.union(cq.Workplane("YZ").center(0, 3.25).circle(3.25).extrude(3.5)).cut(cq.Workplane("YZ", origin=(-16.5, 0, 0)).center(0, 3.25).circle(2.25).extrude(21))
ring = cq.Workplane("YZ", origin=(3.3, 0, 0)).center(0, 3.25).circle(3.2).circle(2.25).extrude(.25)
a = cq.Assembly(name="PJ-4R001A-5NGD01"); a.add(b, name="body", color=cq.Color(.08, .08, .09)); a.add(ring, name="socket", color=cq.Color(.8, .65, .3))
for i, (x, y, u) in enumerate([(x, s * 3.45, 0) for s in (-1, 1) for x in (1.6, 4.3, 7, 9.7)] + [(13.75, -4.25, 0), (13.75, 4.25, 0), (17.5, 2.4, 1), (17.5, -2.4, 1)]):
    a.add(cq.Workplane().box(*((.3, 1) if u else (1, .3)), 2.8).translate((-x, y, -.7)), name=f"pin{i}", color=cq.Color(.8, .7, .4))
n = "G-Switch_PJ-4R001A-5NGD01.step"; a.export(os.path.join(os.path.dirname(os.path.abspath(__file__)), n)); q = a.toCompound().BoundingBox(); print(n, [round(v, 2) for v in (q.xmin, q.xmax, q.ymin, q.ymax, q.zmin, q.zmax)])
