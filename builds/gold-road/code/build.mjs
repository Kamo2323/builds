import { build } from 'esbuild'
import { FEW, SMALL } from './tools/page.mjs'

for (const [name, entry] of Object.entries({game:'src/pages/game.js', main:'src/game/main.js'})) {
  await build({...FEW, ...SMALL, entryPoints:[entry], write:true, outfile:'dist/'+name+'.js'})
  console.log('Built dist/'+name+'.js')
}
