# Crosswind lifts crystals from the shore. Drag and gravity sort them by size.
def drift():
    r=np.random.default_rng(5155)
    pt=[]
    for i in range(83):
        x=r.uniform(-20,17);y=r.uniform(2,27)
        if abs(x)<1.9:continue
        for j in range(190):
            a=r.normal()
            pt.append((x+a*.97,y+r.normal()*.126+a*.067,.007+r.exponential(.029)))
    points=np.array(pt)
    base=r.uniform(.0015,.0085,len(pt))
    dust=particles('Crystals',points,base,white)
    for f in [0,80,160,240,278,301]:
        t=f/30
        dust.location=(t*.92,-.108*t,.016*sin(t))
        dust.keyframe_insert('location',frame=f)
    dust.hide_render=False;dust.keyframe_insert('hide_render',frame=278)
    dust.hide_render=True;dust.keyframe_insert('hide_render',frame=279)
drift()
# The boots become visible when the walker leans over the fracture.
for part in walkbody.children:
    if part.name.startswith(('Boot','Gaiter','Joint')) and part.location.z<.4:
        if part.name.startswith('Joint') and max(pt.co.z for spline in part.data.splines for pt in spline.points)>.39:continue
        part.visible_camera=True
for f in range(203,291):
    t=f/30;pt,(yaw,tilt,roll)=camera(t)
    walkbody.location=(pt[0],pt[1]-.063,0)
    walkbody.keyframe_insert('location',frame=f)
toe=light('Lantern pool','POINT',(-.4,10.6,.76),17,(1,.46,.17),.1)
for f,power in [(0,0),(221,0),(253,4),(268,5),(278,0)]:
    toe.data.energy=power;toe.data.keyframe_insert('energy',frame=f)
def flock():
    gen=random.Random(812)
    for j in range(22):
        body=obj('Tern')
        ox=gen.uniform(-6,6);oz=gen.uniform(-2.2,2.4)
        oy=gen.uniform(0,14)
        factor=gen.uniform(.56,1.08)
        body.scale=(factor,)*3
        v=[(-.38,0,0),(.31,.095,.03),(.44,0,.053),(.21,-.117,.03),(-.38,0,-.071)]
        mesh('Body',v,[(0,1,2,3),(1,4,3)],[ash],parent=body)
        for f in range(0,311,5):
            t=f/30
            body.location=(-44+13*t+ox,65+oy-1.6*t,7+oz+.97*sin(t*.9+ox)+.47*t)
            body.rotation_euler=(.11*sin(t*2+oy),-.04,.13*sin(t+oy))
            body.keyframe_insert('location',frame=f);body.keyframe_insert('rotation_euler',frame=f)
        for side in (-1,1):
            wing=mesh('Wing',[(.23,0,0),(.13,side*.44,.07),(-.26,side*.88,-.069),(-.12,side*.39,.013),(-.16,0,0)],[(0,1,3,4),(1,2,3)],[ash],parent=body)
            for f in range(0,300,3):
                t=f/30
                wing.rotation_euler.x=side*(.14+.66*sin(18*t+oz*6)*ease((sin(3*t+ox)+.4)*1.3))
                wing.keyframe_insert('rotation_euler',frame=f)
flock()
