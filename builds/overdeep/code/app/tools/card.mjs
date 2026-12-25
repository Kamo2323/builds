// The checks call take() before they use the graphics card and the function it returns when they are done.
// On the PC this was built on, it shared the card with other programs. Here it only ends a check that runs too long: OD_LIMIT=<seconds>, no limit without it.
export async function take(what = 'short check') {
  const sec = +(process.env.OD_LIMIT || 0); if (!sec) return () => {};
  const end = setTimeout(() => { console.log(`${what}: ${sec} seconds are over, this check ends here`); process.exit(4); }, sec * 1000); end.unref(); return () => clearTimeout(end);
}
