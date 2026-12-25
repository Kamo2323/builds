from flora import *
def roof(m,p,r,h,c=tile,rich=False):
 # Four curved planes meet at gilded hip ribs
 x,y,z=p
 for side in range(4):
  R=rot(side*pi/2)
  def point(t,u):
   a=r*(1-.88*t)
   return V(p)+R@V((u*a,-a,h*(.12*t+.88*t*t+.24*(abs(u)**3)*(1-t)**2)))
  n=28 if rich else 14
  for i in range(n):
   u=i*2/n-1;v=(i+1)*2/n-1
   for j in range(6):
    t=j/6;s=(j+1)/6
    m.quad(point(t,u),point(t,v),point(s,v),point(s,u),c)
   if rich or i%2==0:
    m.tube([point(j/6,u) for j in range(7)],r*.012,ink if i else gold,6)
    if rich:m.ball(point(0,u),r*.015,brass if i%2 else gold,6)
  m.tube([point(0,u)-Z*.026*r for u in np.linspace(-1,1,17)],.032*r,ink,8)
  m.tube([point(0,u)+Z*.002*r for u in np.linspace(-1,1,17)],.012*r,gold,6)
  m.tube([point(0,u)-Z*.057*r for u in np.linspace(-1,1,17)],.012*r,red,6)
  a=point(0,-1)
  m.tube([point(1,-1),point(.75,-1),point(.5,-1),point(.25,-1),a,a+R@V((-.049*r,-.049*r,.09*r))],[.017*r,.017*r,.017*r,.017*r,.032*r,.003*r],gold)
  if rich:
   m.bar(a,a-Z*.108*r,.006*r,brass)
   m.lathe(a-Z*.122*r,[(.033*r,-.024*r),(.019*r,.018*r),(.006*r,.037*r)],gold,10)
   m.bar(a-Z*.144*r,a-Z*.223*r,.005*r,red)
 m.box((x,y,z-.07*r),(1.6*r,1.6*r,.06*r),dark)
 m.box((x,y,z+h*.97),(.28*r,.28*r,.061*r),gold)
def railing(m,p,w,h,R,clr=red):
 n=ceil(w/(1.32*h))
 def at(u,z):return V(p)+R@V((u*w,0,z*h))
 for a,th,c in [(.15,.077,clr),(.57,.05,clr),(.91,.093,clr),(1,.034,gold)]:
  m.box(at(0,a),(w,.14*h,th*h),c,R)
 for i in range(n+1):
  u=i/n-.5
  m.box(at(u,.5),(.119*h,.126*h,h),clr,R);m.ball(at(u,1.062),.084*h,gold,6)
  if i<n:
   for j in range(1,4):m.box(at(u+j/(4*n),.36),(.055*h,.06*h,h*.4),clr,R)
def pagoda(stories,c,rich=False):
 m=Batch()
 for j in range(stories):
  r=6.9*.83**j;h=r*.61
  z=sum(6.9*.83**i*.83 for i in range(j))
  m.box((0,0,z), (r*1.48,r*1.48,.085*r),dark)
  m.box((0,0,z-.05*r), (r*1.43,r*1.43,.045*r),red)
  m.box((0,0,z+h*.47), (r*1.01,r*1.01,h),rice if rich else cream)
  for i in range(4):
   R=rot(pi*.5*i)
   def q(x,y,k):return R@V((x*r,y*r,z+k*h))
   for k in range(-8,9):
    m.box(q(k*.061,-.51,.48),(.011*r,.018*r,h),dark,R)
   for k in [.24,.76,.83]:
    m.box(q(0,-.52,k),(1.08*r,.026*r,.022*r),red,R)
   for k in [-.58,-.2,.2,.58]:
    m.cyl(q(k,-.58,.5),r*.035,h,red,10)
    for a in range(3):m.box(q(k,-.58,.74+a*.07),((.11+.073*a)*r,(.1+.055*a)*r,r*.044),[gold,jade,red][a],R)
   if rich or j==0:
    railing(m,q(0,-.704,.044),r*1.4,r*.137,R)
    for k in (-.43,.43):lantern(m,q(k,-.653,.539),r*.071,glow if rich else scarlet,10)
  roof(m,(0,0,z+h),r,.42*r,c,rich)
 z+=h+.405*r
 m.lathe((0,0,z),[(r*.13,0),(r*.06,r*.55),(r*.01,r*.97)],brass,12)
 for i in range(8):m.cyl((0,0,z+r*(.092+.061*i)),r*(.17-.011*i),.029*r,gold,16)
 m.ball((0,0,z+.73*r),.088*r,gold,12)
 return m.build('Hondo')
def bridge(depth=1):
 m=Batch()
 def a(u,z,v):return V((u*11,v*depth,4.52-3.32*u*u+z))
 for j in range(40):
  u=j*.05-1;v=u+.05
  m.quad(a(u,.05,-2.16),a(v,.05,-2.16),a(v,.05,2.16),a(u,.05,2.16),wood)
  m.box(a(u,-.17,0),(.32,.43+4.4*depth,.31),red,(0,atan(u*.61),0))
  if depth>1:
   m.box(a(u,.055,0),(.015,4.24*depth,.012),dark)
 for s in (-1,1):
  for d,z,h,c in [(2.13,-.54,.46,red),(2.14,-.27,.1,gold),(2.17,-.135,.19,red),(2.15,.016,.083,ink),(2.14,.28,.13,red),(2.14,.7,.095,red),(2.14,1.14,.153,red),(2.14,1.25,.057,gold),(1.35,-.49,.47,dark),(.47,-.49,.47,dark)]:
   for j in range(40):
    u=-1+.05*(j+.5);m.box(a(u,z,d*s),(.562*sqrt(1+.37*u*u),.239,h),c,(0,atan(u*.604),0))
  for j in range(61):
   u=-1+j/30
   if j%5:
    m.cyl(a(u,.71,s*2.15),.041,.87,red,8)
   else:
    m.cyl(a(u,.53,s*2.15),.155,1.94,red)
    m.cyl(a(u,1.42,s*2.15),.196,.15,ink)
    m.ball(a(u,1.64,s*2.15),(.163,.163,.202),gold,10)
    if j%10==0 and 0<j<60 and (depth==1 or j!=30):lantern(m,a(u,-1.23,s*2.3),.34,glow,20)
  for u in (-.84,.84):
   m.cyl((u*11,s*1.61*depth,.64),.46,3.8,red)
   for j in range(3):m.cyl((u*11,s*1.61*depth,.67*j),.49,.11,brass)
 return m.build('Taikobashi')
def torii():
 m=Batch()
 for s in (-1,1):
  m.cyl((s*6,0,6.1),.64,12.5,red,24)
  for h,r,l,c in [(.5,.91,1.67,stone),(1.51,.772,.37,ink),(1.79,.766,.16,gold),(11.8,.94,.33,ink),(11.5,.82,.16,gold)]:
   m.cyl((s*6,0,h),r,l,c,24)
  for i in [-1,1]:
   m.cyl((s*6,i*1.75,2.68),.31,5.92,red)
   m.cyl((s*6,i*1.75,5.69),.38,.22,ink)
  m.box((s*6,0,4.3),(.47,5.7,.45),red)
  lantern(m,(s*4.8,0,8.43),.5,scarlet,16)
 m.box((0,0,9.76),(16,.67,.67),red);m.box((0,0,10.87),(1,.7,1.9),ink)
 for z,h,c in [(12.25,.77,red),(12.72,.17,gold),(13.04,.47,ink)]:
  for i in range(32):
   t=(i-15.5)/16
   m.box((9.7*t,0,z+1.25*t**4),(.65,1.36,h),c,(0,-atan(.515*t**3),0))
 pts=[(x,0,7.2+.041*x*x) for x in np.linspace(-6,6,40)]
 m.tube(pts,.083,brass)
 for i in range(-4,5):
  x=i*1.03;z=7.2+.041*x*x
  for j in range(3):m.box((x+j*.076,0,z-j*.19-.135),(.174,.032,.29),cream,(0,-.6,0))
 return m.build('Torii')
