from math import *
N=450
FPS=30
def sat(x):return max(0,min(1,x))
def ease(x):
    x=sat(x);return x*x*(3-2*x)
def curve(t,K):
    for (u,p),(v,q) in zip(K,K[1:]):
        if t<=v:return p+(q-p)*ease((t-u)/(v-u))
    return K[-1][1]
def cetacean(t):
    return (3.15-1.42*ease((t-10)/4.96),23.4-7.45*ease((t-10.72)/4.59),-15.6+19.31*ease((t-8.06)/3.96)-1.95*ease((t-12.06)/2.93))
def stance(t):
    return radians(-7*ease((t-8.75)/2.9)+6*ease((t-11.65)/3.3))
def stride(t):return t*1.68+.037*sin(3.13*t)+.28
def camera(t):
    step=stride(t)*pi
    walk=1-ease((t-7.88)/.85)
    jolt=sum(a*sin((t-u)*f)*exp(-max(0,t-u)*4.3)*(t>u) for u,a,f in [(8.67,.22,29),(9.63,.65,33),(10.11,.86,31),(11.28,.6,25),(13.37,.43,31)])
    yaw=curve(t,[(0,4),(1.3,-5),(3.25,-61),(3.66,-60),(6.03,65),(6.38,64),(7.94,1),(8.64,-3),(9.49,6),(10.6,0),(11.62,-10),(12.52,-11),(14.96,-26)])
    tilt=curve(t,[(0,-14.5),(1.52,-48),(2.93,-5),(3.64,-6),(4.62,-32),(5.97,-7),(6.36,-9),(7.97,-40),(8.89,-57.5),(9.64,-5),(10.05,-2),(11.7,14),(12.72,10),(14.96,9)])
    x=.068*sin(step)*walk+.012*sin(13*t+.68)+.005*sin(21*t)+.22*sin(t*.71)-.48*ease((t-9.43)/2.55)
    y=1.255*min(t,8.35)+.022*sin(2*step)*walk-.45*ease((t-9.81)/.85)
    z=1.57-.041*cos(2*step)*walk+.007*sin(15.23*t)+.011*sin(4*step)*walk+.032*sin(3.22*t)-.28*ease((t-9.68)/.65)+.2*ease((t-11)/1.4)+.065*jolt
    return (x,y,z),(yaw+walk*.58*sin(step)+.098*sin(15.35*t)+.55*sin(t*4.3)+1.4*jolt,tilt+.127*sin(12.81*t)-.45*cos(2*step-.8)*walk+.43*sin(t*3.13)+3*jolt,.78*sin(step-.3)*walk+1.12*sin(t*2.15)+.15*sin(10.21*t)+2.4*jolt)
def off(x,y):return 7.89+min(1.37,hypot(x-4,y-22)*.051)+.09*sin(2.6*x+y)


