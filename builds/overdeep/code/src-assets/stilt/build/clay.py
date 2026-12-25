from form import *
D={}
for p in ('low','legs','neck','body'): D.update({k:v for k,v in np.load(TMP+f'/form_{p}.npz').items()})
def parts():
    L=[]
    def add(P,flip=False): f=gridmesh(P,flip); n=gridnormal(P); L.append((P.reshape(-1,3),f,(-n if flip else n).reshape(-1,3)))
    M=V(-1,1,1)
    low=D['low'][::3,::3]
    for g in 'FB':
        an=LEG[g][3]; off=V(an[0],0,an[2])
        for P in (low+off,D['leg'+g][::4,::3]): add(P); add(P*M,True)
    add(D['neck'][::4,::2]); add(D['body'][::3,::4])
    import cloth
    for s in cloth.sheets(): f=gridmesh(s['P']); L.append((s['P'].reshape(-1,3),f,gridnormal(s['P'],False).reshape(-1,3),V(1.0,.42,.22) if s['name'][0] in 'pa' else V(1.,.62,.25)))
    return L
def join(L):
    v=[];f=[];n=[];k=[];o=0
    for a,b,c,*q in L: v.append(a);f.append(b+o);n.append(c);o+=len(a);k.append(np.repeat((q[0] if q else V(.72,.62,.52))[None],len(a),0))
    return np.concatenate(v),np.concatenate(f),np.concatenate(n),np.concatenate(k)
if __name__=='__main__':
    v,f,n,k=join(parts()); c=ao(v,f,v,n,24,4.,.03); col=k*(c[:,None]**1.1); print(len(f))
    from PIL import Image
    sh=[('q',(24,4,40),(0,27,2),66),('toes',(6.6,2.6,8.2),(4.35,.5,4.9),52),('under',(5,1.7,18),(0,34,-2),70),('foot',(8.4,1.7,7.0),(4.35,1.0,4.6),60),('head',(3,48,17.5),(0,52.0,12),46),('body',(16,30,14),(0,36.5,0),50)]
    for k,e,t,fv in sh: view(TMP+f'/c_{k}.jpg',v,f,n,e,t,fv,640,560,col)
    im=[Image.open(TMP+f'/c_{k}.jpg') for k,*_ in sh]; W=Image.new('RGB',(1920,1120)); [W.paste(i,((j%3)*640,(j//3)*560)) for j,i in enumerate(im)]; W.save(TMP+'/clay.jpg',quality=90)
