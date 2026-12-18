// Moduł świadków i zastraszania z gry „Ostatni gwizdek” (JavaScript, canvas 2D).
// Ten plik jest kopią do czytania – w grze kod siedzi w ostatni-gwizdek/index.html.
// Realia: Polska, lata 90. – świadek nie ma komórki, musi dobiec do budki albo lokalu z telefonem.
// Współpracuje z modułem policji (narzedzia/policja.js): addHeat() oddaje tu przestępstwa,
// które widzieli tylko przechodnie, a completeCall() wywołuje policeCall() policji.
// Wpięcia w grze: crewUpdate() → pedJob(), command() (PPM) → orderPed(),
// drawEnt()/drawPedIcon() – wskaźnik „997”, auto potrącające przechodnia → assaultPed().

/* =====================================================================
   ŚWIADKOWIE: Polska, lata 90. – nikt nie ma komórki
   ---------------------------------------------------------------------
   Przechodzień, który zobaczy albo usłyszy przestępstwo, nie może
   zadzwonić z miejsca. Musi fizycznie dobiec do telefonu:
     • budki telefonicznej na żetony / kartę (część jest zepsuta –
       „głucha” – i świadek biegnie wtedy dalej), albo
     • otwartego baru lub sklepu, gdzie stoi telefon stacjonarny.
   Dopiero tam wykręca 997. Dyżurny przyjmuje zgłoszenie i radiowóz
   wyjeżdża z komisariatu z opóźnieniem (moduł policji → dispatch()).

   Stany cywila (e.st):
     idle   – spokojny, spaceruje chodnikiem (moduł miasta)
     torun  – biegnie do telefonu (budka albo lokal), ma e.call.tgt
     report – stoi przy telefonie i dzwoni na 997, nad głową pasek
              (CIV.CALL_T s). Rozwalenie budki przerywa rozmowę.
     intim  – zastraszony: rezygnuje z dzwonienia, unosi ręce
     flee   – ucieka z miejsca zdarzenia
     cower  – kuca ze strachu
     panic  – ucieka przed ogniem, wybuchem albo bójką, ale nie dzwoni
   Zastraszony cywil przez CIV.SILENT s nie zadzwoni i ignoruje zamieszki.

   Sterowanie:
     PPM na cywilu        – najbliższy z ekipy (najchętniej Chuligan)
                            biegnie go zatrzymać / zastraszyć
     Alt/Ctrl + PPM       – pobicie (podnosi alarm, a świadkowie pobicia
                            przez CIV.PANIC_DUR s biegną i dzwonią szybciej)
     podbiegnięcie        – ekipa w ruchu, która wpadnie na dzwoniącego,
                            przerywa mu rozmowę
     okrzyk grupy         – jeśli przy zastraszającym stoi ≥ 3 osób z
                            ekipy, uciszają wszystkich biegnących do
                            telefonu i dzwoniących w pobliżu
     rozwalenie budki     – świadek musi szukać innego telefonu
   ===================================================================== */
const CIV={
 CALL_T:7,            // wrzucenie żetonu, 997, tłumaczenie dyżurnemu (s)
 PANIC_CALL_T:4,      // to samo po zobaczeniu pobicia: szybciej
 RUN:2.3,             // świadek biegnie do telefonu (× zwykłe tempo)
 PANIC_RUN:2.8,       // … a po pobiciu jeszcze szybciej
 PANIC_DUR:60,        // jak długo trwa ta panika po pobiciu (s)
 DEAD_P:.25,          // szansa, że budka jest zepsuta („głucha”)
 VENUE_W:1.35,        // lokal liczymy jako dalszy (trzeba wejść, poprosić o telefon)
 INTIM_R:36,          // promień zastraszenia (ok. 3,5 m; 10 px = 1 m)
 RUSH_R:30,           // podbiegnięcie w biegu przerywa rozmowę
 INTIM_T:1.4,         // ręce w górę, zanim ucieknie / kucnie
 SILENT:60,           // po zastraszeniu nie dzwoni przez tyle s
 FLEE_T:7, COWER_T:12, PANIC_T:6,
 SHOUT_R:220,         // zasięg okrzyku grupy
 SHOUT_CREW:3,        // ile osób z ekipy musi być razem
 SHOUT_CREW_R:150
};
const PEDS=[{face:'babcia',nm:'Przechodnia',sub:'babcia z zakupami',sp:28,talk:1.5,poi:{bench:.6,window:.4,stop:.45}},{face:'biznesmen',nm:'Przechodzień',sub:'wraca z biura',sp:46,talk:.5,poi:{bench:.05,window:.15,stop:.45}},{face:'studentka',nm:'Przechodnia',sub:'studentka po zajęciach',sp:44,talk:1.2,poi:{bench:.2,window:.6,stop:.4}},{face:'dziadek',nm:'Przechodzień',sub:'dziadek z gazetą',sp:32,talk:1.2,poi:{bench:.65,window:.2,stop:.4}}];
const PED_SAY=['Ratunku!','Bandyci!','Uciekać!','Co wy wyprawiacie?!'];
const PED_RUN=['Dzwonię na policję!','Trzeba zadzwonić na 997!','Gdzie jest budka?!','Milicja… znaczy, policja!'];
const PED_GIVE=['Dobra, dobra!','Nic nie widziałem!','Nie bijcie!','Nie dzwonię, nie dzwonię!','Spokojnie, panowie…'];
// sp typu × własny mnożnik tempa (0,85–1,15); pola ai…talk należą do modułu miasta
function addPed(v,x,y){return add({k:'ped',v,x,y,st:'idle',stT:0,path:[],rp:0,face:Math.random()*6,down:0,silent:0,fast:0,call:null,
 spd:PEDS[v].sp*(.85+Math.random()*.3),ai:'join',n:-1,prev:-1,node:-1,poiCd:Math.random()*8,talkCd:4+Math.random()*10,poi:null,slot:null,idleT:0,lookT:0,talk:null,mate:0,jt:0})}
const pedSilent=e=>e.silent>S.t;
const pedCalling=e=>e.st==='torun'||e.st==='report';

/* ---------- dźwięk: wykręcanie 997 i sygnał połączenia ---------- */
let AC=null,SOUND=(()=>{try{return localStorage.getItem('og_snd')!=='0'}catch(_){return true}})();
function tone(f,d,v,t0){if(!SOUND)return;try{AC=AC||new(window.AudioContext||window.webkitAudioContext)();if(AC.state==='suspended')AC.resume();
 const o=AC.createOscillator(),g=AC.createGain(),t=AC.currentTime+t0;o.frequency.value=f;o.connect(g);g.connect(AC.destination);
 g.gain.setValueAtTime(v,t);g.gain.exponentialRampToValueAtTime(.0001,t+d);o.start(t);o.stop(t+d+.03)}catch(_){}}
const sndDial=()=>{[[852,1477],[852,1477],[852,1209]].forEach(([a,b],i)=>{tone(a,.1,.035,i*.16);tone(b,.1,.035,i*.16)})};   // DTMF „9 9 7”
const sndRing=()=>{tone(425,.45,.03,0)};                                                                                     // polski sygnał 425 Hz
const sndShush=()=>{tone(180,.18,.05,0);tone(120,.25,.04,.05)};
function onScreen(e){const [x,y]=P(e.x,e.y);return x>cam.x-40&&x<cam.x+vw/Z+40&&y>cam.y-40&&y<cam.y+vh/Z+60}

/* ---------- telefony: budki i lokale z telefonem stacjonarnym ---------- */
// tgt = {k:'phone', id} albo {k:'lot', i}; zwraca punkt, w którym świadek stoi przy telefonie
function phoneSpot(tg){if(tg.k==='phone'){const b=byId(tg.id);return b?{x:b.sx,y:b.sy,b}:null}const l=lots[tg.i];return{x:l.dx,y:l.dy}}
function phoneOk(tg){
 if(tg.k==='phone'){const b=byId(tg.id);return!!b&&!b.wreck&&!b.burn&&!(b.dead&&b.known)}
 const s=S.lotS[tg.i];return!s.burnt&&!(s.fire>0)}
// Najbliższy działający telefon; skip = cele już sprawdzone przez tego świadka
function findPhone(p,skip){let best=null,bd=1e9;
 for(const b of S.ents)if(b.k==='phone'&&!b.gone){const tg={k:'phone',id:b.id};if(skip.includes('p'+b.id)||!phoneOk(tg))continue;
  const d=Math.hypot(b.sx-p.x,b.sy-p.y);if(d<bd){bd=d;best=tg}}
 lots.forEach((l,i)=>{if(l.type==='house'||skip.includes('l'+i))return;const tg={k:'lot',i};if(!phoneOk(tg))return;
  const d=Math.hypot(l.dx-p.x,l.dy-p.y)*CIV.VENUE_W;if(d<bd){bd=d;best=tg}});
 return best}
const tgKey=tg=>tg.k==='phone'?'p'+tg.id:'l'+tg.i;
const tgName=tg=>tg.k==='phone'?'budki':lots[tg.i].type==='pub'?'baru':'sklepu';

/* ---------- świadek: start, bieg do telefonu, koniec rozmowy ---------- */
// cr = {n, x, y, done} – jedno przestępstwo; kilku świadków może zgłaszać tę samą sprawę.
function startCall(p,cr){
 if(pedCalling(p)&&p.call){p.call.crimes.push(cr);return}
 p.call={t:0,dur:S.t<p.fast?CIV.PANIC_CALL_T:CIV.CALL_T,crimes:[cr],skip:[],tgt:null};
 if(!pickPhone(p)){p.call=null;p.st='panic';p.stT=CIV.PANIC_T;p.thx=cr.x;p.thy=cr.y;p.path=[];return}
 if(Math.random()<.5)ftext(p.x,p.y-12,PED_RUN[ri(0,PED_RUN.length-1)],'#ffe9a8');
}
function pickPhone(p){const tg=findPhone(p,p.call.skip);if(!tg)return false;
 p.call.tgt=tg;p.call.t=0;p.st='torun';p.path=[];p.rp=0;return true}
function completeCall(p){
 let n=0;for(const cr of p.call.crimes)if(!cr.done){cr.done=1;n+=cr.n}
 const last=p.call.crimes[p.call.crimes.length-1],where=tgName(p.call.tgt);p.call=null;
 ftext(p.x,p.y-12,'Policja przyjedzie!','#9ad0ff');
 if(onScreen(p))sndRing();
 p.st='panic';p.stT=CIV.PANIC_T;p.thx=last.x;p.thy=last.y;p.path=[];
 if(!n)return;                                                     // ktoś inny już to zgłosił
 policeCall(n,last.x,last.y,`${PEDS[p.v].nm} dodzwonił${p.v%2?'':'a'} się na 997 z ${where}`);
}

/* ---------- zastraszanie ---------- */
function intimidate(p,u,quiet){
 const was=pedCalling(p);
 p.call=null;p.st='intim';p.stT=CIV.INTIM_T;p.path=[];p.silent=S.t+CIV.SILENT;p.thx=u.x;p.thy=u.y;
 p.face=Math.atan2(u.y-p.y,u.x-p.x);
 if(was&&Math.random()<.5)fx({type:'token',x:p.x+ri(-6,6),y:p.y+ri(-4,6),dur:20});   // żeton toczy się po chodniku
 if(!quiet){ftext(p.x,p.y-12,PED_GIVE[ri(0,PED_GIVE.length-1)],'#ffe9a8');u.sw=.25;if(onScreen(p))sndShush()}
 return was;
}
// Pojedyncze zastraszenie albo okrzyk całej grupy, gdy ekipa trzyma się razem.
function intimidateAt(p,u){
 const crewNear=crew().filter(c=>!c.down&&!c.car&&dist(c,u)<CIV.SHOUT_CREW_R).length;
 if(crewNear>=CIV.SHOUT_CREW){
  let n=0;for(const q of S.ents)if(q.k==='ped'&&!q.gone&&!(q.down>0)&&(q===p||pedCalling(q))&&dist(q,u)<CIV.SHOUT_R&&los(u.x,u.y,q.x,q.y)){if(intimidate(q,u,q!==p))n++}
  fx({type:'ring',x:u.x,y:u.y,r:CIV.SHOUT_R,col:'#ff6b3d',dur:.7});ftext(u.x,u.y-16,'WYPAD STĄD!','#ff6b3d');
  if(onScreen(u))sndShush();
  msg(n>1?`Ekipa ryczy chórem – ${n} świadków rezygnuje z dzwonienia.`:`${u.name} z kolegami ucisza świadka.`);
 }else{if(intimidate(p,u))msg(`${u.name} zatrzymał świadka. Nikt nie zadzwoni.`)}
}
// Pobicie: alarm w górę, a kto to widział, biegnie do telefonu i dzwoni szybciej.
function assaultPed(p,src){
 p.down=8;p.call=null;p.st='idle';p.silent=S.t+CIV.SILENT;p.path=[];
 fx({type:'hit',x:p.x,y:p.y,dur:.4});
 for(const q of S.ents)if(q.k==='ped'&&q!==p&&!q.gone&&!(q.down>0)&&dist(q,p)<POL.VIEW_CIV&&los(q.x,q.y,p.x,p.y)){q.fast=S.t+CIV.PANIC_DUR;if(pedCalling(q)&&q.call)q.call.dur=Math.min(q.call.dur,CIV.PANIC_CALL_T)}
 if(S.t-(S.assaultMsgT??-99)>8){S.assaultMsgT=S.t;msg('Pobicie na oczach ludzi – świadkowie pędzą do budek!')}
 addHeat(src?.k==='car'?10:6,p.x,p.y,src?.k==='car'?'alarm':undefined);
}

/* ---------- rozkaz z prawego przycisku myszy ---------- */
function orderPed(p,beat){
 const cand=crew().filter(u=>!u.down&&!u.car&&!u.chan);if(!cand.length)return;
 // Najbliższy, z premią dla Chuligana i dla zaznaczonych.
 const score=u=>dist(u,p)*(u.role==='hooligan'?.6:1)*(S.sel.includes(u.id)?.8:1);
 const u=cand.reduce((a,b)=>score(a)<=score(b)?a:b);
 u.pedJob={id:p.id,beat};u.tgt=0;u.order=0;u.path=[];
 fx({type:'mark',x:p.x,y:p.y,col:beat?'#ff5050':'#ff9a3d',dur:.5});
 msg(beat?`${u.name} idzie spuścić łomot przechodniowi.`:p.st==='torun'?`${u.name} goni świadka, zanim dobiegnie do telefonu!`:p.st==='report'?`${u.name} biegnie odciągnąć świadka od telefonu!`:`${u.name} idzie postraszyć przechodnia.`);
}
// Wywoływane z crewUpdate: prowadzi jednostkę do cywila i wykonuje akcję.
function pedJob(u,sp,dt){
 const j=u.pedJob,p=byId(j.id);
 if(!p||p.gone||p.down>0||(!j.beat&&pedSilent(p)&&!pedCalling(p))){u.pedJob=null;return false}
 const d=dist(u,p);
 if(d<=(j.beat?22:CIV.INTIM_R)){u.path=[];u.face=Math.atan2(p.y-u.y,p.x-u.x);u.pedJob=null;
  if(j.beat){u.sw=.2;assaultPed(p,u)}else intimidateAt(p,u);return true}
 chase(u,p.x,p.y,sp*1.15,dt);u.st=Math.max(0,u.st-dt*1.4);return true;
}

/* ---------- co straszy cywila (bez dzwonienia) ---------- */
function pedThreat(e){let th=null,td=1e9;
 for(const u of crew()){if(u.car||u.down)continue;const tg=u.tgt?byId(u.tgt):null;
  if(!(u.sw>0||u.chan||(tg&&dist(u,tg)<45)))continue;const d=dist(u,e);if(d<190&&d<td){td=d;th=u}}
 if(th)return th;
 for(const o of S.ents)if(!o.gone&&((o.burn>0)||o.k==='boom'||(o.k==='car'&&o.driver&&o.v>60))&&dist(o,e)<(o.k==='car'?120:170))return o;
 for(const f of S.fx)if((f.type==='boom'||f.type==='flare'||f.type==='shot')&&Math.hypot((f.x??f.x0)-e.x,(f.y??f.y0)-e.y)<240)return{x:f.x??f.x0,y:f.y??f.y0};
 for(let i=0;i<lots.length;i++)if(S.lotS[i].fire>0&&Math.hypot(lots[i].dx-e.x,lots[i].dy-e.y)<210)return{x:lots[i].dx,y:lots[i].dy};
 return null}
function runFrom(e,sp,dt){e.rp-=dt;
 if(!e.path.length||e.rp<=0){const a=Math.atan2(e.y-e.thy,e.x-e.thx)+(Math.random()-.5)*.9;e.path=astar(e.x,e.y,e.x+Math.cos(a)*9*T,e.y+Math.sin(a)*9*T);e.rp=1.3}
 stepMove(e,sp,dt)}
// Telefon przestał działać (budka rozbita, lokal płonie) – świadek szuka następnego.
function phoneLost(e,why){e.call.skip.push(tgKey(e.call.tgt));
 if(why)ftext(e.x,e.y-12,why,'#ffe9a8');
 if(!pickPhone(e)){e.call=null;e.st='panic';e.stT=CIV.PANIC_T;e.thx=e.x+1;e.thy=e.y;e.path=[]}}

/* ---------- maszyna stanów cywila ---------- */
function pedUpdate(e,dt){
 if((e.st!=='idle'||e.down>0)&&e.ai!=='join')cityDrop(e);   // świadek/panika ma pierwszeństwo nad życiem miasta
 if(e.down>0){e.down-=dt;if(e.down<=0){e.st='flee';e.stT=CIV.FLEE_T;e.thx=e.x+1;e.thy=e.y}return}
 const sp=PEDS[e.v].sp;
 switch(e.st){
  case 'torun':{                                        // 2a. biegnie do budki / lokalu
   const c=e.call;if(!phoneOk(c.tgt)){phoneLost(e,c.tgt.k==='phone'?'Budka rozwalona!':'Tam się pali!');return}
   const s=phoneSpot(c.tgt);
   if(Math.hypot(s.x-e.x,s.y-e.y)<10){
    if(s.b&&s.b.dead){s.b.known=1;phoneLost(e,'Głucha! Nie działa…');return}   // zepsuta budka – dalej
    e.st='report';e.path=[];c.t=0;e.face=s.b?Math.atan2(s.b.y-e.y,s.b.x-e.x):e.face;if(onScreen(e))sndDial();return}
   e.rp-=dt;if(!e.path.length||e.rp<=0){e.path=astar(e.x,e.y,s.x,s.y);e.path.push([s.x,s.y]);e.rp=2}
   stepMove(e,e.spd*(S.t<e.fast?CIV.PANIC_RUN:CIV.RUN),dt);return}
  case 'report':{                                       // 2b. dzwoni na 997
   if(!phoneOk(e.call.tgt)){phoneLost(e,'Połączenie przerwane!');return}
   e.call.t+=dt;
   // Jednostka ekipy wpadająca na niego w biegu przerywa rozmowę.
   for(const u of crew())if(!u.down&&!u.car&&dist(u,e)<CIV.RUSH_R&&S.t-(u.mv??-9)<.15){intimidateAt(e,u);return}
   if(e.call.t>=e.call.dur)completeCall(e);
   return}
  case 'intim':{                                        // 3. ręce w górę
   e.stT-=dt;if(e.stT<=0){const cow=Math.random()<.45;e.st=cow?'cower':'flee';e.stT=cow?CIV.COWER_T:CIV.FLEE_T}
   return}
  case 'cower':{e.stT-=dt;if(e.stT<=0)e.st='idle';return}           // 4a. kuca
  case 'flee':case 'panic':{                                         // 4b. ucieka
   e.stT-=dt;if(e.stT<=0){e.st='idle';e.path=[];return}
   runFrom(e,sp*2.4,dt);return}
 }
 // 1. spokojny spacer; zastraszony ignoruje zamieszki
 if(!pedSilent(e)){e.tchk=(e.tchk||0)-dt;
  if(e.tchk<=0){e.tchk=.25;const th=pedThreat(e);
   if(th){e.st='panic';e.stT=CIV.PANIC_T;e.thx=th.x;e.thy=th.y;e.path=[];e.rp=0;if(Math.random()<.4)ftext(e.x,e.y-12,PED_SAY[ri(0,PED_SAY.length-1)],'#ffe9a8');return}}}
 cityWalk(e,dt);                                      // chodniki, POI, rozmowy (moduł miasta)
}
/* ===================== koniec modułu świadków ===================== */
