import sharp from 'sharp'
import fs from 'node:fs'
for (const n of fs.readdirSync('art').filter((f) => f.endsWith('.png'))) {
  const im = sharp('art/' + n)
  let { width, height, channels } = await im.metadata()
  console.log(n, width, height, channels)
  await im
    .resize(490)
    .flatten({ background: '#555e64' })
    .jpeg()
    .toFile('work/' + n + '.jpg')
}
