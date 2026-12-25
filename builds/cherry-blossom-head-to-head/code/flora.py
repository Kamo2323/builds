from core import *
from botany import cluster,frond,vine
random.seed(320)
def lantern(m,p,r,c=scarlet,n=12):
 x,y,z=p
 m.lathe(p,[(r*u,r*v) for u,v in [(.53,-1.34),(.8,-1.12),(.99,-.67),(1,0),(.99,.67),(.8,1.12),(.53,1.34)]],c,n)
 for s in [-1,1]:
  m.cyl((x,y,z+s*1.39*r),.59*r,.21*r,ink,n)
  m.cyl((x,y,z+s*1.28*r),.665*r,.082*r,gold,n)
  if n>=12:
   for a in [.42,.75,1.04]:m.cyl((x,y,z+s*a*r),r*(1.015-max(0,a-.66)*.42),.037*r,brass,n)
 m.cyl((x,y,z-1.82*r),.103*r,.77*r,gold,6)
 m.lathe((x,y,z-2.16*r),[(.15*r,-.42*r),(.065*r,.22*r)],red,8)
def blossom(m,p,r,R):
 p=V(p);mc=pick(pink[1:]);s=ri(0,5)
 for j,(a,b) in enumerate(circle(5)):
  u=R@V((a,b,0))*r;v=R@V((-b,a,0))*r;w=R@Z*r
  i=len(m.v)
  m.v.extend([p,p+.57*u-.39*v+.16*w,p+.94*u-.24*v+.32*w,p+.87*u+.3*w,p+.94*u+.24*v+.32*w,p+.57*u+.39*v+.16*w,p+.45*u+.04*w])
  for f in [(0,1,6),(1,2,3,6),(3,4,5,6),(5,0,6)]:m.face(tuple(i+k for k in f),mc if len(f)==4 else pink[4],True)
 m.ball(p+R@Z*.11*r,r*.165,gold,6)
def spray(kind,fine=False):
 m=Batch()
 for j in range(24):
  a=U(0,tau);r=U(.12,.96)
  p=V((r*cos(a),r*sin(a),U(-.45,.46)*sqrt(1-r*r)))
  if j%3==0:p.z-=.18
  m.tube([(.01,0,-.55),p*.64-Z*.14,p],[.041,.023,.004],bark,5)
  col=pick(pink[:2] if p.z<-.21 else pink[1:]) if kind else pick(leaf)
  for k in range(6):
   q=p+V((U(-.23,.23),U(-.23,.23),U(-.15,.17)))
   rad=U(.12,.245)
   if not fine:m.ball(q,(rad,rad*U(.63,1.37),rad*U(.59,.9)),col if k<4 else pick(pink if kind else leaf),6)
   for l in range(9 if fine else 3):
    R=Euler((U(-2,2),U(-2,2),U(0,6))).to_matrix()
    w=q+R@Z*rad*.82
    if fine:blossom(m,w,rad*U(.48,.88),R)
    else:
     a=R@X*rad*.75;b=R@Y*rad*.51
     m.quad(w-a,w+b,w+a,w-b,pick(pink if kind else leaf))
 return m.build('Somei Yoshino' if kind else 'Azalea')
sprays={k:[spray(k) for j in range(3)] for k in [0,1]}
fine=[cluster() for j in range(2)]
def bush(p,r,kind=0,detail=False):
 return put(pick(fine if detail else sprays[kind]),p,(r,r*U(.78,1.13),r*U(.72,1.19)),U(0,tau))
def small(k):
 m=Batch()
 m.tube([(0,0,0),(.17,.04,1.6),(-.21,0,2.4),(0,.2,3.8)],[.39,.31,.22,.11],bark)
 for j in range(16):
  a=U(0,tau);r=U(.7,3)
  p=V((r*cos(a),r*sin(a),U(4.5,6.45)-.61*r))
  m.tube([(0,0,1.36),p*.63+V((.15,-.1,.37)),p],[.14,.11,.031],bark,5)
  for q in range(13):
   x=p+V((U(-1,1),U(-1,1),U(-.61,.61)))
   R=U(.32,.75)
   m.ball(x,(R*.62,R*.59,R*.51),pick((pink[1:] if p.z>3.9 else pink) if k else leaf),6)
   for i in range(46):
    A=Euler((U(-3,3),U(-3,3),U(0,6))).to_matrix()
    y=x+A@Z*R*U(.57,1.23);u=A@X*R*.303;v=A@Y*R*.235;m.quad(y-u,y+v,y+u,y-v,pick(pink if k else leaf))
 return m.build('Cherry' if k else 'Camphor')
trees=[[small(k) for j in range(4)] for k in (0,1)]
def tree(p,r,k=1):put(pick(trees[k]),p,r,U(0,tau))
def main_tree():
 random.seed(588)
 m=Batch()
 def limb(ps,rs,detail=0):
  ps=list(map(V,ps));points=[];radii=[]
  for a,b,r,s in zip(ps,ps[1:],rs,rs[1:]):
   for j in range(4):
    u=j*.25;points.append(a.lerp(b,u)+V((U(-1,1),U(-1,1),U(-1,1)))*min(r,s)*.113*sin(pi*u));radii.append((1-u)*r+u*s)
  points.append(ps[-1]);radii.append(rs[-1])
  m.tube(points,radii,bark,14 if detail else 7)
  if detail:
   for i in range(detail):
    rand=U(0,tau)
    def offset(k,p):
     ang=i*tau/detail+sin(rand+k*.48)*.128+k*.097
     return p+V((cos(ang),sin(ang),0))*radii[k]*.94
    m.tube([offset(k,p) for k,p in enumerate(points)],[q*U(.083,.218) for q in radii],bark,7)
 limb([(1,40,-3),(0,40,6),(3,40,16),(2,40,24),(-1,41,33),(-2,43,41),(2,45,54),(1,42,64),(-3,40,76),(0,44,88)],[19,12,9.3,9.6,8.5,7.5,6.9,5.8,4,1],29)
 for j,(a,b) in enumerate(circle(19)):
  q=V((a,b,0));c=V((0,40,0))
  limb([c+q*7+Z*U(5,20),c+q*10+Z*6,c+q*16+Z*3,c+q*U(21,29)-Z*1.6],[3.1,3.6,1.8,.22],6)
 for i in range(23):
  a=i*2.399;u=V((cos(a),sin(a),0));v=Z.cross(u)
  h=U(27,52) if i<15 else U(50,66);base=V((0,42,h));length=U(38,61) if i<15 else U(12,35)
  if u.y<-.31 and abs(u.x)<.81:
   u=V((.81 if u.x>=0 else -.95,-.41 if u.x>=0 else -.255,0));v=Z.cross(u)
  mid=base+u*length*.46+Z*U(9,17)+v*U(-6,6)
  end=base+u*length+Z*(U(62,81)-h if i<15 else U(83,97)-h)
  limb([base,base+u*9+Z*4,mid,mid.lerp(end,.6)+v*U(-5,5)-Z*3,end],[4.5,3.96,2.78,1.7,.58],6)
  for k in range(9):
   t=U(.02,1);p=mid.lerp(end,t)
   goal=p+u*U(1,12)+v*U(-13,13)+Z*U(3,14)
   if (goal.y<33 and abs(goal.x+4)<11) or (p.y<29 and abs(p.x+5)<6):continue
   limb([p-Z,end.lerp(p,.85)+Z*2,(p+goal)*.5+V((1,1,-1.6)),goal],[1.3,1.17,.77,.24])
   for l in range(6):
    q=goal+V((U(-7,7),U(-7,7),U(-3,4.6)))
    if q.y<34 and abs(q.x+4)<14:continue
    limb([goal-Z*2,q-Z*.5,q],[.53,.22,.065])
    bush(q,U(4,8),1,abs(q.x+4)<22 and q.y<44)
 # Frame the flight gap with flowering sprays, old side branches and lanterns
 for side in (-1,1):
  for j in range(8):
   z=63+j*4.8+U(-1,1);x=-6+(z-63)*.156
   p=V((x+side*U(4,9),U(23,29),z))
   q=p+V((side*12,8,-3))
   limb([q,q.lerp(p,.52)-Z*1,p],[.94,.61,.094])
   for k in range(6):
    r=p+V((side*U(-1,6),U(-4,3),U(-1.3,2)))
    bush(r,U(1.4,3.45),1,True)
   if j%2:
    m.bar(p,p-Z*4,.034,ink,5);lantern(m,p-Z*4,.67,glow if j==3 else scarlet,16)
 m.done('Mother tree')
main_tree()
