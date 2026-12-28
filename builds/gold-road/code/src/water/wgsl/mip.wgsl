@group(0) @binding(0) var S: texture_2d<f32>;
@group(0) @binding(1) var D: texture_storage_2d<rgba16float, write>;
@compute @workgroup_size(8, 8) fn down(@builtin(global_invocation_id) g: vec3u) {
  let p = g.xy * 2u; let s = textureDimensions(S); let q = min(p + 1u, s - 1u);
  textureStore(D, g.xy, .25 * (textureLoad(S, p, 0) + textureLoad(S, vec2u(q.x, p.y), 0) + textureLoad(S, vec2u(p.x, q.y), 0) + textureLoad(S, q, 0)));
}
