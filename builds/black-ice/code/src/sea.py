# Open water, white caps and the thin leading edge of each broken wave
def sea():
    m,out=mat('Undertow')
    geo=node('NewGeometry').outputs['Position']
    foam=node('Attribute');foam.attribute_name='aeration'
    noise=node('TexNoise');plug(geo,noise,0);plug(7.5,noise,'Scale');plug(5,noise,'Detail')
    fleck=node('TexNoise');plug(geo,fleck,0);plug(87,fleck,'Scale');plug(3,fleck,'Detail')
    n=bump(mathop('ADD',noise.outputs[0],mathop('MULTIPLY',fleck.outputs[0],.065)),.35,.04)
    A=node('BsdfPrincipled');plug((.004,.028,.052,1),A,0);plug(n,A,'Normal')
    plug(.062,A,'Roughness');plug(.46,A,'Coat Weight');plug(.082,A,'Coat Roughness')
    plug(1.335,A,'IOR');plug(.54,A,'Transmission Weight')
    B=node('BsdfPrincipled');plug((.48,.72,.81,1),B,0);plug(.27,B,'Roughness');plug(bump(fleck.outputs[0],.62,.038),B,'Normal')
    plug((.036,.065,.09,1),B,'Emission Color');plug(.29,B,'Emission Strength')
    aeration=mathop('MULTIPLY',foam.outputs[2],mathop('ADD',noise.outputs[0],fleck.outputs[0]))
    mask=mathop('MULTIPLY',mathop('SUBTRACT',aeration,.119),3.7)
    plug(blend(A.outputs[0],B.outputs[0],mask),out,0)
    return m
seaMat=sea()
swells.data.materials[0]=seaMat
swells.data.attributes.new(name='aeration',type='FLOAT',domain='POINT')
splash,out=mat('Skin of water')
g=node('BsdfGlass');plug(1.334,g,'IOR');plug(.023,g,'Roughness');plug((.87,.954,.988,1),g,0)
s=node('BsdfPrincipled');plug((.55,.76,.83,1),s,0);plug(.144,s,'Roughness')
wgeo=node('NewGeometry').outputs['Position']
droplet=node('TexNoise');plug(wgeo,droplet,0);plug(16,droplet,'Scale');plug(5,droplet,'Detail')
mistN=bump(droplet.outputs[0],.68,.046)
plug(mistN,g,'Normal')
clear=node('BsdfTransparent')
flake=node('BsdfAnisotropic');plug(.059,flake,'Roughness');plug(mistN,flake,'Normal')
fres=node('Fresnel');plug(1.335,fres,0);plug(mistN,fres,1)
thin=blend(clear.outputs[0],flake.outputs[0],mathop('MULTIPLY',fres.outputs[0],1.61))
thick=blend(g.outputs[0],s.outputs[0],.021)
plug(blend(thin,thick,.24),out,0)
def rimlights():
    for name,power,position,col,size,span in [('Afterglow',11200,(-16,28,8),(1,.42,.18),11,2.4),('Rift',9400,(22,27,6),(.37,.78,1),10,1.3),('Silk',1860,(-9,6,10),(.63,.82,1),6,.7)]:
        o=light(name,'AREA',position,power,col,size,(0,18,0))
        o.visible_glossy=True;o.data.shape='ELLIPSE';o.data.size_y=span
        o.data.keyframe_insert('energy',frame=325)
        o.data.energy=0;o.data.keyframe_insert('energy',frame=298)
rimlights()
sheet=None
def flow(f,sim):
    global sheet
    if sheet:
        me=sheet.data;b.data.objects.remove(sheet,do_unlink=True);b.data.meshes.remove(me);sheet=None
    with np.load('work/b%04d.npz'%f) as B:
        H=sim['w']
        ix=np.arange(385)*(2/3)
        i=ix.astype('i');j=np.minimum(i+1,256);r=ix-i
        v=H[:,i]*(1-r)+H[:,j]*r
        LV[:,2]=(v[i,:]*(1-r[:,None])+v[j,:]*r[:,None]+B['h']-.041).ravel()
        swells.data.attributes['aeration'].data.foreach_set('value',(B['foam'].ravel().astype('f')/255))
        swells.data.vertices.foreach_set('co',LV.ravel().astype('f'));swells.data.update()
        if f in liquidFrames:
            with np.load('work/l%04d.npz'%f) as L:sheet=mesh('Liquid',L['v'],L['f'],[splash],smooth=True)
        return B['p'][::3],B['v'][::3],B['r'][::3]
