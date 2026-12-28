// One dimensional inverse or forward Fourier transform of every row or column, two complex numbers at once (xy and zw).
// N must be a power of two. The whole line lives in workgroup memory, so one dispatch does one direction.
override N: u32 = 256u;
override LOG: u32 = 8u;
override COL: u32 = 0u;      // 0 rows, 1 columns
override SIGN: f32 = 1.0;    // +1 inverse (spectrum to space), -1 forward
override SCALE: f32 = 1.0;
@group(0) @binding(0) var<storage, read_write> A: array<vec4f>;
var<workgroup> L: array<vec4f, N>;
fn at(line: u32, i: u32) -> u32 { return select(line * N + i, i * N + line, COL == 1u); }
fn mul(a: vec4f, w: vec2f) -> vec4f { return vec4f(a.x * w.x - a.y * w.y, a.x * w.y + a.y * w.x, a.z * w.x - a.w * w.y, a.z * w.y + a.w * w.x); }
@compute @workgroup_size(64) fn fft(@builtin(workgroup_id) g: vec3u, @builtin(local_invocation_index) li: u32) {
  let line = g.x;
  for (var i = li; i < N; i += 64u) { L[reverseBits(i) >> (32u - LOG)] = A[at(line, i)]; }
  workgroupBarrier();
  for (var s = 1u; s <= LOG; s++) {
    let hf = 1u << (s - 1u);
    for (var k = li; k < N / 2u; k += 64u) {
      let j = k & (hf - 1u); let a = ((k >> (s - 1u)) << s) + j; let b = a + hf;
      let ang = SIGN * 3.14159265358979 * f32(j) / f32(hf);
      let x = L[a]; let y = mul(L[b], vec2f(cos(ang), sin(ang)));
      L[a] = x + y; L[b] = x - y;
    }
    workgroupBarrier();
  }
  for (var i = li; i < N; i += 64u) { A[at(line, i)] = L[i] * SCALE; }
}
