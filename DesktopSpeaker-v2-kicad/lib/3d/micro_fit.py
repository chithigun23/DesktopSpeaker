"""Micro-Fit 3.0 right-angle headers. Origin = pin 1, pins along +x, mating face at y=+8.92 (KiCad file y=-8.92), z=0 = board top.
Profile (4.37 body height per row, 3.20 tails, 9.90 depth, 4.32 peg, 2.6 cavities, 2.4 mm to the pin row) from Molex SD-43045-001 rev H1 and SD-43650-001 rev D8 (latch: 1.40 on the dual row, 1.20 on the single row). Run: python micro_fit.py"""
import os
import cadquery as cq
BLACK=cq.Color(.09,.09,.10); TIN=cq.Color(.50,.50,.52); P=3.0
def box(x0,x1,y0,y1,z0,z1): return cq.Workplane().box(x1-x0,y1-y0,z1-z0,centered=False).translate((x0,y0,z0))
def pin(x,yt,z):
    l=box(x-.32,x+.32,yt-.32,yt+.32,-3.2,z+.32).faces('<Z').edges().chamfer(.3,.17)
    return l.union(box(x-.32,x+.32,yt-.32,7.42,z-.32,z+.32))
def header(name,n,rows,x0,yr,pegs):
    x1=P*(n-1)-x0; yf=8.92; top=4.37+P*(rows-1); xc=P*(n-1)/2; la=1.4 if rows==2 else 1.2
    h=box(x0,x1,yr,yf,.6,top).union(box(x0,x0+1,yr,yf,0,.6)).union(box(x1-1,x1,yr,yf,0,.6))
    h=h.cut(cq.Workplane('XY').polyline([(x0-1,yf-2),(x0-1,yf+1),(x0+2,yf+1)]).close().extrude(20))
    h=h.cut(cq.Workplane('XY').polyline([(x1+1,yf-2),(x1+1,yf+1),(x1-2,yf+1)]).close().extrude(20))
    for r in range(rows):
        for i in range(n): h=h.cut(box(i*P-1.3,i*P+1.3,1.6,yf+1,1.1+P*r,3.7+P*r))
    lat=cq.Workplane('YZ',origin=(xc-1.3,0,0)).polyline([(yf-3,top-.01),(yf,top-.01),(yf,top+la),(yf-1.4,top+la)]).close().extrude(2.6)
    h=h.union(lat)
    for px in pegs:
        h=h.union(cq.Workplane(origin=(px,4.32,-2)).circle(1.45).extrude(2.7).cut(box(px-.25,px+.25,2,7,-2.1,-.3)))
    pins=[pin(i*P,-P*r,2.4+P*r) for r in range(rows) for i in range(n)]
    h=h.cut(cq.Workplane().add(cq.Compound.makeCompound([p.val() for p in pins])))
    a=cq.Assembly(name=name); a.add(h,name='housing',color=BLACK)
    for k,p in enumerate(pins,1): a.add(p,name=f'pin{k}',color=TIN)
    a.export(os.path.join(os.path.dirname(os.path.abspath(__file__)),name+'.step')); c=a.toCompound(); b=c.BoundingBox()
    print(name,[round(v,2) for v in(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)],c.isValid(),h.solids().size())
header('Molex_Micro-Fit_43650-0200',2,1,-3.325,-.98,[1.5])
header('Molex_Micro-Fit_43650-0300',3,1,-3.325,-.98,[3.0])
header('Molex_Micro-Fit_43045-0600',3,2,-3.575,-.99,[3.0])
header('Molex_Micro-Fit_43045-0800',4,2,-3.575,-.99,[2.15,6.85])
