import sharp from 'sharp'
const [prefix, times, size = '480', columns = '3'] = process.argv.slice(2)
const w = +size,
  h = (w * 9) / 16,
  n = +columns
let pics = times.split(',')
let grid = await Promise.all(
  pics.map(async (t, i) => ({
    input: await sharp('work/' + prefix + '-' + t + '.png')
      .resize(w)
      .toBuffer(),
    left: (i % n) * w,
    top: Math.floor(i / n) * h,
  })),
)
await sharp({
  create: { width: w * n, height: h * Math.ceil(pics.length / n), channels: 3, background: '#131313' },
})
  .composite(grid)
  .jpeg({ quality: 95 })
  .toFile('work/' + prefix + '-sheet.jpg')
