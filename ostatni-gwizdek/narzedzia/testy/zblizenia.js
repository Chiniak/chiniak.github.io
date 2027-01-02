const {chromium}=require('playwright');const S=__dirname+'/../wyniki/';
const M=[[['start',null,1],['brama',90,448,1],['zamek',28,467,.8],['rynek',74,495,.8],['lyna',50,555,.7],['jana_pawla',125,400,.7]],[['dworzec',402,54,.7],['bema',297,131,.6],['stadion',758,356,.6],['kormoran',640,500,.6],['kosciuszki',303,410,.6],['urania',488,450,.6]]];
(async()=>{const b=await chromium.launch(),er=[];
await Promise.all([0,1].map(async mi=>{const p=await b.newPage({viewport:{width:1280,height:800}});p.on('pageerror',e=>er.push(mi+' '+e.stack.slice(0,400)));
await p.goto('file://'+require('path').resolve(__dirname,'../../index.html'));await p.waitForFunction(()=>window.__game&&__game.SPR.flood,null,{timeout:60000});
await p.evaluate(mi=>__game.startMission(mi),mi);
for(const [n,x,y,z] of M[mi]){const sx=x===null?null:x;await p.evaluate(([x,y,z])=>{const c=__game.S.ents.find(e=>e.k=='crew');__game.setZoom(z);x===null?__game.centerOn(c.x,c.y):__game.centerOn(x*32,y*32)},x===null?[null,0,y]:[x,y,z]);await p.waitForTimeout(1600);await p.screenshot({path:S+`z${mi}_${n}.png`,clip:{x:0,y:0,width:1280,height:715}})}}));
console.log('bledy',er);await b.close()})()
