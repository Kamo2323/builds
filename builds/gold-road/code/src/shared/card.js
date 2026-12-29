// Which graphics card. One place asks, so the question "can it play?" (src/game/able.js) and the start itself (ctx.js, and three.js through `power`) go the same way.
// First the wish for the strongest card. A browser that answers null to the wish may still have a card, so it is asked again without one.
//   const c = await card()    null: the browser gives none. { adapter, power }: power is what the renderer has to ask with, undefined for no wish
export async function card(gpu = globalThis.navigator?.gpu) {
  for (const power of ['high-performance', undefined]) try { const adapter = await gpu.requestAdapter(power ? { powerPreference: power } : undefined); if (adapter) return { adapter, power }; } catch {}
  return null;
}
