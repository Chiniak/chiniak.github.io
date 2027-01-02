const {chromium}=require('playwright');(async()=>{const mi=+process.argv[2],b=await chromium.launch(),er=[];const p=await b.newPage({viewport:{width:1280,height:800}});p.on('pageerror',e=>er.push(e.stack.slice(0,400)));
await p.goto('file://'+require('path').resolve(__dirname,'../../index.html'));await p.waitForFunction(()=>window.__game&&__game.SPR.flood,null,{timeout:60000});
const fps=async(x,y,z)=>p.evaluate(([x,y,z])=>new Promise(r=>{__game.setZoom(z);__game.centerOn(x*32,y*32);let n=0,t0=0,m=0,l=0;const f=t=>{if(!t0&&n++>25){t0=l=t;n=0}else if(t0){n++;m=Math.max(m,t-l);l=t}if(t0&&t-t0>2500)r([Math.round(n/2.5),m|0]);else requestAnimationFrame(f)};requestAnimationFrame(f)}),[x,y,z]);
await p.evaluate(mi=>__game.startMission(mi),mi);
console.log('fps [fps,najdłuższa klatka ms]',JSON.stringify([await fps(75,490,1),await fps(75,490,.5),await fps(300,400,.5),await fps(640,500,.5)]));
console.log(await p.evaluate(()=>{const g=__game,S=g.S,o={};const sim=(s,f)=>{for(let i=0;i<s*20;i++){g.update(.05);f&&f(i)}};
 // 1. ludzie i patrole przez 150 s: gdzie chodzą i jeżdżą
 const C=g.cls,kl=e=>C[(e.y/32|0)*816+(e.x/32|0)];let ped=[0,0,0,0,0,0,0],pc=[0,0,0,0,0,0,0];const pos0=S.ents.filter(e=>e.k=='ped').map(e=>[e,e.x,e.y]);const droga=new Map();let sciana=0;
 let L=S.ents.find(e=>e.k=='crew'&&e.role=='leader');for(const e of S.ents)if(e.k=='crew')e.hp=e.mhp=99999;const pp=new Map();
 const t0=performance.now();
 sim(60,i=>{if(i%10)return;for(const e of S.ents){if(e.k=='ped'){ped[kl(e)]++;if(!g.free(e.x,e.y))sciana++;const q=pp.get(e)||[e.x,e.y];droga.set(e,(droga.get(e)||0)+Math.hypot(e.x-q[0],e.y-q[1]));pp.set(e,[e.x,e.y])}if(e.k=='pcar'&&!e.gone&&e.st=='cruise')pc[kl(e)]++}});
 o.msNaKlatke=((performance.now()-t0)/1200).toFixed(2);o.piesi_klasy=ped;o.radiowoz_klasy=pc;o.wScianie=sciana;o.piesi_stoja=[...droga.values()].filter(d=>d<120).length;
 // 2. droga piechotą do celu
 for(const e of S.ents)if(e.k=='rival'||e.k=='cop'||e.k=='pcar')e.gone=1;S.sel=S.ents.filter(e=>e.k=='crew').map(e=>e.id);const t1=S.t;S.phase='play';g.command(g.goal.zx,g.goal.zy);let dosz=0;
 for(let i=0;i<20*700&&S.phase=='play';i++){g.update(.05);for(const e of S.ents)if(e.k=='cop'||e.k=='pcar')e.gone=1;if(i%200==0)for(const u of S.ents)if(u.k=='crew'&&!u.path.length&&Math.hypot(u.x-g.goal.zx,u.y-g.goal.zy)>60)g.command(g.goal.zx,g.goal.zy)}
 o.dojscie=[S.phase,S.res&&S.res.win,(S.t-t1)|0];return JSON.stringify(o)}));
console.log(await p.evaluate(mi=>{const g=__game,o={};g.startMission(mi);const S=g.S,C=g.cls;for(const e of S.ents)if(e.k=='rival')e.gone=1;
 // 3. motocyklista i auto
 const u=S.ents.find(e=>e.role=='biker'),c=S.ents.filter(e=>e.k=='car').sort((a,b)=>Math.hypot(a.x-u.x,a.y-u.y)-Math.hypot(b.x-u.x,b.y-u.y))[0];o.autoBlisko=[Math.hypot(c.x-u.x,c.y-u.y)|0,c.ci];S.sel=[u.id];u.x=c.x+16;u.y=c.y+16;g.useAbility('biker');for(let i=0;i<60;i++)g.update(.05);
 o.wsiadl=!!u.car;if(u.car){const a=S.ents.find(e=>e.id==u.car);S.sel=[u.id];g.command(g.goal.zx,g.goal.zy);let d=0,n=0,j=0,x=a.x,y=a.y,k=0;for(;k<20*70&&a.path.length;k++){g.update(.05);d+=Math.hypot(a.x-x,a.y-y);x=a.x;y=a.y;n++;if(C[(y/32|0)*816+(x/32|0)]==1||C[(y/32|0)*816+(x/32|0)]==3)j++}o.jazda={px:d|0,s:k/20|0,procJezdnia:Math.round(j/n*100),doCelu:Math.hypot(a.x-g.goal.zx,a.y-g.goal.zy)|0}}
 // 4. świadek dzwoni
 g.startMission(mi);const Q=g.S,P=Q.ents.filter(e=>e.k=='ped');for(const e of Q.ents)if(e.k=='rival'||e.k=='cop'||e.k=='pcar')e.gone=1;let zgl=0,prob=0;for(const e of P.slice(0,12)){if(e.st!='idle')continue;prob++;g.addHeat(5,e.x+10,e.y)}let h=0;for(let i=0;i<20*90;i++){g.update(.05);h=Math.max(h,Q.heat)}o.swiadkowie={prob,alarm:h|0,radiowozy:Q.ents.filter(e=>e.k=='pcar').length,dzwonia:P.filter(e=>e.st=='torun').length};
 return JSON.stringify(o)},mi));
console.log('bledy',er);await b.close()})()
