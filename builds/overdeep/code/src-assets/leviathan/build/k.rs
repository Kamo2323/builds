// Noise, cells and ray occlusion for the Leviathan. Noise functions copied from the Fanback kernel.
// Build: rustc -O -C target-cpu=native --crate-type cdylib -o temp/leviathan/k.dll src-assets/leviathan/build/k.rs
#![allow(static_mut_refs)]
use std::slice::from_raw_parts;
type V = [f32; 3];
fn dot(a: V, b: V) -> f32 { a[0]*b[0]+a[1]*b[1]+a[2]*b[2] }
fn sub(a: V, b: V) -> V { [a[0]-b[0],a[1]-b[1],a[2]-b[2]] }
fn mad(a: V, b: V, t: f32) -> V { [a[0]+b[0]*t,a[1]+b[1]*t,a[2]+b[2]*t] }
fn cross(a: V, b: V) -> V { [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]] }
fn norm(a: V) -> V { let l = dot(a,a).sqrt().max(1e-12); [a[0]/l,a[1]/l,a[2]/l] }
fn lerp(a: f32, b: f32, t: f32) -> f32 { a+(b-a)*t }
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

fn par<F: Fn(usize,usize)+Sync>(n: usize, chunk: usize, f: F) {
    let next=std::sync::atomic::AtomicUsize::new(0);
    let nt=std::thread::available_parallelism().map(|x|x.get()).unwrap_or(4).saturating_sub(3).max(2);
    std::thread::scope(|s| { for _ in 0..nt { s.spawn(|| loop {
        let i=next.fetch_add(chunk,std::sync::atomic::Ordering::Relaxed); if i>=n {break} f(i,(i+chunk).min(n)); }); } });
}
#[derive(Clone,Copy)] struct P<T>(*mut T); unsafe impl<T> Sync for P<T>{} unsafe impl<T> Send for P<T>{}
impl<T> P<T>{ fn at(&self,i:usize)->*mut T{ unsafe{self.0.add(i)} } }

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
// ---- bounding volume tree over triangles, any hit rays
struct Nd { lo: V, hi: V, a: u32, n: u32 } // n>0 leaf: tris a..a+n, else children a, a+1
fn build(t:&[f32], ix:&mut [u32], base:usize, c:&[V], nd:&mut Vec<Nd>, me:usize) {
    let (mut lo,mut hi,mut cl,mut ch)=([9e9f32;3],[-9e9f32;3],[9e9f32;3],[-9e9f32;3]);
    for &i in ix.iter() { let q=&t[i as usize*9..i as usize*9+9]; for k in 0..9 { lo[k%3]=lo[k%3].min(q[k]); hi[k%3]=hi[k%3].max(q[k]); } for k in 0..3 { cl[k]=cl[k].min(c[i as usize][k]); ch[k]=ch[k].max(c[i as usize][k]); } }
    nd[me].lo=lo; nd[me].hi=hi; if ix.len()<=4 { nd[me].a=base as u32; nd[me].n=ix.len() as u32; return }
    let mut ax=0; for k in 1..3 { if ch[k]-cl[k]>ch[ax]-cl[ax] {ax=k} } let m=ix.len()/2; ix.select_nth_unstable_by(m,|a,b| c[*a as usize][ax].total_cmp(&c[*b as usize][ax]));
    let l=nd.len(); for _ in 0..2 { nd.push(Nd{lo,hi,a:0,n:0}); } nd[me].a=l as u32; nd[me].n=0; let (x,y)=ix.split_at_mut(m); build(t,x,base,c,nd,l); build(t,y,base+m,c,nd,l+1);
}
fn hit(t:&[f32], ix:&[u32], nd:&[Nd], o:V, d:V, far:f32)->f32 {
    let inv=[1./d[0],1./d[1],1./d[2]]; let mut st=[0u32;64]; let mut s=1; let mut best=far;
    while s>0 { s-=1; let q=&nd[st[s] as usize]; let (mut a,mut b)=(0f32,best); for k in 0..3 { let (u,v)=((q.lo[k]-o[k])*inv[k],(q.hi[k]-o[k])*inv[k]); a=a.max(u.min(v)); b=b.min(u.max(v)); } if a>b {continue}
        if q.n==0 { st[s]=q.a; st[s+1]=q.a+1; s+=2; continue }
        for j in q.a..q.a+q.n { let i=ix[j as usize] as usize*9; let p=[t[i],t[i+1],t[i+2]]; let e1=sub([t[i+3],t[i+4],t[i+5]],p); let e2=sub([t[i+6],t[i+7],t[i+8]],p); let h=cross(d,e2); let det=dot(e1,h); if det.abs()<1e-9 {continue} let f=1./det; let w=sub(o,p); let u=f*dot(w,h); if u<0.||u>1. {continue} let g=cross(w,e1); let v=f*dot(d,g); if v<0.||u+v>1. {continue} let l=f*dot(e2,g); if l>1e-3&&l<best {best=l} } }
    best
}
// soft occlusion at points: cosine rays, hits count less the further away they are
#[no_mangle] pub unsafe extern "C" fn occl(tr:*const f32,nt:usize,pp:*const f32,np:*const f32,n:usize,rays:usize,far:f32,out:*mut f32){
    let t=from_raw_parts(tr,nt*9); let p=from_raw_parts(pp,n*3); let m=from_raw_parts(np,n*3); let c:Vec<V>=(0..nt).map(|i|{let q=&t[i*9..i*9+9];[(q[0]+q[3]+q[6])/3.,(q[1]+q[4]+q[7])/3.,(q[2]+q[5]+q[8])/3.]}).collect();
    let mut ix:Vec<u32>=(0..nt as u32).collect(); let mut nd=vec![Nd{lo:[0.;3],hi:[0.;3],a:0,n:0}]; build(t,&mut ix,0,&c,&mut nd,0); let o=P(out);
    par(n,512,|a,b| for i in a..b { let q=[p[i*3],p[i*3+1],p[i*3+2]]; let nn=norm([m[i*3],m[i*3+1],m[i*3+2]]); let up=if nn[1].abs()<0.9 {[0.,1.,0.]} else {[1.,0.,0.]}; let u=norm(cross(up,nn)); let v=cross(nn,u); let r0=(hash(i as i32,7,3,5)&65535) as f32/65536.; let mut s=0f32;
        for k in 0..rays { let e=(k as f32+0.5)/rays as f32; let ph=6.2831853*((k as f32*0.618034+r0)%1.); let r=e.sqrt(); let z=(1.-e).sqrt(); let (x,y)=(r*ph.cos(),r*ph.sin()); let d=[u[0]*x+v[0]*y+nn[0]*z,u[1]*x+v[1]*y+nn[1]*z,u[2]*x+v[2]*y+nn[2]*z]; let h=hit(t,&ix,&nd,mad(q,nn,0.04),d,far); s+=(h/far).sqrt().min(1.); } *o.at(i)=s/rays as f32; });
}
