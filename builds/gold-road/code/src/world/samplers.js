// The card allows 16 samplers in one shader. three.js makes one for every picture, although most are set the same way. With water, light, paint and the concrete in one material that went up to 33.
// This lets pictures with the same settings share one. Call it once before the first shader is made: shareSamplers(renderer). samplers.saved counts.
export const samplers = { saved: 0, most: 0 };
export function shareSamplers(renderer) {
  const backend = renderer.backend; if (!backend || backend.sharesSamplers) return; backend.sharesSamplers = true; const make = backend.createNodeBuilder.bind(backend);
  backend.createNodeBuilder = (object, r) => {
    const b = make(object, r), first = new Map(), other = { vertex: new Map(), fragment: new Map(), compute: new Map() }, gone = new Set(), uniform = b.getUniformFromNode, types = b._getTextureBindingTypes, code = b.buildCode; if (!uniform || !types || !code) return b;
    const look = (node, stage) => { const t = node.value, k = types.call(b, node, stage).samplerType; return t && k ? [k, !!t.isDepthTexture, t.compareFunction ?? '-', t.type, t.magFilter, t.minFilter, t.wrapS, t.wrapT, t.wrapR ?? '-', t.anisotropy, !!t.isCubeTexture, t.isRenderTargetTexture ? 'rt' : ''].join() : null; };
    b.getUniformFromNode = function (node, type, stage, name) {
      const had = this.uniforms[stage]?.length, u = uniform.call(this, node, type, stage, name); if (this.uniforms[stage]?.length === had) return u;       // seen before
      const gpu = this.getDataFromNode(node, stage, this.globalCache).uniformGPU; if (!Array.isArray(gpu) || gpu.length !== 2 || !gpu[0].isSampler) return u;
      const key = look(u.node, stage); if (!key) return u; const k = stage + '|' + u.groupNode.name + '|' + key, was = first.get(k); if (!was) { first.set(k, u.name); return u; }
      const list = this.getBindGroupArray(u.groupNode.name, stage), i = list.indexOf(gpu[0]); if (i < 0) return u; list.splice(i, 1); other[stage].set(u.name, was); gone.add(stage + u.name); gone.add(u.node); samplers.saved++; return u;
    };
    b._getTextureBindingTypes = function (node, stage) { const t = types.call(this, node, stage); if (!gone.has(node)) return t; const u = this.uniforms[stage].find(q => q.node === node && gone.has(stage + q.name)); return u ? { ...t, samplerType: null } : t; };
    b.buildCode = function (...a) { const r = code.apply(this, a), put = (s, m) => m.size && s ? s.replace(/\b(\w+?)_sampler\b/g, (all, n) => m.has(n) ? m.get(n) + '_sampler' : all) : s; if (this.vertexShader) this.vertexShader = put(this.vertexShader, other.vertex); if (this.fragmentShader) { this.fragmentShader = put(this.fragmentShader, other.fragment); samplers.most = Math.max(samplers.most, (this.fragmentShader.match(/var \w+_sampler\s*:/g) || []).length); } if (this.computeShader) this.computeShader = put(this.computeShader, other.compute); return r; };
    return b;
  };
}
