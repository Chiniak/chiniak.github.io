/* =====================================================================
   MIASTO: AI cywilów, żeby ulice żyły
   ---------------------------------------------------------------------
   1. GRAF CHODNIKÓW – węzły (waypointy) obiegają każdy kwartał po
      chodniku, a sąsiednie kwartały łączą przejścia dla pieszych (pasy).
      Cywil idzie od węzła do węzła. W węźle losuje dalszą drogę, ale nie
      zawraca, chyba że to ślepy zaułek. Na pasach przyspiesza.
   2. PUNKTY ZAINTERESOWANIA (POI) – ławki, witryny sklepów, przystanki.
      Każdy POI ma sloty (miejsca) i węzeł wejścia na chodniku. Mijając
      ten węzeł, cywil z szansą zależną od swojego typu podchodzi do
      wolnego slotu, siedzi / ogląda / czeka przez losowy czas
      (animacja bezczynności) i wraca na trasę.
   3. ROZMOWY – dwóch spacerowiczów blisko siebie z małą szansą staje,
      obraca się do siebie i przez kilka sekund rozmawia (dymki), potem
      każdy idzie swoją drogą.
   4. ZRÓŻNICOWANIE – typ postaci (PEDS) ustala tempo i upodobania,
      a każdy cywil dostaje dodatkowo własny mnożnik tempa.
   Moduł świadków ma pierwszeństwo: gdy cywil panikuje, biegnie do budki i dzwoni na 997,
   kuca albo leży, zwalnia slot i rozmówcę, a potem wraca do
   najbliższego węzła grafu (tryb 'join').
   ===================================================================== */
const CITY={
 LANE:5,            // odległość ścieżki od krawędzi kwartału (px)
 STEP:2*T,          // co ile px węzeł na prostym odcinku chodnika
 CROSS_SP:1.25,     // na pasach cywile przyspieszają
 TALK_R:44,         // odległość, z której dwóch cywili może zagadać
 TALK_P:.07,        // szansa na rozmowę przy jednym sprawdzeniu pary
 TALK_CHECK:.5,     // co ile sekund sprawdzamy pary
 TALK_T:[3.5,7],    // czas rozmowy (s)
 TALK_CD:[20,40],   // przerwa między rozmowami danego cywila (s)
 POI_CD:[12,28],    // przerwa po wizycie w POI (s)
 IDLE:{bench:[7,16],window:[3,7],stop:[6,14]}, // ile trwa postój w POI
 PEDS:18            // liczba przechodniów na mapie
};
const TALK_LINES=['Widziałeś wynik?','Masz żeton do budki?','Znowu podwyżki…','Leci dziś „Panorama”?','Znowu ci kibice…','Ale zimno dziś.','Idziesz na mecz?','Ceny w sklepie – masakra.','No co ty!','Serio?','Ha ha, no właśnie!','Muszę lecieć…','A u was co?','Słyszałeś syreny?','…'];
const crand=([a,b])=>a+Math.random()*(b-a);

let CG=null;   // graf chodników: {nodes:[{id,x,y,nb:[id],cross:[id],poi:[POI]|null}], pois:[]}

/* ---------- budowa grafu, POI, ławek i przystanków (raz na misję) ---------- */
function cityBuild(){
 const L=CITY.LANE,m=MISSIONS[S.mi],rects=[];
 // prostokąty kwartałów (stadion/dworzec to jeden duży kwartał)
 for(let by=0;by<4;by++)for(let bx=0;bx<6;bx++){
  if(m.goal.some(g=>g[0]===bx&&g[1]===by))continue;
  const b=blk(bx,by);rects.push({x0:b.x0*T,y0:b.y0*T,x1:(b.x0+7)*T,y1:(b.y0+7)*T,pts:[]});
 }
 rects.push({x0:goal.x0*T,y0:goal.y0*T,x1:(goal.x0+goal.w)*T,y1:(goal.y0+goal.h)*T,pts:[],goal:1});
 // obwód ścieżki chodnikowej: parametr s biegnie zgodnie z ruchem wskazówek zegara od lewego górnego rogu
 for(const r of rects){r.lx0=r.x0-L;r.ly0=r.y0-L;r.lx1=r.x1+L;r.ly1=r.y1+L;r.w=r.lx1-r.lx0;r.h=r.ly1-r.ly0;r.per=2*(r.w+r.h)}
 const at=(r,s)=>{s=((s%r.per)+r.per)%r.per;
  if(s<r.w)return[r.lx0+s,r.ly0];s-=r.w;
  if(s<r.h)return[r.lx1,r.ly0+s];s-=r.h;
  if(s<r.w)return[r.lx1-s,r.ly1];s-=r.w;
  return[r.lx0,r.ly1-s]};
 const proj=(r,x,y)=>{ // rzut punktu na obwód -> s
  const c=[[clamp(x,r.lx0,r.lx1),r.ly0,0],[r.lx1,clamp(y,r.ly0,r.ly1),1],[clamp(x,r.lx0,r.lx1),r.ly1,2],[r.lx0,clamp(y,r.ly0,r.ly1),3]];
  let q=c[0],bd=1e9;for(const p of c){const d=Math.hypot(p[0]-x,p[1]-y);if(d<bd){bd=d;q=p}}
  return q[2]===0?q[0]-r.lx0:q[2]===1?r.w+q[1]-r.ly0:q[2]===2?r.w+r.h+r.lx1-q[0]:2*r.w+r.h+r.ly1-q[1]};
 const rectAt=(x,y)=>rects.find(r=>x>=r.x0&&x<=r.x1&&y>=r.y0&&y<=r.y1);

 // 1. przejścia dla pieszych: przy obu końcach każdego odcinka ulicy (tam, gdzie mapa ma namalowane pasy)
 const cross=[];
 for(let i=0;i<7;i++)for(let j=0;j<5;j++){
  for(const y of[(j*10+3)*T+13,(j*10)*T-13]){const a=rectAt(i*10*T-2,y),b=rectAt((i*10+3)*T+2,y);if(a&&b&&a!==b)cross.push({a,ax:a.x1+L,ay:y,b,bx:b.x0-L,by:y})}
  for(const x of[(i*10+3)*T+13,(i*10)*T-13]){const a=rectAt(x,j*10*T-2),b=rectAt(x,(j*10+3)*T+2);if(a&&b&&a!==b)cross.push({a,ax:x,ay:a.y1+L,b,bx:x,by:b.y0-L})}
 }
 cross.forEach(c=>{c.a.pts.push({s:proj(c.a,c.ax,c.ay),c,end:'a'});c.b.pts.push({s:proj(c.b,c.bx,c.by),c,end:'b'})});

 // 2. punkty zainteresowań
 const pois=[];
 const addPoi=(r,k,slots,ok,ax,ay)=>{const p={k,slots:slots.map(([x,y,f])=>({x,y,f,by:0})),ok:ok||(()=>true)};pois.push(p);r.pts.push({s:proj(r,ax,ay),poi:p});return p};
 // 2a. witryny sklepów: dwa okna na fasadę, po dwa miejsca, przodem do szyby
 lots.forEach((l,i)=>{if(l.type!=='shop')return;const r=rectAt((l.x0+l.w/2)*T,(l.y0+l.h/2)*T);if(!r)return;
  const ok=()=>{const s=S.lotS[i];return !s.burnt&&!(s.fire>0)&&!s.looted};
  const hor=l.side==='n'||l.side==='s',len=(hor?l.w:l.h)*T;
  const wall=l.side==='n'?l.y0*T:l.side==='s'?(l.y0+l.h)*T:l.side==='w'?l.x0*T:(l.x0+l.w)*T;
  const out=l.side==='n'||l.side==='w'?-1:1;                                            // strona chodnika
  const face=l.side==='n'?Math.PI/2:l.side==='s'?-Math.PI/2:l.side==='w'?0:Math.PI;     // patrzy na szybę
  for(const q of[.22,.78]){const a=(hor?l.x0:l.y0)*T+len*q;if(Math.abs(a-(hor?l.dx:l.dy))<24)continue;   // nie w drzwiach
   const sl=[a-8,a+8].map(u=>hor?[u,wall+out*2,face]:[wall+out*2,u,face]);
   addPoi(r,'window',sl,ok,hor?a:wall,hor?wall:a)}});
 // 2b. ławki w parkach i na placu, przy krawędzi kwartału, przodem do ulicy
 for(const p of parks){const r=rectAt((p.x0+3.5)*T,(p.y0+3.5)*T);if(!r)continue;
  const sides=[0,1,2,3].sort(()=>rng()-.5).slice(0,p.plaza?4:2);
  for(const sd of sides){const u=(p.plaza?3.5:rng()<.5?1.6:5.4)*T,ins=14;   // w parku omijamy środkową alejkę
   const x=sd===0||sd===2?r.x0+u:sd===1?r.x1-ins:r.x0+ins,y=sd===1||sd===3?r.y0+u:sd===0?r.y0+ins:r.y1-ins;
   const ax=sd%2===0,tx=ax?1:0,ty=ax?0:1,fx=sd===1?1:sd===3?-1:0,fy=sd===0?-1:sd===2?1:0;
   if(!free(x,y)||!free(x-tx*13,y-ty*13)||!free(x+tx*13,y+ty*13))continue;                 // drzewo
   add({k:'bench',x,y,f:sd,rect:ax?[x-13,y-2,x+13,y+2]:[x-2,y-13,x+2,y+13]});
   const face=Math.atan2(fy,fx);
   addPoi(r,'bench',[-8,8].map(d=>[x+tx*d+fx*4,y+ty*d+fy*4,face]),null,x,y)}}
 // 2c. przystanki autobusowe: słupek przy krawężniku, trzy miejsca, ludzie patrzą na jezdnię
 const cand=[];for(const r of rects)if(!r.goal)for(const sd of[1,2])cand.push([r,sd]);   // tylko strony zwrócone do kamery (inaczej zasłania je budynek)
 for(let i=cand.length-1;i>0;i--){const j=Math.floor(rng()*(i+1));[cand[i],cand[j]]=[cand[j],cand[i]]}
 let ns=0;
 for(const [r,sd] of cand){if(ns>=4)break;
  const hor=sd%2===0,len=hor?r.x1-r.x0:r.y1-r.y0,u=len*(.35+rng()*.3);
  const ex=hor?r.x0+u:sd===1?r.x1:r.x0,ey=hor?(sd===0?r.y0:r.y1):r.y0+u;                 // punkt na krawędzi kwartału
  const nx=sd===1?1:sd===3?-1:0,ny=sd===0?-1:sd===2?1:0,tx=hor?1:0,ty=hor?0:1;          // na ulicę / wzdłuż ulicy
  const px=ex+nx*20,py=ey+ny*20;
  if(!free(px,py)||Math.hypot(px-startC.x,py-startC.y)<6*T)continue;
  if(S.ents.some(o=>!o.gone&&/^(bin|kiosk|phone|car|bike|bench|stop)$/.test(o.k)&&Math.hypot(o.x-px,o.y-py)<52))continue;
  if(lots.some(l=>Math.hypot(l.dx-px,l.dy-py)<44))continue;
  if(cross.some(c=>Math.hypot(c.ax-ex,c.ay-ey)<56||Math.hypot(c.bx-ex,c.by-ey)<56))continue;
  const W2=(a,c)=>[ex+tx*a+nx*c,ey+ty*a+ny*c];                                            // punkt: a wzdłuż, c w poprzek
  add({k:'stop',x:px,y:py,rect:[px-3,py-3,px+3,py+3],mk:[W2(-40,24),W2(24,24),W2(24,42),W2(-40,42)],hor});
  addPoi(r,'stop',[-12,-28,12].map(d=>[...W2(d,12),Math.atan2(ny,nx)]),null,ex,ey);ns++}

 // 3. węzły: rogi, punkty co STEP, końce pasów i wejścia do POI, połączone po obwodzie
 const nodes=[],mk=(x,y)=>{const n={id:nodes.length,x,y,nb:[],cross:[],poi:null};nodes.push(n);return n};
 for(const r of rects){
  const reg=[];let acc=0;
  for(const len of[r.w,r.h,r.w,r.h]){const k=Math.max(1,Math.round(len/CITY.STEP));for(let i=0;i<k;i++)reg.push({s:acc+len*i/k,corner:i===0});acc+=len}
  const sp=r.pts,keep=reg.filter(p=>p.corner||!sp.some(q=>Math.abs(q.s-p.s)<14));        // regularne ustępują specjalnym
  const all=[...keep,...sp].sort((a,b)=>a.s-b.s),ring=[];
  for(const p of all){let n=ring[ring.length-1];
   if(!(n&&p.s-n.s0<6&&!p.corner&&!n.corner)){const [x,y]=at(r,p.s);n=mk(x,y);n.s0=p.s;ring.push(n)}
   if(p.c)p.c[p.end+'n']=n;
   if(p.poi){(n.poi=n.poi||[]).push(p.poi);p.poi.node=n.id}}
  ring.forEach((n,i)=>{const o=ring[(i+1)%ring.length];if(o!==n){n.nb.push(o.id);o.nb.push(n.id)}});
 }
 for(const c of cross){const a=c.an,b=c.bn;if(!a||!b)continue;a.nb.push(b.id);b.nb.push(a.id);a.cross.push(b.id);b.cross.push(a.id)}
 CG={nodes,pois};
}

/* ---------- przechodnie ---------- */
function citySpawn(){
 for(let k=0,tries=0;k<CITY.PEDS&&tries<600;tries++){const n=CG.nodes[ri(0,CG.nodes.length-1)];
  if(Math.hypot(n.x-startC.x,n.y-startC.y)<7*T||!n.nb.length)continue;
  const e=addPed(k%PEDS.length,n.x,n.y);e.ai='walk';e.prev=n.id;e.n=n.nb[ri(0,n.nb.length-1)];k++}
}
const cityNearest=(x,y)=>{let b=CG.nodes[0],bd=1e9;for(const n of CG.nodes){const d=Math.hypot(n.x-x,n.y-y);if(d<bd){bd=d;b=n}}return b};
// Prosty ruch po prostej (chodnik jest wolny z definicji). Zwraca true po dojściu.
function cityMove(e,tx,ty,sp,dt){const dx=tx-e.x,dy=ty-e.y,d=Math.hypot(dx,dy);
 if(d<1.5){e.x=tx;e.y=ty;return true}
 const s=Math.min(d,sp*dt);e.x+=dx/d*s;e.y+=dy/d*s;e.ws=((e.ws||0)+s*.2)%628;e.mv=S.t;e.face=Math.atan2(dy,dx);return s>=d}
// Dotarł do węzła: może skręcić do POI, inaczej wybiera kolejny węzeł bez zawracania.
function cityArrive(e,n,canPoi){
 if(canPoi&&n.poi&&e.poiCd<=0)for(const p of n.poi){
  if(!p.ok()||Math.random()>=(PEDS[e.v].poi[p.k]||0))continue;
  const fr=p.slots.filter(s=>!s.by||!byId(s.by));if(!fr.length)continue;
  const sl=fr[Math.floor(Math.random()*fr.length)];sl.by=e.id;e.poi=p;e.slot=sl;e.node=n.id;e.ai='toPoi';return}
 let opts=n.nb.filter(id=>id!==e.prev);if(!opts.length)opts=n.nb;                          // ślepy zaułek: wolno zawrócić
 e.prev=n.id;e.n=opts[Math.floor(Math.random()*opts.length)];
}
function cityLeavePoi(e){if(e.slot)e.slot.by=0;e.slot=null;e.poi=null;e.ai='back';e.poiCd=crand(CITY.POI_CD)}
function cityEndTalk(e){e.talk=null;e.mate=0;e.ai='walk';e.talkCd=crand(CITY.TALK_CD)}
const cityTalker=e=>e.talk&&(e.talk.turn===0?e.talk.a:e.talk.b)===e.id;
// Wywoływane, gdy moduł świadków przejmuje cywila (panika, telefon, pobicie…).
function cityDrop(e){
 if(e.slot){e.slot.by=0;e.slot=null;e.poi=null}
 if(e.talk){const o=byId(e.mate);if(o&&o.talk===e.talk)cityEndTalk(o);e.talk=null;e.mate=0}
 e.ai='join';e.n=-1;e.path=[];
}
// Spokojne życie cywila (st==='idle'): maszyna stanów e.ai
function cityWalk(e,dt){
 e.poiCd-=dt;e.talkCd-=dt;const N=CG.nodes;
 switch(e.ai){
  case 'join':{                                   // wraca na chodnik najkrótszą drogą
   if(!N[e.n]){const n=cityNearest(e.x,e.y);e.n=n.id;e.path=[];e.jt=0}
   const n=N[e.n];e.jt+=dt;
   if(Math.hypot(n.x-e.x,n.y-e.y)<4){e.prev=-1;e.ai='walk';cityArrive(e,n,false);return}
   if(e.jt>8){cityMove(e,n.x,n.y,e.spd,dt);return}              // awaryjnie: prosto do węzła
   if(!e.path.length){e.path=astar(e.x,e.y,n.x,n.y);e.path.push([n.x,n.y])}
   stepMove(e,e.spd,dt);return}
  case 'walk':{                                   // idzie do węzła e.n
   const n=N[e.n],onCross=e.prev>=0&&N[e.prev].cross.includes(n.id);
   if(cityMove(e,n.x,n.y,e.spd*(onCross?CITY.CROSS_SP:1),dt))cityArrive(e,n,true);return}
  case 'toPoi':{                                  // podchodzi do slotu
   if(!e.poi.ok()){cityLeavePoi(e);return}
   if(cityMove(e,e.slot.x,e.slot.y,e.spd*.8,dt)){e.ai='idle';e.face=e.slot.f;e.idleT=crand(CITY.IDLE[e.poi.k]);e.lookT=1+Math.random()*2}
   return}
  case 'idle':{                                   // siedzi / ogląda witrynę / czeka na autobus
   e.idleT-=dt;e.lookT-=dt;
   // separacja mogła go przesunąć: powoli wraca na miejsce (bez animacji chodu)
   const dx=e.slot.x-e.x,dy=e.slot.y-e.y,d=Math.hypot(dx,dy);if(d>1){const s=Math.min(d,20*dt);e.x+=dx/d*s;e.y+=dy/d*s}
   if(e.lookT<=0){e.lookT=1.5+Math.random()*3;                   // rozgląda się; na przystanku wypatruje autobusu
    e.face=e.slot.f+(Math.random()<.5?0:(Math.random()-.5)*(e.poi.k==='stop'?3.2:1.6))}
   if(e.idleT<=0||!e.poi.ok())cityLeavePoi(e);return}
  case 'back':{                                   // wraca do węzła wejścia i idzie dalej
   const n=N[e.node];if(cityMove(e,n.x,n.y,e.spd,dt)){e.ai='walk';cityArrive(e,n,false)}return}
  case 'talk':{                                   // rozmowa
   const t=e.talk,o=byId(e.mate);
   if(!o||o.talk!==t){cityEndTalk(e);return}
   e.face=Math.atan2(o.y-e.y,o.x-e.x);
   if(t.a===e.id){t.t-=dt;t.sayT-=dt;           // licznik prowadzi jeden z rozmówców
    if(t.sayT<=0){t.turn^=1;t.sayT=1.3+Math.random()*1.1;t.line=TALK_LINES[Math.floor(Math.random()*TALK_LINES.length)]}
    if(t.t<=0){cityEndTalk(o);cityEndTalk(e)}}
   return}
 }
}
// Raz na klatkę: szukanie par do rozmowy (co TALK_CHECK s)
function cityTick(dt){
 S.talkT=(S.talkT||0)-dt;if(S.talkT>0)return;S.talkT=CITY.TALK_CHECK;
 const ps=S.ents.filter(e=>e.k==='ped'&&!e.gone&&e.st==='idle'&&!(e.down>0)&&e.ai==='walk'&&e.talkCd<=0);
 for(let i=0;i<ps.length;i++)for(let j=i+1;j<ps.length;j++){const a=ps[i],b=ps[j];
  if(a.ai!=='walk'||b.ai!=='walk'||dist(a,b)>CITY.TALK_R||!los(a.x,a.y,b.x,b.y))continue;
  if(Math.random()>=CITY.TALK_P*(PEDS[a.v].talk+PEDS[b.v].talk)/2)continue;
  const tk={a:a.id,b:b.id,t:crand(CITY.TALK_T),turn:Math.random()<.5?0:1,sayT:0,line:''};
  a.ai=b.ai='talk';a.talk=b.talk=tk;a.mate=b.id;b.mate=a.id}
}

/* ---------- rysowanie ---------- */
// Animacje bezczynności i rozmowy. Zwraca false, gdy cywil rysuje się zwyczajnie.
function cityDrawPed(e,x,y,t){
 if(e.down>0||e.st!=='idle')return false;
 if(e.ai==='idle'&&e.poi){ctx.save();ctx.translate(x,y);
  if(e.poi.k==='bench')ctx.scale(1.04,.74);                                   // siedzi: sylwetka przysiada
  else{ctx.scale(1,1+.018*Math.sin(t*2.3+e.id));if(e.poi.k==='window')ctx.rotate(.04*Math.sin(t*.7+e.id))}  // oddech, lekkie pochylenie
  drawHuman(e,0,0);ctx.restore();return true}
 if(e.ai==='talk'&&e.talk){const sp=cityTalker(e);ctx.save();ctx.translate(x,y);
  ctx.scale(1,1+(sp?.03*Math.abs(Math.sin(t*7+e.id)):.012*Math.sin(t*2+e.id)));if(sp)ctx.rotate(.06*Math.sin(t*4.5+e.id));   // gestykuluje, gdy mówi
  drawHuman(e,0,0);ctx.restore();return true}
 return false}
function cityBubble(txt,x,y){ctx.font='600 11px Barlow';ctx.textAlign='center';const w=ctx.measureText(txt).width+12,h=17;
 ctx.fillStyle='rgba(245,242,232,.94)';rr(ctx,x-w/2,y-h,w,h,6);ctx.fill();ctx.beginPath();ctx.moveTo(x-4,y-.5);ctx.lineTo(x+1,y+6);ctx.lineTo(x+4,y-.5);ctx.fill();
 ctx.fillStyle='#22252b';ctx.fillText(txt,x,y-5)}
// Namalowana zatoczka autobusowa (warstwa podłoża, współrzędne świata)
function cityGround(){for(const o of S.ents)if(o.k==='stop'&&o.mk){ctx.strokeStyle='rgba(255,205,60,.5)';ctx.lineWidth=2;ctx.beginPath();o.mk.forEach((p,i)=>i?ctx.lineTo(p[0],p[1]):ctx.moveTo(p[0],p[1]));ctx.closePath();ctx.stroke();
 const cx=(o.mk[0][0]+o.mk[2][0])/2,cy=(o.mk[0][1]+o.mk[2][1])/2;ctx.save();ctx.translate(cx,cy);if(!o.hor)ctx.rotate(Math.PI/2);ctx.fillStyle='rgba(255,205,60,.45)';ctx.font='700 11px Barlow';ctx.textAlign='center';ctx.fillText('PRZYSTANEK',0,4);ctx.restore()}}
// Sprite'y: ławka (4 kierunki, sd = strona, w którą patrzy siedzący: 0 -y, 1 +x, 2 +y, 3 -x) i słupek przystanku
function renderBench(sd){return propCanvas(64,48,32,32,(g,rot,pj)=>{
 const ax=sd%2===0,back=sd===0||sd===3?1:-1;                                  // oparcie po stronie przeciwnej do patrzenia
 const B=(a0,a1,c0,c1,z0,z1,col)=>solid(g,rot,pj,ax?[a0,a1,c0,c1,z0]:[c0,c1,a0,a1,z0],ax?[a0,a1,c0,c1,z1]:[c0,c1,a0,a1,z1],f=>poly(g,f.pts,kc(col,f.k)));
 poly(g,(ax?[[-15,-6,0],[15,-6,0],[15,6,0],[-15,6,0]]:[[-6,-15,0],[6,-15,0],[6,15,0],[-6,15,0]]).map(pj),'rgba(0,0,0,.4)');
 const bk=()=>{for(const a of[-11,11])B(a-1,a+1,back>0?2.6:-4,back>0?4:-2.6,6,10,'#2a2c31');B(-13,13,back>0?2.6:-4,back>0?4:-2.6,9.5,15,'#7a5532')};
 const base=()=>{for(const a of[-11,11])B(a-1,a+1,-3.5,3.5,0,6,'#2a2c31');B(-13,13,-4,4,6,7.5,'#7a5532')};
 if(back<0){bk();base()}else{base();bk()}})}                                   // dalsza część rysowana pierwsza
function renderStop(){return propCanvas(36,84,18,72,(g,rot,pj)=>{
 poly(g,[[-4,-4,0],[4,-4,0],[4,4,0],[-4,4,0]].map(pj),'rgba(0,0,0,.4)');
 solid(g,rot,pj,[-1,1,-1,1,0],[-1,1,-1,1,40],f=>poly(g,f.pts,kc('#8b9099',f.k)));
 solid(g,rot,pj,[-1.4,1.4,-4,4,16],[-1.4,1.4,-4,4,26],f=>poly(g,f.pts,kc('#e8e4d6',f.k)));          // rozkład jazdy
  const c=pj([0,0,45]);g.fillStyle='#f2c230';g.fillRect(c[0]-6,c[1]-6,12,12);g.strokeStyle='#2b6b3a';g.lineWidth=1.2;g.strokeRect(c[0]-6,c[1]-6,12,12);   // żółta tabliczka z „A”
  g.fillStyle='#1d2a22';g.font='700 9px sans-serif';g.textAlign='center';g.fillText('A',c[0],c[1]+3.3)})}
/* ===================== koniec modułu miasta ===================== */
