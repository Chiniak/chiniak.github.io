// Mapa postepu: tnie widok calego miasta z gry na kafle i zapisuje dane (adresy, zakresy). Uzycie: node zrob.js katalog_wyjsciowy
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');const out=process.argv[2],Q=.18,K=1024;
(async()=>{fs.mkdirSync(out+'/kafle',{recursive:true});const b=await chromium.launch(),p=await b.newPage();p.on('pageerror',e=>console.log('BLAD',e.message));
await p.goto('file://'+path.resolve(__dirname,'../../index.html'));await p.waitForFunction(()=>window.__game&&__game.SPR.flame,null,{timeout:60000});
const d=await p.evaluate(([Q,K])=>{const g=__game;g.startMission(0);window.C=g.plan(Q);
 const W=816,H=608,adr=[],bl=[],ka=[];for(const l of[...g.lots,...g.obiekty.filter(o=>o.lot).map(o=>o.lot)]){const c=l.q?[l.q.cx,l.q.cy]:[l.x0+l.w/2,l.y0+l.h/2];if(l.adr)adr.push([l.adr[0],l.adr[1],Math.round(c[0]),Math.round(c[1])]);
  if(l.q){const q=l.q;bl.push([[-1,-1],[1,-1],[1,1],[-1,1]].map(([a,e])=>{const X=a*q.n/2,Y=e*q.D/2;return[+(q.cx+X*q.c-Y*q.s).toFixed(1),+(q.cy+X*q.s+Y*q.c).toFixed(1)]}))}else ka.push([l.x0,l.y0,l.w,l.h])}
 return{adr,bl,ka,ob:g.obiekty.filter(o=>o.n).map(o=>[o.n,o.x0,o.y0,o.w,o.h])}},[Q,K]);
await p.evaluate(()=>new Promise(r=>{const i=new Image();i.onload=()=>{const c=document.createElement('canvas');c.width=i.width;c.height=i.height;c.getContext('2d').drawImage(i,0,0);window.C=c;r()};i.src=C}));
const wym=await p.evaluate(()=>[C.width,C.height]);let n=0,kb=0;const sa=[];
for(let y=0;y*K<wym[1];y++)for(let x=0;x*K<wym[0];x++){const u=await p.evaluate(([x,y,K])=>{const c=document.createElement('canvas');c.width=c.height=K;const g=c.getContext('2d');g.drawImage(C,-x*K,-y*K);const a=g.getImageData(0,0,K,K).data;let m=0;for(let i=0;i<a.length;i+=4*97)m=Math.max(m,a[i]+a[i+1]+a[i+2]-60);return m>0?c.toDataURL('image/webp',.8):''},[x,y,K]);if(u){const B=Buffer.from(u.split(',')[1],'base64');fs.writeFileSync(`${out}/kafle/${x}-${y}.webp`,B);n++;kb+=B.length/1024;sa.push(x+'-'+y)}}
fs.writeFileSync(out+'/calosc.webp',Buffer.from((await p.evaluate(()=>{const c=document.createElement('canvas');c.width=2048;c.height=1024;const g=c.getContext('2d');g.imageSmoothingQuality='high';g.drawImage(C,0,0,2048,1024);return c.toDataURL('image/webp',.82)})).split(',')[1],'base64'));
const U=JSON.parse(fs.readFileSync(__dirname+'/../../index.html','utf8').match(/const ADRESY=(\{.*?\});\n/)[1]).u,A={};for(const [i,n,x,y] of d.adr||[]){const u=U[i];A[u+' '+n]??=[u+' '+n,x,y]}
const J=Object.values(A).sort((a,b)=>a[0].localeCompare(b[0],'pl',{numeric:true}));
fs.writeFileSync(out+'/adresy.json','[\n'+J.map(r=>JSON.stringify(r)).join(',\n')+'\n]');
fs.writeFileSync(out+'/zakresy.json',JSON.stringify([{wym,kafle:sa,bloki:d.bl,kamienice:d.ka}]));
fs.copyFileSync(__dirname+'/index.html',out+'/index.html');console.log(JSON.stringify(d.ob));console.log(wym,'kafli',n,'KB',kb|0,'adresow',J.length);await b.close()})()
