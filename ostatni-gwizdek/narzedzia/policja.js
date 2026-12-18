// Moduł policji z gry „Ostatni gwizdek” (JavaScript, canvas 2D).
// Ten plik jest kopią do czytania – w grze kod siedzi w ostatni-gwizdek/index.html.
// Korzysta z funkcji gry: S (stan), crew(), add(), addEnemy(), byId(), dist(), los(),
// astar(), chase(), stepMove(), free(), msg(), ftext(), fx(), hitCrew(), ri(), rng, lots, T, W, H.

/* =====================================================================
   POLICJA: poziom alarmu, świadkowie, punkty wjazdu, fale posiłków, AI
   ---------------------------------------------------------------------
   Zasady:
   1. Alarm (S.heat 0–100, poziom 0–5 = gwiazdki) rośnie tylko, gdy
      przestępstwo ktoś zauważy: policjant albo kamera od razu,
      przechodzień dopiero gdy się dodzwoni (moduł świadków); kamera
      CCTV (w zasięgu wzroku i bez ściany po drodze). Strzały i wybuchy
      słychać dalej, także zza rogu. Alarmy (sklep, samochód, potrącony
      przechodzień) zgłaszają się same. Gdy jest spokojnie i żaden
      policjant nie widzi ekipy, alarm powoli spada.
   2. Policja wjeżdża tylko z wyznaczonych punktów na krawędziach mapy
      (wloty ulic, jeden z nich to komisariat) i musi fizycznie dojechać
      radiowozem na miejsce zgłoszenia.
   3. Limit aktywnych policjantów zależy od poziomu alarmu, a kolejne
      fale posiłków przyjeżdżają nie częściej niż co POL.WAVE_CD sekund.
   4. Każdy policjant ma stan: patrol → zgłoszenie → przeszukanie →
      pościg. Po POL.LOST_T sekundach bez kontaktu wraca na patrol albo
      odjeżdża z mapy.
   ===================================================================== */
const POL={
 VIEW_COP:280,          // zasięg wzroku policjanta (px świata)
 VIEW_CIV:230,          // zasięg wzroku przechodnia
 VIEW_CAM:250,          // zasięg kamery CCTV
 HEAR:420,              // zasięg słuchu (strzały, wybuchy) – bez linii wzroku
 DECAY_DELAY:8,         // ile sekund spokoju, zanim alarm zacznie spadać
 DECAY_RATE:1.6,        // spadek alarmu na sekundę (100 pkt = 5 gwiazdek)
 CAP:[1,2,4,6,9,12],    // maks. policjantów na mapie wg poziomu (0 = sam patrol)
 WAVE:[0,2,2,3,4,6],    // ilu policjantów wysyła jedna fala
 WAVE_CD:45,            // odstęp między falami posiłków (s)
 PATROL_CD:30,          // odstęp między uzupełnianiem patrolu na poziomie 0
 LOST_T:20,             // bez kontaktu przez tyle s → koniec poszukiwań
 SEARCH_R:190,          // promień przeszukiwania terenu
 CAR_SP:210,            // prędkość radiowozu
 SEATS:4                // miejsc w radiowozie
};
const COP_ST={patrol:'patroluje okolicę',respond:'jedzie na zgłoszenie',search:'przeszukuje teren',engage:'w pościgu',leave:'zjeżdża z akcji'};
const wantedLevel=()=>Math.ceil(S.heat/20-.001);

/* ---------- start misji: punkty wjazdu i kamery ---------- */
function initPolice(){
 // Wloty ulic na krawędziach mapy (ulice biegną co 10 kratek).
 const c=[];
 for(let j=0;j<5;j++){c.push([1,j*10+1]);c.push([W-2,j*10+1])}
 for(let i=0;i<7;i++){c.push([i*10+1,1]);c.push([i*10+1,H-2])}
 let pts=c.map(([tx,ty])=>({x:tx*T+T/2,y:ty*T+T/2})).filter(p=>free(p.x,p.y));
 for(let i=pts.length-1;i>0;i--){const j=Math.floor(rng()*(i+1));[pts[i],pts[j]]=[pts[j],pts[i]]}
 // Rozstaw 5 punktów możliwie daleko od siebie; najdalszy od startu ekipy to komisariat.
 const pick=[];for(const p of pts){if(pick.every(q=>Math.hypot(q.x-p.x,q.y-p.y)>12*T))pick.push(p);if(pick.length>=5)break}
 pick.sort((a,b)=>Math.hypot(b.x-startC.x,b.y-startC.y)-Math.hypot(a.x-startC.x,a.y-startC.y));
 pick.forEach((p,i)=>p.name=i===0?'Komisariat':'Wlot ulicy');
 S.spawns=pick;
 // Kamery CCTV: przy części sklepów i na kilku skrzyżowaniach.
 lots.forEach(l=>{if(l.type==='shop'&&rng()<.6&&free(l.dx,l.dy))add({k:'cctv',x:l.dx,y:l.dy,flash:0})});
 for(let n=0,tries=0;n<4&&tries<50;tries++){const x=(ri(0,6)*10+1)*T+T/2,y=(ri(0,4)*10+1)*T+T/2;
  if(free(x,y)&&!S.ents.some(e=>e.k==='cctv'&&Math.hypot(e.x-x,e.y-y)<6*T)){add({k:'cctv',x:x+T*.6,y:y+T*.6,flash:0});n++}}
}

/* ---------- 1. świadkowie i zgłoszenia ---------- */
// how: undefined = trzeba to zobaczyć, 'loud' = słychać w promieniu POL.HEAR,
//      'alarm' = alarm / ofiara zgłasza się sama.
function addHeat(n,x,y,how){
 const lvl0=wantedLevel();
 const w=findWitnesses(x,y,how);
 if(!w.cop&&!w.cam&&how!=='alarm'){
  // Widzieli to tylko przechodnie: alarm wzrośnie dopiero, gdy któryś się dodzwoni (moduł świadków).
  if(w.civs.length){const cr={n,x,y,done:0};for(const p of w.civs)startCall(p,cr)}
  return}                                                   // nikt nie widział: alarm nie rośnie
 S.heat=Math.min(100,S.heat+n*MISSIONS[S.mi].hm);S.lastCrime=S.t;
 report(x,y);
 if(w.cop){w.cop.st='engage';w.cop.lastSeen=S.t;w.cop.lx=x;w.cop.ly=y;S.copContact=S.t}
 if(w.cam){w.cam.flash=1.5;if(S.camMsgT<=0){S.camMsgT=14;msg('Kamera CCTV nagrała zajście – zgłoszenie idzie na komisariat.')}}
 if(wantedLevel()>lvl0&&wantedLevel()>=3&&lvl0<3)msg('Alarm rośnie – posiłki ściągają z całego miasta.');
}
function findWitnesses(x,y,how){
 const loud=how==='loud',w={cop:null,civ:null,cam:null,civs:[]};let dc=1e9,dv=1e9;
 const sees=(e,r)=>{const d=Math.hypot(e.x-x,e.y-y);return(loud&&d<POL.HEAR)||(d<r&&los(e.x,e.y,x,y))?d:-1};
 for(const e of S.ents){if(e.gone)continue;let d;
  if(e.k==='cop'&&!(e.stun>0)&&(d=sees(e,POL.VIEW_COP))>=0&&d<dc){dc=d;w.cop=e}
  else if(e.k==='ped'&&!(e.down>0)&&!pedSilent(e)&&(d=sees(e,POL.VIEW_CIV))>=0){w.civs.push(e);if(d<dv){dv=d;w.civ=e}}
  else if(e.k==='cctv'&&!w.cam&&Math.hypot(e.x-x,e.y-y)<POL.VIEW_CAM&&los(e.x,e.y,x,y))w.cam=e}
 return w;
}
// Zgłoszenie trafia na radio: wolni policjanci w okolicy jadą na miejsce.
function report(x,y){
 S.report={x,y,t:S.t};
 const lvl=wantedLevel(),max=lvl>=3?99:2;
 S.ents.filter(e=>e.k==='cop'&&!e.gone&&(e.st==='patrol'||e.st==='search'))
  .sort((a,b)=>Math.hypot(a.x-x,a.y-y)-Math.hypot(b.x-x,b.y-y)).slice(0,max)
  .forEach(e=>{e.st='respond';e.dx=x;e.dy=y;e.path=[];e.rp=0});
}

/* ---------- 2–3. fale posiłków, limit, spadek alarmu ---------- */
function activeCops(){let n=0;for(const e of S.ents){if(e.gone)continue;if(e.k==='cop')n++;else if(e.k==='pcar'&&e.st==='drive')n+=e.load}return n}
function policeTick(dt){
 S.waveT-=dt;S.patrolT-=dt;S.camMsgT-=dt;
 // Kontakt wzrokowy z ekipą blokuje spadek alarmu (jak w GTA).
 if(S.t-S.lastCrime>POL.DECAY_DELAY&&S.t-S.copContact>2)S.heat=Math.max(0,S.heat-dt*POL.DECAY_RATE);
 const lvl=wantedLevel(),act=activeCops(),cap=POL.CAP[lvl];
 if(lvl===0){
  // Spokój: po mieście chodzi tylko patrol pieszy.
  if(act<cap&&S.patrolT<=0){const p=spawnPoint(null);if(p){const c=addEnemy('cop',p.x,p.y);c.st='patrol';c.beat=1}S.patrolT=POL.PATROL_CD}
 }else if(act<cap&&S.waveT<=0&&S.report){
  // Fala posiłków jedzie radiowozami z punktu wjazdu najbliższego zgłoszeniu.
  let n=Math.min(POL.WAVE[lvl],cap-act);const used=[];
  while(n>0){const k=Math.min(POL.SEATS,n);const p=spawnPoint(S.report,used);if(!p)break;used.push(p);
   add({k:'pcar',x:p.x,y:p.y,a:Math.atan2(S.report.y-p.y,S.report.x-p.x),path:[],rp:0,st:'drive',load:k,cops:[],home:p,v:0,wait:0});n-=k}
  S.waveT=POL.WAVE_CD;
  msg(`Radio: ${lvl>=4?'duże siły':'posiłki'} w drodze z kierunku ${used[0]?.name==='Komisariat'?'komisariatu':'wlotu ulicy'}.`);
 }
}
// Punkt wjazdu najbliżej celu, ale nie na oczach ekipy (min. 350 px).
function spawnPoint(near,skip=[]){
 const ok=S.spawns.filter(p=>!skip.includes(p)&&!crew().some(u=>Math.hypot(u.x-p.x,u.y-p.y)<350));
 const list=ok.length?ok:S.spawns;if(!list.length)return null;
 if(!near)return list[ri(0,list.length-1)];
 return list.reduce((a,b)=>Math.hypot(a.x-near.x,a.y-near.y)<Math.hypot(b.x-near.x,b.y-near.y)?a:b);
}

/* ---------- radiowóz: dojazd, wysadzenie załogi, odjazd ---------- */
function pcarUpdate(c,dt){
 const px=c.x,py=c.y;
 if(c.st==='drive'){
  const R=S.report||c.home;c.rp-=dt;
  if(c.rp<=0||!c.path.length){c.path=astar(c.x,c.y,R.x,R.y);c.rp=2.5}
  const seen=crew().some(u=>!u.car&&dist(u,c)<170&&los(c.x,c.y,u.x,u.y));
  if(!c.path.length||Math.hypot(c.x-R.x,c.y-R.y)<3*T||seen){
   // Na miejscu: załoga wysiada i przeszukuje teren / rusza w pościg.
   c.st='parked';c.v=0;
   for(let i=0;i<c.load;i++){const a=c.a+Math.PI/2+(i%2?Math.PI:0),r=14+6*i;let x=c.x+Math.cos(a)*r,y=c.y+Math.sin(a)*r;if(!free(x,y)){x=c.x;y=c.y}
    const e=addEnemy('cop',x,y);e.st='respond';e.dx=R.x;e.dy=R.y;e.lastSeen=S.t;e.car=c.id;c.cops.push(e.id)}
   c.load=0;return}
  driveTo(c,dt,POL.CAR_SP);
 }else if(c.st==='parked'){
  // Odjeżdża, gdy cała załoga wróciła do auta albo leży.
  if(c.cops.every(id=>{const e=byId(id);return!e||e.gone})){c.wait+=dt;if(c.wait>2){c.st='leave';c.path=astar(c.x,c.y,c.home.x,c.home.y)}}
 }else if(c.st==='leave'){
  if(!c.path.length||Math.hypot(c.x-c.home.x,c.y-c.home.y)<2*T){c.gone=1;return}
  driveTo(c,dt,POL.CAR_SP*.8);
 }
 c.v=Math.hypot(c.x-px,c.y-py)/Math.max(dt,1e-3);
}
function driveTo(c,dt,sp){if(!c.path.length)return;const [tx,ty]=c.path[0];const want=Math.atan2(ty-c.y,tx-c.x);
 let da=((want-c.a+Math.PI*3)%(Math.PI*2))-Math.PI;c.a+=clamp(da,-dt*5,dt*5);stepMove(c,sp,dt)}

/* ---------- 4. maszyna stanów policjanta ---------- */
// Kogo z ekipy widzi policjant? Zwraca {u, x, y} albo null.
function copLook(e){
 let best=null,bd=1e9;
 for(const u of crew()){const p=u.car?byId(u.car)||u:u,d=dist(p,e);
  if(d>POL.VIEW_COP||d>=bd)continue;
  if(u.role==='rat'&&u.sprint>0&&d>70)continue;                 // Szczur na zwiadzie jest trudny do wypatrzenia
  if(!los(e.x,e.y,p.x,p.y))continue;
  bd=d;best={u,x:p.x,y:p.y}}
 return best;
}
function copUpdate(e,dt){
 const lvl=wantedLevel();e.st=e.st||'patrol';
 // Percepcja co 0,25 s. Ekipa jest „poszukiwana” od 1 gwiazdki.
 e.look=(e.look||0)-dt;
 if(e.look<=0){e.look=.25;const v=copLook(e);
  if(v&&lvl>=1){e.lastSeen=S.t;e.lx=v.x;e.ly=v.y;S.copContact=S.t;S.report={x:v.x,y:v.y,t:S.t};
   if(e.st!=='engage'){e.st='engage';e.path=[];if(!e.shout||S.t-e.shout>8){e.shout=S.t;ftext(e.x,e.y-12,'Stać, policja!','#9ad0ff')}}
   if(!v.u.car&&(!e.tgt||!byId(e.tgt)||byId(e.tgt).car))e.tgt=v.u.id}}
 if(e.tgt&&lvl>=1&&e.st!=='engage'){e.st='engage';e.lastSeen=S.t}     // ktoś go uderzył
 const lost=S.t-(e.lastSeen??-99);
 switch(e.st){
  case 'patrol':{                                                // spacer po rewirze
   if(lvl===0&&!e.beat){e.st='leave';break}
   if(e.wait>0){e.wait-=dt;break}
   if(!e.path.length){if(e.walked){e.walked=0;e.wait=1+Math.random()*3;break}
    const a=Math.random()*6.283,r=(5+Math.random()*10)*T;e.path=astar(e.x,e.y,e.x+Math.cos(a)*r,e.y+Math.sin(a)*r);e.walked=1;break}
   stepMove(e,e.sp*.5,dt);break}
  case 'respond':{                                               // biegnie na miejsce zgłoszenia
   const R=S.report&&S.report.t>(e.rt??-1)?S.report:{x:e.dx,y:e.dy};e.dx=R.x;e.dy=R.y;
   if(Math.hypot(e.x-e.dx,e.y-e.dy)<40){e.st='search';e.sx=e.dx;e.sy=e.dy;e.lastSeen=S.t;e.path=[];break}
   chase(e,e.dx,e.dy,e.sp,dt);break}
  case 'search':{                                                // obchodzi teren wokół ostatniej pozycji
   if(lost>POL.LOST_T){endSearch(e,lvl);break}
   if(e.wait>0){e.wait-=dt;e.face+=dt*1.5;break}
   if(!e.path.length){const a=Math.random()*6.283,r=40+Math.random()*POL.SEARCH_R;e.path=astar(e.x,e.y,e.sx+Math.cos(a)*r,e.sy+Math.sin(a)*r);e.wait=.8+Math.random()*1.5;break}
   stepMove(e,e.sp*.7,dt);break}
  case 'engage':{                                                // pościg, bicie, zatrzymanie
   if(lost>POL.LOST_T){endSearch(e,lvl);break}
   let tg=e.tgt?byId(e.tgt):null;if(tg&&(tg.gone||tg.k!=='crew'||tg.car))tg=null;
   if(tg&&lost<1.5){copFight(e,tg,dt);break}
   e.tgt=0;e.arr=0;
   // Zgubił ich z oczu: biegnie do miejsca, gdzie ostatnio ich widział, potem przeszukuje.
   if(Math.hypot(e.x-e.lx,e.y-e.ly)<30){e.st='search';e.sx=e.lx;e.sy=e.ly;e.path=[];break}
   chase(e,e.lx,e.ly,e.sp,dt);break}
  case 'leave':{                                                 // wraca do radiowozu albo schodzi z mapy
   const car=e.car?byId(e.car):null,home=car&&!car.gone&&car.st==='parked'?car:spawnPoint(e);
   if(!home||Math.hypot(e.x-home.x,e.y-home.y)<26){e.gone=1;break}
   if(lvl>=1&&lost<2){e.st='engage';break}
   chase(e,home.x,home.y,e.sp*.8,dt);break}
 }
}
// Koniec poszukiwań: przy spokoju lub nadmiarze sił odjeżdża, inaczej wraca na patrol.
function endSearch(e,lvl){e.tgt=0;e.arr=0;e.path=[];
 const extra=activeCops()>POL.CAP[lvl];e.st=(lvl===0&&!e.beat)||extra?'leave':'patrol';
 if(e.st==='leave'&&S.t-(S.leaveMsgT??-99)>30){S.leaveMsgT=S.t;msg('Policja przerywa poszukiwania.')}}
function copFight(e,tg,dt){
 const d=dist(e,tg);
 if(d<=22){e.path=[];e.face=Math.atan2(tg.y-e.y,tg.x-e.x);
  if(tg.down){e.arr+=dt;if(e.arr>=2.2){tg.gone=1;S.arrested++;e.arr=0;e.tgt=0;msg(`${tg.name} zakuty i wsadzony do suki.`);fx({type:'ring',x:tg.x,y:tg.y,r:40,col:'#5aa9ff',dur:.6})}}
  else if(e.cd<=0){e.cd=1.1;e.sw=.2;hitCrew(tg,e.dmg*(.8+Math.random()*.4),e);e.arr=0}}
 else{e.arr=0;chase(e,tg.x,tg.y,e.sp,dt)}
}
/* ===================== koniec modułu policji ===================== */
