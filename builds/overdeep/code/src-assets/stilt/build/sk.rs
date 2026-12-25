// Sculpting kernel for the Fanback: signed distance evaluation, surface nets, noise, scale fields.
// Build: rustc -O -C target-cpu=native --crate-type cdylib -o temp/fanback/fbk.dll src-assets/fanback/build/fbk.rs
use std::collections::HashMap;
use std::slice::from_raw_parts;
type V = [f32; 3];
fn dot(a: V, b: V) -> f32 { a[0]*b[0]+a[1]*b[1]+a[2]*b[2] }
fn sub(a: V, b: V) -> V { [a[0]-b[0],a[1]-b[1],a[2]-b[2]] }
fn mad(a: V, b: V, t: f32) -> V { [a[0]+b[0]*t,a[1]+b[1]*t,a[2]+b[2]*t] }
fn cross(a: V, b: V) -> V { [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]] }
fn norm(a: V) -> V { let l = dot(a,a).sqrt().max(1e-12); [a[0]/l,a[1]/l,a[2]/l] }
fn lerp(a: f32, b: f32, t: f32) -> f32 { a+(b-a)*t }
fn smooth(a: f32, b: f32, x: f32) -> f32 { let t=((x-a)/(b-a)).clamp(0.,1.); t*t*(3.-2.*t) }

// prim record (24 floats): type, op, k, group, mirror, start, count, _, aabb min3, aabb max3, extra...
// segment record (20 floats): a3 b3 na3 nb3 rna rnb rba rbb  (4 pad)
// ellipsoid stored as one segment record: c3, rot rows 9, radii3
const PS: usize = 16; const SS: usize = 20;
struct Prog<'a> { prims: &'a [f32], segs: &'a [f32], groups: &'a [f32], np: usize, ng: usize, warp: &'a [f32] }

fn hash(x: i32, y: i32, z: i32, s: u32) -> u32 {
    let mut h = (x as u32).wrapping_mul(0x8da6b343) ^ (y as u32).wrapping_mul(0xd8163841) ^ (z as u32).wrapping_mul(0xcb1ab31f) ^ s.wrapping_mul(0x9e3779b9);
    h ^= h>>15; h = h.wrapping_mul(0x85ebca6b); h ^= h>>13; h = h.wrapping_mul(0xc2b2ae35); h ^= h>>16; h
}
fn grad(h: u32, x: f32, y: f32, z: f32) -> f32 {
    match h & 15 { 0=>x+y,1=>-x+y,2=>x-y,3=>-x-y,4=>x+z,5=>-x+z,6=>x-z,7=>-x-z,8=>y+z,9=>-y+z,10=>y-z,11=>-y-z,12=>x+y,13=>-x+y,14=>-y+z,_=>-y-z }
}
fn perlin(p: V, s: u32) -> f32 {
    let (fx,fy,fz)=(p[0].floor(),p[1].floor(),p[2].floor());
    let (xi,yi,zi)=(fx as i32,fy as i32,fz as i32);
    let (x,y,z)=(p[0]-fx,p[1]-fy,p[2]-fz);
    let f=|t:f32| t*t*t*(t*(t*6.-15.)+10.);
    let (u,v,w)=(f(x),f(y),f(z));
    let g=|i:i32,j:i32,k:i32| grad(hash(xi+i,yi+j,zi+k,s),x-i as f32,y-j as f32,z-k as f32);
    lerp(lerp(lerp(g(0,0,0),g(1,0,0),u),lerp(g(0,1,0),g(1,1,0),u),v),
         lerp(lerp(g(0,0,1),g(1,0,1),u),lerp(g(0,1,1),g(1,1,1),u),v),w)
}
fn smin(a: f32, b: f32, k: f32) -> f32 { if k<=0. {return a.min(b)} let h=(k-(a-b).abs()).max(0.)/k; a.min(b)-h*h*k*0.25 }

fn warp(pr: &Prog, p0: V) -> V {
    // warp: amp, freq, then sphere list (x,y,z,r0,r1) where warp fades out
    let mut p=p0;
    if pr.warp.len()>=2 && pr.warp[0]>0. {
        let (a,f)=(pr.warp[0],pr.warp[1]); let mut w=1.0f32;
        for s in pr.warp[2..].chunks(5) { let d=sub(p0,[s[0],s[1],s[2]]); w=w.min(smooth(s[3],s[4],dot(d,d).sqrt())); }
        if w>0. { let q=[p0[0]*f,p0[1]*f,p0[2]*f]; for i in 0..3 { p[i]+=a*w*(perlin(q,11+i as u32)+0.4*perlin([q[0]*2.3,q[1]*2.3,q[2]*2.3],31+i as u32)); } }
    } p
}
#[inline(always)] fn segd(s:&[f32],q:V)->f32 {
    let a=[s[0],s[1],s[2]]; let ab=[s[3]-a[0],s[4]-a[1],s[5]-a[2]]; let l2=dot(ab,ab).max(1e-12); let ap=sub(q,a);
    let t=(dot(ap,ab)/l2).clamp(0.,1.); let off=sub(ap,[ab[0]*t,ab[1]*t,ab[2]*t]);
    let n=norm([lerp(s[6],s[9],t),lerp(s[7],s[10],t),lerp(s[8],s[11],t)]); let tn=norm(ab); let bn=cross(tn,n);
    let (rn,rb)=(lerp(s[12],s[13],t),lerp(s[14],s[15],t)); let ra=0.5*(rn+rb); let (on,ob)=(dot(off,n),dot(off,bn)); let oa2=(dot(off,off)-on*on-ob*ob).max(0.);
    let k0=(on*on/(rn*rn)+ob*ob/(rb*rb)+oa2/(ra*ra)).sqrt(); let k1=(on*on/(rn*rn*rn*rn)+ob*ob/(rb*rb*rb*rb)+oa2/(ra*ra*ra*ra)).sqrt();
    if k1<1e-4 {-rn.min(rb)} else {(k0*(k0-1.)/k1).max(-rn.min(rb))}
}
fn eval(pr: &Prog, p0: V, lab: Option<&mut [f32]>) -> f32 {
    let p=warp(pr,p0);
    let m=[p[0].abs(),p[1],p[2]];
    let mut gd=[9f32;32];
    for i in 0..pr.np {
        let r=&pr.prims[i*PS..(i+1)*PS];
        let q=if r[4]>0.5 {m} else {p};
        let k=r[2]; let cap=k+0.07; let mg=cap*1.4;
        if q[0]<r[8]-mg||q[1]<r[9]-mg||q[2]<r[10]-mg||q[0]>r[11]+mg||q[1]>r[12]+mg||q[2]>r[13]+mg {continue}
        let (st,ct)=(r[5] as usize,r[6] as usize);
        let mut d=cap;
        if r[0]<0.5 {
            for j in st..st+ct { let dd=segd(&pr.segs[j*SS..(j+1)*SS],q); if dd<d {d=dd} }
        } else {
            let s=&pr.segs[st*SS..(st+1)*SS];
            let o=sub(q,[s[0],s[1],s[2]]);
            let l=[dot(o,[s[3],s[4],s[5]]),dot(o,[s[6],s[7],s[8]]),dot(o,[s[9],s[10],s[11]])];
            let e=[s[12],s[13],s[14]];
            let k0=((l[0]/e[0]).powi(2)+(l[1]/e[1]).powi(2)+(l[2]/e[2]).powi(2)).sqrt();
            let k1=((l[0]/(e[0]*e[0])).powi(2)+(l[1]/(e[1]*e[1])).powi(2)+(l[2]/(e[2]*e[2])).powi(2)).sqrt();
            let me=e[0].min(e[1]).min(e[2]);
            d=if k1<1e-4 {-me} else {(k0*(k0-1.)/k1).max(-me)};
        }
        if d>=cap {continue}
        d-=r[7];
        let g=r[3] as usize;
        if r[1]<0.5 { gd[g]=smin(gd[g],d,k) } else { gd[g]=-smin(-gd[g],d,k) }
    }
    if let Some(l)=lab { for i in 0..pr.ng { l[i]=gd[i]; } }
    let mut d=9f32;
    for i in 0..pr.ng { let (op,k)=(pr.groups[i*2],pr.groups[i*2+1]);
        if gd[i]>8. {continue}
        d=if op<0.5 {smin(d,gd[i],k)} else {-smin(-d,gd[i],k)}; }
    d
}
// keep only primitives that can touch a box, so dense blocks stay cheap
fn cull(pr:&Prog,lo:V,hi:V)->(Vec<f32>,Vec<f32>){ let mut o=Vec::new(); let mut sg=Vec::new(); let mut ds:Vec<f32>=Vec::new();
    let cw=warp(pr,[(lo[0]+hi[0])*0.5,(lo[1]+hi[1])*0.5,(lo[2]+hi[2])*0.5]); let e=sub(hi,lo); let rho=dot(e,e).sqrt()*0.5*1.5+0.002;
    // distances of every group at the box centre: a primitive matters only close to its own group's surface, a group only close to the whole
    let mut gd=[9f32;32]; let d0=eval(pr,[(lo[0]+hi[0])*0.5,(lo[1]+hi[1])*0.5,(lo[2]+hi[2])*0.5],Some(&mut gd)).max(0.);
    for i in 0..pr.np { let r=&pr.prims[i*PS..(i+1)*PS]; let mg=(r[2]+0.07)*1.4+0.02; let gc=gd[r[3] as usize]; if gc<8. && gc>d0+0.065+2.*rho {continue}
        let lim=if gc<8. {gc+1.3*r[2]+2.*rho} else {9.};
    let (mut a,mut b)=(lo,hi);
    if r[4]>0.5 { let (x0,x1)=(lo[0].abs(),hi[0].abs()); a[0]=if lo[0]<0.&&hi[0]>0. {0.} else {x0.min(x1)}; b[0]=x0.max(x1); }
    if b[0]<r[8]-mg||b[1]<r[9]-mg||b[2]<r[10]-mg||a[0]>r[11]+mg||a[1]>r[12]+mg||a[2]>r[13]+mg {continue}
    let st=sg.len()/SS; let mut n=0; let (s0,s1)=(r[5] as usize,(r[5]+r[6]) as usize);
    if r[0]<0.5 {   // keep only the segments that can be nearest somewhere in the box
        let q=if r[4]>0.5 {[cw[0].abs(),cw[1],cw[2]]} else {cw}; let mut dm=9e9f32; ds.clear();
        for j in s0..s1 { let d=segd(&pr.segs[j*SS..(j+1)*SS],q); ds.push(d); dm=dm.min(d); }
        if dm-rho>(r[2]+0.07)*1.1+r[7] || dm-r[7]>lim {continue}
        for j in s0..s1 { if ds[j-s0]<=dm+2.*rho { sg.extend_from_slice(&pr.segs[j*SS..(j+1)*SS]); n+=1; } }
    } else { sg.extend_from_slice(&pr.segs[s0*SS..s1*SS]); n=1; }
    if n==0 {continue} let k=o.len(); o.extend_from_slice(r); o[k+5]=st as f32; o[k+6]=n as f32; } (o,sg) }
fn bbox(p:&[f32],m:f32)->(V,V){ let (mut a,mut b)=([9e9f32;3],[-9e9f32;3]); for q in p.chunks(3){for c in 0..3{a[c]=a[c].min(q[c]-m);b[c]=b[c].max(q[c]+m);}} (a,b) }
fn par<F: Fn(usize,usize)+Sync>(n: usize, chunk: usize, f: F) {
    let next=std::sync::atomic::AtomicUsize::new(0);
    let nt=std::thread::available_parallelism().map(|x|x.get()).unwrap_or(4).saturating_sub(3).max(2);
    std::thread::scope(|s| { for _ in 0..nt { s.spawn(|| loop {
        let i=next.fetch_add(chunk,std::sync::atomic::Ordering::Relaxed); if i>=n {break} f(i,(i+chunk).min(n)); }); } });
}
#[derive(Clone,Copy)] struct P<T>(*mut T); unsafe impl<T> Sync for P<T>{} unsafe impl<T> Send for P<T>{}
impl<T> P<T>{ fn at(&self,i:usize)->*mut T{ unsafe{self.0.add(i)} } }

unsafe fn prog<'a>(pp:*const f32,np:usize,sp:*const f32,ns:usize,gp:*const f32,ng:usize,wp:*const f32,nw:usize)->Prog<'a>{
    Prog{prims:from_raw_parts(pp,np*PS),segs:from_raw_parts(sp,ns*SS),groups:from_raw_parts(gp,ng*2),np,ng,warp:from_raw_parts(wp,nw)}
}
// distance (and optional gradient, optional per group distances) at points
#[no_mangle] pub unsafe extern "C" fn sdf_eval(pp:*const f32,np:usize,sp:*const f32,ns:usize,gp:*const f32,ng:usize,wp:*const f32,nw:usize,
    pts:*const f32,n:usize,out:*mut f32,gradp:*mut f32,h:f32,lab:*mut f32){
    let pr=prog(pp,np,sp,ns,gp,ng,wp,nw); let pts=from_raw_parts(pts,n*3); let (o,g,l)=(P(out),P(gradp),P(lab));
    par(n,4096,|a,b| { let (lo,hi)=bbox(&pts[a*3..b*3],h.abs()*2.); let (cp,cs)=cull(&pr,lo,hi); let p1=Prog{prims:&cp,np:cp.len()/PS,segs:&cs,groups:pr.groups,ng:pr.ng,warp:pr.warp};
      let mut a2=a; while a2<b { let b2=(a2+48).min(b); let (lo,hi)=bbox(&pts[a2*3..b2*3],h.abs()*2.); let (cp,cs)=cull(&p1,lo,hi); let pr=Prog{prims:&cp,np:cp.len()/PS,segs:&cs,groups:p1.groups,ng:p1.ng,warp:p1.warp}; for i in a2..b2 {
        let p=[pts[i*3],pts[i*3+1],pts[i*3+2]];
        if !l.0.is_null() { let s=std::slice::from_raw_parts_mut(l.at(i*ng),ng); *o.at(i)=eval(&pr,p,Some(s)); } else { *o.at(i)=eval(&pr,p,None); }
        if !g.0.is_null() {
            let e=[[1f32,-1.,-1.],[-1.,-1.,1.],[-1.,1.,-1.],[1.,1.,1.]]; let mut gr=[0f32;3];
            for q in e.iter() { let d=eval(&pr,mad(p,*q,h),None); for c in 0..3 {gr[c]+=q[c]*d;} }
            let gr=norm(gr); for c in 0..3 {*g.at(i*3+c)=gr[c];}
        }
    } a2=b2; }});
}
// project points onto the zero level along the gradient, a few Newton steps
#[no_mangle] pub unsafe extern "C" fn sdf_project(pp:*const f32,np:usize,sp:*const f32,ns:usize,gp:*const f32,ng:usize,wp:*const f32,nw:usize,
    pts:*mut f32,n:usize,h:f32,steps:usize,maxd:f32,nor:*mut f32){
    let pr=prog(pp,np,sp,ns,gp,ng,wp,nw); let (o,g)=(P(pts),P(nor));
    par(n,4096,|a,b| { let (lo,hi)=bbox(std::slice::from_raw_parts(o.at(a*3),(b-a)*3),h.abs()*2.+maxd); let (cp,cs)=cull(&pr,lo,hi); let p1=Prog{prims:&cp,np:cp.len()/PS,segs:&cs,groups:pr.groups,ng:pr.ng,warp:pr.warp};
      let mut a2=a; while a2<b { let b2=(a2+48).min(b); let (lo,hi)=bbox(std::slice::from_raw_parts(o.at(a2*3),(b2-a2)*3),h.abs()*2.+if steps==0 {0.} else {maxd.min(0.003)}); let (cp,cs)=cull(&p1,lo,hi); let pr=Prog{prims:&cp,np:cp.len()/PS,segs:&cs,groups:p1.groups,ng:p1.ng,warp:p1.warp}; for i in a2..b2 {
        let mut p=[*o.at(i*3),*o.at(i*3+1),*o.at(i*3+2)]; let p0=p; let mut gr=[0f32,1.,0.];
        for st in 0..=steps {
            let e=[[1f32,-1.,-1.],[-1.,-1.,1.],[-1.,1.,-1.],[1.,1.,1.]]; let mut g4=[0f32;3]; let mut m=0.;
            for q in e.iter() { let d=eval(&pr,mad(p,*q,h),None); m+=d*0.25; for c in 0..3 {g4[c]+=q[c]*d;} }
            gr=norm(g4); if st==steps {break}
            let gl=(dot(g4,g4).sqrt()/(4.*h)).max(0.3);
            p=mad(p,gr,(-m/gl).clamp(-0.01,0.01));
            let dv=sub(p,p0); let l=dot(dv,dv).sqrt(); if l>maxd { p=mad(p0,dv,maxd/l); }
        }
        for c in 0..3 { *o.at(i*3+c)=p[c]; if !g.0.is_null() {*g.at(i*3+c)=gr[c];} }
    } a2=b2; }});
}
// magnified lattice: the sampling grid lives in a space where chosen spheres are blown up, so small features get finer cells
static mut MAG: Vec<([f32;6],Vec<f32>)> = Vec::new();
#[allow(static_mut_refs)]
#[no_mangle] pub unsafe extern "C" fn set_mag(p:*const f32,n:usize){ MAG.clear(); for i in 0..n { let c=from_raw_parts(p.add(i*6),6); let a=[c[0],c[1],c[2],c[3],c[4],c[5]];
    // slope goes 1+a -> 1, never below 1, so the lattice is never coarser than asked. outside r1 the map is a plain radial offset
    let mut g=0f64; let t:Vec<f32>=(0..2001).map(|k|{ let v=g as f32; g+=0.001*(1.+a[3]*(1.-smooth(a[4],a[5],(k as f32+0.5)*0.001))) as f64; v }).collect(); MAG.push((a,t)); } }
#[allow(static_mut_refs)]
fn unmag(p:V)->V{ let mut p=p; unsafe { for (a,t) in MAG.iter().rev() { let d=sub(p,[a[0],a[1],a[2]]); let r=dot(d,d).sqrt(); if r<1e-7 {continue}
    let q=if r>=t[2000] {r-t[2000]+2.} else { let k=t.partition_point(|x|*x<r).clamp(1,2000); ((k-1) as f32+(r-t[k-1])/(t[k]-t[k-1]).max(1e-9))*0.001 }; p=mad([a[0],a[1],a[2]],d,q/r); } } p }
fn wbox(a:V,e:f32)->(V,V,f32){ let mut l=[9e9f32;3]; let mut h=[-9e9f32;3]; for i in 0..8 { let q=unmag([a[0]+e*(i&1) as f32,a[1]+e*(i>>1&1) as f32,a[2]+e*(i>>2&1) as f32]); for c in 0..3 {l[c]=l[c].min(q[c]);h[c]=h[c].max(q[c]);} }
    let mut m=0f32; for c in 0..3 { let w=h[c]-l[c]; m=m.max(w); l[c]-=w*0.08; h[c]+=w*0.08; } (l,h,m/e*1.15) }
// naive surface nets on a sparse set of blocks. Returns counts, data fetched with nets_get.
static mut RESV: Vec<f32> = Vec::new(); static mut RESF: Vec<i32> = Vec::new();
#[allow(static_mut_refs)]
#[no_mangle] pub unsafe extern "C" fn nets(pp:*const f32,np:usize,sp:*const f32,ns:usize,gp:*const f32,ng:usize,wp:*const f32,nw:usize,
    lo:*const f32,hi:*const f32,vx:f32,out:*mut i64){
    let pr=prog(pp,np,sp,ns,gp,ng,wp,nw); let lo=from_raw_parts(lo,3); let hi=from_raw_parts(hi,3);
    const B:usize=16; const S:usize=B+2; let bs=vx*B as f32;
    let nb:Vec<i32>=(0..3).map(|i|((hi[i]-lo[i])/bs).ceil() as i32).collect();
    let mut cand=vec![]; for z in 0..nb[2]{for y in 0..nb[1]{for x in 0..nb[0]{cand.push([x,y,z]);}}}
    let keep=std::sync::Mutex::new(vec![]);
    par(cand.len(),64,|a,b|{ let mut l=vec![]; for i in a..b { let c=cand[i];
        let p=[lo[0]+(c[0] as f32+0.5)*bs,lo[1]+(c[1] as f32+0.5)*bs,lo[2]+(c[2] as f32+0.5)*bs];
        let mut near=false; let r=(bs*0.95)*wbox([p[0]-bs*0.5,p[1]-bs*0.5,p[2]-bs*0.5],bs).2+0.004;
        // probe centre and corners, distance fields here are only bounds
        'o: for dz in [-0.25f32,0.25]{for dy in [-0.25f32,0.25]{for dx in [-0.25f32,0.25]{ if eval(&pr,unmag([p[0]+dx*bs,p[1]+dy*bs,p[2]+dz*bs]),None).abs()<r {near=true;break 'o}}}}
        if near {l.push(c)} } keep.lock().unwrap().extend(l); });
    let mut blocks=keep.into_inner().unwrap(); blocks.sort();
    let verts=std::sync::Mutex::new(HashMap::<[i32;3],V>::new()); let quads=std::sync::Mutex::new(Vec::<[[i32;3];4]>::new());
    par(blocks.len(),8,|a,b|{ let mut g=vec![0f32;S*S*S]; let mut lv=vec![]; let mut lq=vec![];
        for bi in a..b { let c=blocks[bi]; let base=[c[0]*B as i32,c[1]*B as i32,c[2]*B as i32];
            let l=[lo[0]+base[0] as f32*vx,lo[1]+base[1] as f32*vx,lo[2]+base[2] as f32*vx]; let wb=wbox(l,vx*S as f32); let ls=wb.2; let (cp,cs)=cull(&pr,wb.0,wb.1); let pr=Prog{prims:&cp,np:cp.len()/PS,segs:&cs,groups:pr.groups,ng:pr.ng,warp:pr.warp};
            const Q:usize=6; let mut any=false;
            for bz in 0..3{for by in 0..3{for bx in 0..3{ let c=[(bx*Q) as f32+2.5,(by*Q) as f32+2.5,(bz*Q) as f32+2.5];
              let d=eval(&pr,unmag([l[0]+c[0]*vx,l[1]+c[1]*vx,l[2]+c[2]*vx]),None); let far=d.abs()>vx*4.4*1.5*ls+0.001; if !far {any=true}
              let a=[l[0]+(bx*Q) as f32*vx,l[1]+(by*Q) as f32*vx,l[2]+(bz*Q) as f32*vx]; let wb=wbox(a,vx*5.); let sub_=if far {None} else {Some(cull(&pr,wb.0,wb.1))}; let ps=match &sub_ {Some((cp,cs))=>Prog{prims:cp,np:cp.len()/PS,segs:cs,groups:pr.groups,ng:pr.ng,warp:pr.warp},None=>Prog{prims:pr.prims,np:pr.np,segs:pr.segs,groups:pr.groups,ng:pr.ng,warp:pr.warp}};
              for z in bz*Q..bz*Q+Q{for y in by*Q..by*Q+Q{for x in bx*Q..bx*Q+Q{ if far {g[(z*S+y)*S+x]=d; continue}
                g[(z*S+y)*S+x]=eval(&ps,unmag([lo[0]+(base[0]+x as i32) as f32*vx,lo[1]+(base[1]+y as i32) as f32*vx,lo[2]+(base[2]+z as i32) as f32*vx]),None);}}}}}}
            if !any {continue}
            let at=|x:usize,y:usize,z:usize| g[(z*S+y)*S+x];
            for z in 0..B{for y in 0..B{for x in 0..B{
                let mut s=0; let mut c8=[0f32;8]; for i in 0..8 {c8[i]=at(x+(i&1),y+(i>>1&1),z+(i>>2&1)); if c8[i]<0. {s+=1}}
                if s==0||s==8 {continue}
                let mut acc=[0f32;3]; let mut n=0.;
                for i in 0..8usize { for ax in 0..3 { if i>>ax&1==0 { let j=i|(1<<ax); if (c8[i]<0.)!=(c8[j]<0.) {
                    let t=c8[i]/(c8[i]-c8[j]); let mut q=[(i&1) as f32,(i>>1&1) as f32,(i>>2&1) as f32]; q[ax]=t; for c in 0..3 {acc[c]+=q[c]} n+=1.; }}}}
                let id=[base[0]+x as i32,base[1]+y as i32,base[2]+z as i32];
                lv.push((id,[lo[0]+(id[0] as f32+acc[0]/n)*vx,lo[1]+(id[1] as f32+acc[1]/n)*vx,lo[2]+(id[2] as f32+acc[2]/n)*vx]));
            }}}
            // edges owned by this block: edge from lattice point (x,y,z)+1 offset so neighbours exist
            for z in 0..B{for y in 0..B{for x in 0..B{ let d0=at(x+1,y+1,z+1);
                for ax in 0..3usize { let o=[(ax==0) as usize,(ax==1) as usize,(ax==2) as usize];
                    let (px,py,pz)=(x+1,y+1,z+1); if px+o[0]>=S||py+o[1]>=S||pz+o[2]>=S {continue}
                    let d1=at(px+o[0],py+o[1],pz+o[2]); if (d0<0.)==(d1<0.) {continue}
                    let c=[base[0]+px as i32,base[1]+py as i32,base[2]+pz as i32]; let (u,v)=((ax+1)%3,(ax+2)%3);
                    let mut q=[c;4]; q[0][u]-=1; q[0][v]-=1; q[1][v]-=1; q[3][u]-=1;
                    if d0<0. {lq.push(q)} else {lq.push([q[3],q[2],q[1],q[0]])} } }}}
        }
        verts.lock().unwrap().extend(lv); quads.lock().unwrap().extend(lq); });
    let vm=verts.into_inner().unwrap(); let qs=quads.into_inner().unwrap();
    let mut keys:Vec<_>=vm.keys().cloned().collect(); keys.sort();
    let mut idx=HashMap::with_capacity(keys.len()); RESV.clear(); RESF.clear();
    for (i,k) in keys.iter().enumerate(){ idx.insert(*k,i as i32); RESV.extend_from_slice(&vm[k]); }
    for q in qs.iter(){ let r:Vec<_>=q.iter().filter_map(|k|idx.get(k)).cloned().collect(); if r.len()==4 {RESF.extend_from_slice(&r)} }
    *out=(RESV.len()/3) as i64; *out.add(1)=(RESF.len()/4) as i64; *out.add(2)=blocks.len() as i64;
}
#[allow(static_mut_refs)]
#[no_mangle] pub unsafe extern "C" fn nets_get(v:*mut f32,f:*mut i32){
    std::ptr::copy_nonoverlapping(RESV.as_ptr(),v,RESV.len()); std::ptr::copy_nonoverlapping(RESF.as_ptr(),f,RESF.len());
    RESV=Vec::new(); RESF=Vec::new();
}
// fractal noise. mode 0 fbm, 1 ridged, 2 billow. per point frequency scale comes baked into pts.
#[no_mangle] pub unsafe extern "C" fn noise(pts:*const f32,n:usize,oct:usize,lac:f32,gain:f32,mode:i32,seed:u32,out:*mut f32){
    let pts=from_raw_parts(pts,n*3); let o=P(out);
    par(n,16384,|a,b| for i in a..b { let mut p=[pts[i*3],pts[i*3+1],pts[i*3+2]]; let (mut s,mut am,mut tot)=(0f32,1f32,0f32);
        for k in 0..oct { let v=perlin(p,seed+k as u32*17); s+=am*match mode {0=>v,1=>1.-(v*1.9).abs(),_=>(v*1.9).abs()}; tot+=am; am*=gain; for c in 0..3 {p[c]=p[c]*lac+13.7;} }
        *o.at(i)=s/tot; });
}
// cellular: F1, F2, cell random
#[no_mangle] pub unsafe extern "C" fn worley(pts:*const f32,n:usize,seed:u32,jit:f32,out:*mut f32){
    let pts=from_raw_parts(pts,n*3); let o=P(out);
    par(n,16384,|a,b| for i in a..b { let p=[pts[i*3],pts[i*3+1],pts[i*3+2]]; let c=[p[0].floor() as i32,p[1].floor() as i32,p[2].floor() as i32];
        let (mut f1,mut f2,mut id)=(9f32,9f32,0u32);
        for z in -1..=1{for y in -1..=1{for x in -1..=1{ let q=[c[0]+x,c[1]+y,c[2]+z]; let h=hash(q[0],q[1],q[2],seed);
            let j=[(h&1023) as f32/1023.,(h>>10&1023) as f32/1023.,(h>>20&1023) as f32/1023.];
            let d=[q[0] as f32+0.5+(j[0]-0.5)*jit-p[0],q[1] as f32+0.5+(j[1]-0.5)*jit-p[1],q[2] as f32+0.5+(j[2]-0.5)*jit-p[2]]; let d=dot(d,d).sqrt();
            if d<f1 {f2=f1;f1=d;id=h} else if d<f2 {f2=d} }}}
        *o.at(i*3)=f1; *o.at(i*3+1)=f2; *o.at(i*3+2)=(id.wrapping_mul(2654435761)>>8) as f32/16777216.; });
}
// overlapping scales. centres c (n x 3), flow dir f (x3), normal nn (x3), size s. out: height(0..1), edge(0..1), cell random, along(-1..1)
#[no_mangle] pub unsafe extern "C" fn scales(c:*const f32,f:*const f32,nn:*const f32,sz:*const f32,m:usize,cell:f32,pts:*const f32,n:usize,out:*mut f32){
    let c=from_raw_parts(c,m*3); let f=from_raw_parts(f,m*3); let nn=from_raw_parts(nn,m*3); let sz=from_raw_parts(sz,m); let pts=from_raw_parts(pts,n*3); let o=P(out);
    let key=|p:&[f32]| [(p[0]/cell).floor() as i32,(p[1]/cell).floor() as i32,(p[2]/cell).floor() as i32];
    let mut grid:HashMap<[i32;3],Vec<u32>>=HashMap::new(); for i in 0..m { grid.entry(key(&c[i*3..i*3+3])).or_default().push(i as u32); }
    par(n,4096,|a,b| for i in a..b { let p=[pts[i*3],pts[i*3+1],pts[i*3+2]]; let k=key(&p);
        // each scale is a tilted plate, root under its forward neighbours, tip raised over the one behind. highest plate wins.
        let (mut best,mut sec,mut id,mut al)=(-9f32,-9f32,0u32,0f32);
        for z in -1..=1{for y in -1..=1{for x in -1..=1{ if let Some(v)=grid.get(&[k[0]+x,k[1]+y,k[2]+z]) { for &j in v { let j=j as usize;
            let d=sub(p,[c[j*3],c[j*3+1],c[j*3+2]]); let s=sz[j]; let r2=dot(d,d); if r2>s*s*2.6 {continue}
            let fl=[f[j*3],f[j*3+1],f[j*3+2]]; let nr=[nn[j*3],nn[j*3+1],nn[j*3+2]]; let bi=cross(nr,fl);
            let u=dot(d,fl)/s; let w=dot(d,bi)/s; // u>0 towards the tail
            // rounded shield outline: half ellipse tip, narrower root
            let uu=if u>0. {u/0.95} else {u/1.15}; let ww=w/0.78; let rr=(uu*uu+ww*ww).sqrt();
            if rr>1. {continue}
            let dome=(1.-ww*ww*0.55)*(1.-0.25*uu*uu); let h=0.42*u+0.55*dome+0.0; let rim=smooth(1.0,0.86,rr); let hh=h*rim-(1.-rim)*0.35;
            if hh>best {sec=best;best=hh;id=j as u32;al=u} else if hh>sec {sec=hh} }}}}}
        let e=if best>-8. {(best-sec.max(-1.)).clamp(0.,1.)} else {0.};
        *o.at(i*4)=if best>-8. {best} else {-0.2}; *o.at(i*4+1)=e; *o.at(i*4+2)=((id.wrapping_mul(2654435761))>>8) as f32/16777216.; *o.at(i*4+3)=al; });
}

// greedy variable radius thinning in given order. keep[i]=1 when no kept point is closer than r[i]
#[no_mangle] pub unsafe extern "C" fn thin(p:*const f32,r:*const f32,n:usize,cell:f32,keep:*mut u8){
    let p=from_raw_parts(p,n*3); let r=from_raw_parts(r,n); let mut g:HashMap<[i32;3],Vec<u32>>=HashMap::new();
    for i in 0..n { let q=[p[i*3],p[i*3+1],p[i*3+2]]; let k=[(q[0]/cell).floor() as i32,(q[1]/cell).floor() as i32,(q[2]/cell).floor() as i32]; let mut ok=true;
        'o: for z in -1..=1{for y in -1..=1{for x in -1..=1{ if let Some(v)=g.get(&[k[0]+x,k[1]+y,k[2]+z]) { for &j in v { let j=j as usize; let d=sub(q,[p[j*3],p[j*3+1],p[j*3+2]]); if dot(d,d)<r[i]*r[i] {ok=false;break 'o} } }}}}
        *keep.add(i)=ok as u8; if ok { g.entry(k).or_default().push(i as u32); } }
}
// rasterise triangles in uv space (pixels), out: tri id and two barycentrics. grow = conservative margin in pixels
#[no_mangle] pub unsafe extern "C" fn raster(uv:*const f32,f:*const i32,nf:usize,w:usize,h:usize,grow:f32,id:*mut i32,ba:*mut f32){
    let f=from_raw_parts(f,nf*3); let g=|i:i32|{ let i=i as usize; [*uv.add(i*2),*uv.add(i*2+1)] };
    for pass in 0..2 { for t in 0..nf { let (a,b,c)=(g(f[t*3]),g(f[t*3+1]),g(f[t*3+2])); let ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]); if ar.abs()<1e-9 {continue}
        let m=if pass==0 {0.} else {grow}; let e=|p:[f32;2],q:[f32;2]| ((q[0]-p[0]).powi(2)+(q[1]-p[1]).powi(2)).sqrt()/ar.abs(); let (ma,mb,mc)=(m*e(b,c)+1e-5,m*e(c,a)+1e-5,m*e(a,b)+1e-5);
        let x0=(a[0].min(b[0]).min(c[0])-m).floor().max(0.) as usize; let x1=((a[0].max(b[0]).max(c[0])+m).ceil().max(0.) as usize).min(w); let y0=(a[1].min(b[1]).min(c[1])-m).floor().max(0.) as usize; let y1=((a[1].max(b[1]).max(c[1])+m).ceil().max(0.) as usize).min(h);
        for y in y0..y1 {for x in x0..x1 { let k=y*w+x; if *id.add(k)>=0 {continue} let p=[x as f32+0.5,y as f32+0.5];
            let u=((b[0]-p[0])*(c[1]-p[1])-(b[1]-p[1])*(c[0]-p[0]))/ar; let v=((c[0]-p[0])*(a[1]-p[1])-(c[1]-p[1])*(a[0]-p[0]))/ar; let q=1.-u-v;
            if u>=-ma&&v>=-mb&&q>=-mc { *id.add(k)=t as i32; *ba.add(k*2)=u; *ba.add(k*2+1)=v; } }} }}
}
// first free spot for a pixel mask in an occupancy grid, scanning columns of increasing reach. pts sorted so that extremes come first
#[no_mangle] pub unsafe extern "C" fn place(occ:*const u8,w:usize,h:usize,pts:*const i32,n:usize,mw:usize,mh:usize,out:*mut i32)->i32{
    let o=from_raw_parts(occ,w*h); let p=from_raw_parts(pts,n*2); if mw>w||mh>h {return 0}
    for y in 0..=(h-mh) { 'x: for x in 0..=(w-mw) { for i in 0..n { if o[(y+p[i*2+1] as usize)*w+x+p[i*2] as usize]!=0 {continue 'x} } *out=x as i32; *out.add(1)=y as i32; return 1; } } 0
}

// ---------- ambient occlusion: cosine weighted rays against a triangle mesh, median split tree
struct Bv { lo:Vec<V>, hi:Vec<V>, a:Vec<u32>, n:Vec<u32>, r:Vec<u32>, t:Vec<u32> }
fn bv_build(v:&[f32],f:&[i32])->Bv { let nt=f.len()/3; let g=|i:i32|->V{let i=i as usize;[v[i*3],v[i*3+1],v[i*3+2]]};
    let c:Vec<V>=(0..nt).map(|t|{let(a,b,c)=(g(f[t*3]),g(f[t*3+1]),g(f[t*3+2]));[(a[0]+b[0]+c[0])/3.,(a[1]+b[1]+c[1])/3.,(a[2]+b[2]+c[2])/3.]}).collect();
    let mut b=Bv{lo:vec![],hi:vec![],a:vec![],n:vec![],r:vec![],t:(0..nt as u32).collect()};
    fn rec(b:&mut Bv,s:usize,e:usize,c:&[V],v:&[f32],f:&[i32])->u32{ let id=b.lo.len(); let (mut l,mut h)=([9e9f32;3],[-9e9f32;3]);
        for &t in &b.t[s..e] { for k in 0..3 { let i=f[t as usize*3+k] as usize; for q in 0..3 {l[q]=l[q].min(v[i*3+q]);h[q]=h[q].max(v[i*3+q]);} } }
        b.lo.push(l);b.hi.push(h);b.a.push(s as u32);b.n.push((e-s) as u32);b.r.push(0);
        if e-s>6 { let d=sub(h,l); let ax=if d[0]>d[1]&&d[0]>d[2] {0} else if d[1]>d[2] {1} else {2}; let m=(s+e)/2; b.t[s..e].select_nth_unstable_by(m-s,|x,y|c[*x as usize][ax].partial_cmp(&c[*y as usize][ax]).unwrap()); b.n[id]=0; rec(b,s,m,c,v,f); let r=rec(b,m,e,c,v,f); b.r[id]=r; } id as u32 }
    rec(&mut b,0,nt,&c,v,f); b }
#[no_mangle] pub unsafe extern "C" fn ao(vp:*const f32,nv:usize,fp:*const i32,nf:usize,pp:*const f32,np_:*const f32,n:usize,rays:usize,maxd:f32,bias:f32,out:*mut f32){
    let v=from_raw_parts(vp,nv*3); let f=from_raw_parts(fp,nf*3); let p=from_raw_parts(pp,n*3); let nn=from_raw_parts(np_,n*3); let b=bv_build(v,f); let o=P(out); let g=|i:i32|->V{let i=i as usize;[v[i*3],v[i*3+1],v[i*3+2]]};
    par(n,256,|s,e| for i in s..e { let nr=norm([nn[i*3],nn[i*3+1],nn[i*3+2]]); let t1=norm(cross(nr,if nr[1].abs()<0.9 {[0.,1.,0.]} else {[1.,0.,0.]})); let t2=cross(nr,t1); let org=mad([p[i*3],p[i*3+1],p[i*3+2]],nr,bias); let mut occ=0f32; let rot=(hash(i as i32,7,3,1)&1023) as f32/1023.;
        for k in 0..rays { let u=(k as f32+0.5)/rays as f32; let ph=6.2831853*((k as f32*0.61803399+rot).fract()); let r=u.sqrt(); let z=(1.-u).sqrt(); let d=mad(mad([nr[0]*z,nr[1]*z,nr[2]*z],t1,r*ph.cos()),t2,r*ph.sin()); let inv=[1./d[0],1./d[1],1./d[2]];
            let mut st=[0u32;64]; let mut sp=1; let mut best=maxd; while sp>0 { sp-=1; let q=st[sp] as usize; let (mut a,mut c)=(0f32,best); for x in 0..3 { let (l,h)=((b.lo[q][x]-org[x])*inv[x],(b.hi[q][x]-org[x])*inv[x]); a=a.max(l.min(h)); c=c.min(l.max(h)); } if a>c {continue}
                if b.n[q]==0 { st[sp]=q as u32+1; st[sp+1]=b.r[q]; sp+=2; continue }
                for &t in &b.t[b.a[q] as usize..(b.a[q]+b.n[q]) as usize] { let t=t as usize; let (a0,a1,a2)=(g(f[t*3]),g(f[t*3+1]),g(f[t*3+2])); let (e1,e2)=(sub(a1,a0),sub(a2,a0)); let h=cross(d,e2); let dt=dot(e1,h); if dt.abs()<1e-12 {continue} let iv=1./dt; let sv=sub(org,a0); let u=dot(sv,h)*iv; if u<0.||u>1. {continue} let qv=cross(sv,e1); let w=dot(d,qv)*iv; if w<0.||u+w>1. {continue} let tt=dot(e2,qv)*iv; if tt>1e-5&&tt<best {best=tt;} } }
            if best<maxd { occ+=1.-(best/maxd).powf(0.7); } }
        *o.at(i)=1.-occ/rays as f32; });
}
// ---------- small z-buffer viewer: returns triangle id and barycentrics per pixel. vc: clip x y (pixels), 1/w
#[no_mangle] pub unsafe extern "C" fn zras(vp:*const f32,f:*const i32,nf:usize,w:usize,h:usize,id:*mut i32,ba:*mut f32,zb:*mut f32){
    let f=from_raw_parts(f,nf*3); let g=|i:i32|{ let i=i as usize; [*vp.add(i*3),*vp.add(i*3+1),*vp.add(i*3+2)] };
    for t in 0..nf { let (a,b,c)=(g(f[t*3]),g(f[t*3+1]),g(f[t*3+2])); if a[2]<=0.||b[2]<=0.||c[2]<=0. {continue} let ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]); if ar.abs()<1e-9 {continue}
        let x0=a[0].min(b[0]).min(c[0]).floor().max(0.) as usize; let x1=((a[0].max(b[0]).max(c[0]).ceil()).max(0.) as usize).min(w); let y0=a[1].min(b[1]).min(c[1]).floor().max(0.) as usize; let y1=((a[1].max(b[1]).max(c[1]).ceil()).max(0.) as usize).min(h);
        for y in y0..y1 {for x in x0..x1 { let p=[x as f32+0.5,y as f32+0.5]; let u=((b[0]-p[0])*(c[1]-p[1])-(b[1]-p[1])*(c[0]-p[0]))/ar; let v=((c[0]-p[0])*(a[1]-p[1])-(c[1]-p[1])*(a[0]-p[0]))/ar; let q=1.-u-v; if u<0.||v<0.||q<0. {continue}
            let z=u*a[2]+v*b[2]+q*c[2]; let k=y*w+x; if z<=*zb.add(k) {continue} *zb.add(k)=z; *id.add(k)=t as i32; *ba.add(k*2)=u*a[2]/z; *ba.add(k*2+1)=v*b[2]/z; }} }
}
