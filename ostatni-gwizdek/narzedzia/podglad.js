// Arkusze podgladu grafik i kadry z gry (Playwright). Uzycie: node podglad.js -> ./podglad_png/
const fs=require('fs');fs.mkdirSync('podglad_png',{recursive:true});const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();
const html=fs.readFileSync(require('path').join(__dirname,'..','index.html'),'utf8');
const grab=n=>{const i=html.indexOf('const '+n+'={');const s=html.indexOf('{',i),e=html.indexOf('}',s);const o={};for(const m of html.slice(s,e).matchAll(/"?([a-zA-Z0-9_]+)"?\s*:\s*"(data:[^"]+)"/g))o[m[1]]=m[2];return o};
const BART=grab('BART'),PORT=grab('PORT');
const p=await b.newPage({viewport:{width:1280,height:800},deviceScaleFactor:2});const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+require('path').join(__dirname,'..','index.html'));await p.waitForTimeout(4000);
const spr=await p.evaluate(()=>{const S=__game.SPR;const u=c=>{const k=c&&(c.toDataURL?c:Object.values(c).find(v=>v&&v.toDataURL));return k?k.toDataURL():null};
 const o={cars:[],items:[],ppl:{}};
 S.car.forEach((c,i)=>o.cars.push([1,5].map(d=>u(c[0][d]))));o.pcar=[1,5].map(d=>u(S.pcar[d]));o.van=[1,5].map(d=>u(S.van[d]));o.burn=[0,1,2].map(i=>u(S.carB[i][1]));
 o.phone=S.phone.flat().map(u);o.kiosk=S.kiosk.map(u);o.bench=[u(S.bench[0])];o.stop=[u(S.stop)];o.tree=S.tree.map(u);
 for(const k in S.h)o.ppl[k]=[1,3].map(d=>u(S.h[k][d][0]));return o});
const css='<style>body{margin:0;padding:28px;background:#4a4d50;color:#eee;font:15px sans-serif;width:1144px}h2{margin:18px 0 8px;font-size:20px}.r{display:flex;flex-wrap:wrap;gap:14px;align-items:flex-end}figure{margin:0;text-align:center}figcaption{font-size:12px;color:#ccc}</style>';
const fig=(s,n,h)=>s?`<figure><img src="${s}" style="height:${h}px"><figcaption>${n}</figcaption></figure>`:'';
const sheet=async(f,body)=>{const q=await b.newPage({viewport:{width:1200,height:600},deviceScaleFactor:2});await q.setContent(css+body);await q.waitForTimeout(500);await q.screenshot({path:'podglad_png/'+f,fullPage:true});await q.close()};
const N=['Maluch czerwony','Polonez beżowy','Nysa błękitna','Maluch biały','Polonez bordowy','Maluch niebieski','Polonez zielony','Maluch żółty'];
await sheet('auta.png','<h2>Auta</h2><div class=r>'+spr.cars.map((c,i)=>c.map(s=>fig(s,N[i],115)).join('')).join('')+'</div><h2>Policja</h2><div class=r>'+spr.pcar.map(s=>fig(s,'Polonez',115)).join('')+spr.van.map(s=>fig(s,'Nysa prewencji',115)).join('')+'</div><h2>Spalone</h2><div class=r>'+spr.burn.map((s,i)=>fig(s,['Maluch','Polonez','Nysa'][i],115)).join('')+'</div>');
await sheet('budynki.png','<h2>Budynki</h2><div class=r>'+Object.keys(BART).map(k=>fig(BART[k],k,k==='stadium'||k==='station'?300:225)).join('')+'</div>');
await sheet('postacie.png','<h2>Portrety</h2><div class=r>'+Object.keys(PORT).filter(k=>k.endsWith('_f')).map(k=>fig(PORT[k],k.slice(0,-2),130)).join('')+'</div><h2>Figurki</h2><div class=r>'+Object.entries(spr.ppl).map(([k,v])=>v.map(s=>fig(s,k,80)).join('')).join('')+'</div><h2>Ulica</h2><div class=r>'+['phone','kiosk','stop','bench','tree'].map(k=>spr[k].map(s=>fig(s,{phone:'budka',kiosk:'kiosk',stop:'przystanek',bench:'ławka',tree:'drzewo'}[k],120)).join('')).join('')+'</div>');
await p.evaluate(()=>__game.startMission(0));await p.waitForTimeout(2500);await p.screenshot({path:'podglad_png/gra1.png'});
const info=await p.evaluate(()=>{const S=__game.S;const c=S.ents.filter(e=>/car|van/.test(e.k)).map(e=>[e.k,e.x|0,e.y|0]);return{keys:Object.keys(S),kinds:[...new Set(S.ents.map(e=>e.k))],c:c.slice(0,10),lots:__game.lots.map(l=>[l.name,l.k||l.type,l.x|0,l.y|0])}});
console.log(JSON.stringify(info).slice(0,3000),errs,Object.keys(spr.ppl));
let i=2;for(const t of [info.c[2],info.c[4]]){await p.evaluate(([x,y])=>{__game.setZoom(1.3,640,400);__game.centerOn(x,y)},[t[1],t[2]]);await p.waitForTimeout(900);await p.screenshot({path:'podglad_png/gra'+(i++)+'.png'})}
await b.close()})();
