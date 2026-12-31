# builds the raw layers: build.py jet|places|shells|music. Places needs the jet first. Saved in work/, the mix reads them there
import sys,os,time; sys.path.insert(0,os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'src')); from dsp import *
r=lambda b:' '.join(f'{20*np.log10(np.sqrt((b[int(t*SR):int(t*SR+SR)]**2).mean())+1e-9):4.0f}' for t in range(20)); w=f'{ROOT}/work/'; t0=time.time(); k=sys.argv[1]
if k=='jet': import jet; o=jet.make()
if k=='places': import places as P; J=np.load(w+'jet.npz'); j=sum(J[q] for q in J.files); o={'canyon':P.canyon(j),'sea':P.seaside(),'storm':P.storm(),'open':P.openair(),'passes':P.passes(),'boom':P.boom(),'thunder':P.thunder()}
if k=='shells': import shells as S; o=S.make(); o['last']=S.last()
if k=='music': import music as M; o=M.make()
np.savez(w+k+'.npz',**{a:v.astype('f4') for a,v in o.items()}); [print(f'{a:8s}',r(v),float(np.abs(v).max().round(2))) for a,v in o.items()]; print(k,round(time.time()-t0,1),'s')
