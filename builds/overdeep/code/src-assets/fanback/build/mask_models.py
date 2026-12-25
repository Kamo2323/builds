# small helper sculptures used as masks (gill slots, tongue)
from anatomy import *
def gillcut(info):
    m=Model([('a','add',.01)],warp=(0,0))
    for arc in info['gills']: m.tube('a',gillpath(arc),*GILLR,up=[GILLUP]*7,k=.003,n=20)
    return m
def tongue():
    m=Model([('a','add',.01)]); m.xf=JX
    m.tube('a',[V(0,-.082,-.03),V(0,-.070,.07),V(0,-.060,.17),V(0,-.057,.26),V(0,-.056,.34),V(0,-.050,.385)],[.024,.019,.016,.0135,.0100,.005],[.040,.044,.040,.034,.025,.010],k=.008,mirror=False,n=30); return m
