// Builds out/the-eye.svg, one self-contained animated SVG
import fs from 'fs';
const eye=JSON.parse(fs.readFileSync('build/eye.json'));const rd=p=>fs.readFileSync(p,'utf8');
let ride,rrt;if(fs.existsSync('build/ride.json')&&fs.existsSync('ride.rt.js')&&!process.argv.includes('--stub')){ride=JSON.parse(rd('build/ride.json'));rrt=rd('ride.rt.js')}else{const A=JSON.parse(rd('a_parts.json'));ride={defs:A.defs,layers:[{id:'Rstub',D:1,svg:A.o}]};rrt='var RIDE={init:function(){},update:function(){},eye:function(){return{x:1378,y:344,a:0}}};';console.log('ride: stub')}
const layers=ride.layers.filter(l=>l.id!=='vig').map(l=>`<g class="cam" data-d="${l.D}"><g id="${l.id}">${l.svg}</g></g>`).join('\n');
const svg=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" width="100%" height="100%" style="background:#000"><title>The eye: a bike riding a pelican</title>
<defs>${eye.defs}${ride.defs}<clipPath id="Wclip"><circle id="Wcc" cx="960" cy="548" r="226"/></clipPath><clipPath id="Wf"><rect width="1920" height="1080"/></clipPath></defs>
<g id="film" clip-path="url(#Wf)"><g id="XU">${eye.under}</g><g id="WP"><g id="WC">${layers}</g>${(ride.layers.find(l=>l.id==='vig')||{svg:''}).svg}</g><g id="XO">${eye.over}</g><rect id="Xvig" width="1920" height="1080" fill="url(#Xev)"/></g>
<script><![CDATA[
${rd('timeline.js')}
${rd('eye.rt.js')}
${rrt}
${rd('main.rt.js')}
]]></script></svg>`;
fs.mkdirSync('out',{recursive:true});fs.writeFileSync('out/the-eye.svg',svg);console.log('out/the-eye.svg',(svg.length/1e6).toFixed(1),'MB');
