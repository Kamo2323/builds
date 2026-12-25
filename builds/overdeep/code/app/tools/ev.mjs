// node tools/ev.mjs "<async js returning a value>" [query] : evaluate in the held game
import { open } from './browser.mjs';
const { page, close } = await open('?hold' + (process.argv[3] ? '&' + process.argv[3] : '')); try { await page.waitForFunction(() => window.G?.ready || window.G?.failed, null, { timeout: 60000 }); console.log(JSON.stringify(await page.evaluate(`(async()=>{${process.argv[2]}})()`), null, 1)); } catch (e) { console.log('FAIL', String(e).slice(0, 800)); } await close(); process.exit(0);
