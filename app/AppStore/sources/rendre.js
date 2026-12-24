// node rendre.js <page.html|svg> <sortie.png> <largeur> <hauteur> [transparent] [échelle]
const {chromium}=require('playwright');(async()=>{const [,,f,o,w,h,t,e]=process.argv;const b=await chromium.launch();
const p=await b.newPage({viewport:{width:+w,height:+h},deviceScaleFactor:+(e||1)});await p.goto('file://'+require('path').resolve(f));
if(f.endsWith('.svg'))await p.evaluate(()=>{const s=document.documentElement;s.setAttribute('width','100%');s.setAttribute('height','100%')});
await p.evaluate(()=>document.fonts&&document.fonts.ready);await p.screenshot({path:o,omitBackground:t==='transparent'});await b.close()})()
