// Moduł świadków i zastraszania z gry „Ostatni gwizdek” (JavaScript, canvas 2D).
// Ten plik jest kopią do czytania – w grze kod siedzi w ostatni-gwizdek/index.html.
// Współpracuje z modułem policji (narzedzia/policja.js): addHeat() oddaje tu przestępstwa,
// które widzieli tylko przechodnie, a completeCall() wywołuje report() policji.
// Wpięcia w grze: crewUpdate() → pedJob(), command() (PPM) → orderPed(),
// drawEnt()/drawPedIcon() – wskaźnik telefonu, auto potrącające przechodnia → assaultPed().

/* =====================================================================
   ŚWIADKOWIE: przechodnie dzwonią na policję, ekipa może ich zastraszyć
   ---------------------------------------------------------------------
   Stany cywila (e.st):
     idle   – spokojny, spaceruje chodnikiem
     report – widział przestępstwo: staje, wyciąga telefon, nad głową
              rośnie pasek (CIV.CALL_T s). Gdy dojdzie do końca, policja
              dostaje zgłoszenie z lokalizacją (addHeat → report()).
     intim  – zastraszony: chowa albo upuszcza telefon, unosi ręce
     flee   – ucieka z miejsca zdarzenia
     cower  – kuca ze strachu
     panic  – ucieka przed ogniem, wybuchem albo bójką, ale nie dzwoni
   Zastraszony cywil przez CIV.SILENT s nie zadzwoni i ignoruje zamieszki.

   Sterowanie:
     PPM na cywilu        – najbliższy z ekipy (najchętniej Chuligan)
                            biegnie go zastraszyć
     Alt/Ctrl + PPM       – pobicie (podnosi alarm, a świadkowie pobicia
                            przez CIV.PANIC_DUR s dzwonią dwa razy szybciej)
     podbiegnięcie        – ekipa w ruchu, która wpadnie na dzwoniącego,
                            też przerywa mu rozmowę
     okrzyk grupy         – jeśli przy zastraszającym stoi ≥ 3 osób z
                            ekipy, uciszają wszystkich dzwoniących w pobliżu
   ===================================================================== */
const CIV={
 CALL_T:4,            // ile trwa dodzwonienie się na 999 (s)
 PANIC_CALL_T:2,      // to samo po zobaczeniu pobicia: dwa razy szybciej
 PANIC_DUR:60,        // jak długo trwa ta panika po pobiciu (s)
 INTIM_R:36,          // promień zastraszenia (ok. 3,5 m; 10 px = 1 m)
 RUSH_R:30,           // podbiegnięcie w biegu przerywa telefon
 INTIM_T:1.4,         // ręce w górę, zanim ucieknie / kucnie
 SILENT:60,           // po zastraszeniu nie dzwoni przez tyle s
 FLEE_T:7, COWER_T:12, PANIC_T:6,
 SHOUT_R:220,         // zasięg okrzyku grupy
 SHOUT_CREW:3,        // ile osób z ekipy musi być razem
 SHOUT_CREW_R:150
};
const PEDS=[{face:'babcia',nm:'Przechodnia',sub:'babcia z zakupami',sp:28},{face:'biznesmen',nm:'Przechodzień',sub:'wraca z biura',sp:46},{face:'studentka',nm:'Przechodnia',sub:'studentka po zajęciach',sp:44},{face:'dziadek',nm:'Przechodzień',sub:'dziadek z gazetą',sp:32}];
const PED_SAY=['Ratunku!','Bandyci!','Uciekać!','Co wy wyprawiacie?!'];
const PED_GIVE=['Dobra, dobra!','Nic nie widziałem!','Nie bijcie!','Już chowam!','Spokojnie, panowie…'];
function addPed(v,x,y){return add({k:'ped',v,x,y,st:'idle',stT:0,path:[],rp:0,face:Math.random()*6,down:0,wait:Math.random()*3,walked:0,silent:0,fast:0,call:null})}
const pedSilent=e=>e.silent>S.t;

/* ---------- dźwięk: wybieranie 999 i sygnał połączenia ---------- */
let AC=null,SOUND=(()=>{try{return localStorage.getItem('og_snd')!=='0'}catch(_){return true}})();
function tone(f,d,v,t0){if(!SOUND)return;try{AC=AC||new(window.AudioContext||window.webkitAudioContext)();if(AC.state==='suspended')AC.resume();
 const o=AC.createOscillator(),g=AC.createGain(),t=AC.currentTime+t0;o.frequency.value=f;o.connect(g);g.connect(AC.destination);
 g.gain.setValueAtTime(v,t);g.gain.exponentialRampToValueAtTime(.0001,t+d);o.start(t);o.stop(t+d+.03)}catch(_){}}
const sndDial=()=>{for(let i=0;i<3;i++){tone(852,.1,.035,i*.16);tone(1477,.1,.035,i*.16)}};   // DTMF „9 9 9”
const sndRing=()=>{tone(440,.45,.03,0);tone(480,.45,.03,0)};
const sndShush=()=>{tone(180,.18,.05,0);tone(120,.25,.04,.05)};
function onScreen(e){const [x,y]=P(e.x,e.y);return x>cam.x-40&&x<cam.x+vw/Z+40&&y>cam.y-40&&y<cam.y+vh/Z+60}

/* ---------- świadek: start i koniec telefonu ---------- */
// cr = {n, x, y, done} – jedno przestępstwo; kilku świadków może dzwonić w tej samej sprawie.
function startCall(p,cr){
 if(p.st==='report'){p.call.crimes.push(cr);return}
 p.st='report';p.path=[];p.face=Math.atan2(cr.y-p.y,cr.x-p.x);
 p.call={t:0,dur:S.t<p.fast?CIV.PANIC_CALL_T:CIV.CALL_T,crimes:[cr]};
 if(onScreen(p))sndDial();
}
function completeCall(p){
 let n=0;for(const cr of p.call.crimes)if(!cr.done){cr.done=1;n+=cr.n}
 const last=p.call.crimes[p.call.crimes.length-1];p.call=null;
 if(n){S.heat=Math.min(100,S.heat+n*MISSIONS[S.mi].hm);S.lastCrime=S.t}
 report(last.x,last.y);                                            // zgłoszenie z lokalizacją do policji
 ftext(p.x,p.y-12,'Policja już jedzie!','#9ad0ff');
 if(S.t-(S.callMsgT??-99)>6){S.callMsgT=S.t;msg(`${PEDS[p.v].nm} dodzwonił${p.v%2?'':'a'} się na 999 – policja zna wasze położenie.`)}
 if(onScreen(p))sndRing();
 p.st='panic';p.stT=CIV.PANIC_T;p.thx=last.x;p.thy=last.y;p.path=[];
}

/* ---------- zastraszanie ---------- */
function intimidate(p,u,quiet){
 const was=p.st==='report';
 p.call=null;p.st='intim';p.stT=CIV.INTIM_T;p.path=[];p.silent=S.t+CIV.SILENT;p.thx=u.x;p.thy=u.y;
 p.face=Math.atan2(u.y-p.y,u.x-p.x);
 if(was&&Math.random()<.5)fx({type:'phone',x:p.x+ri(-6,6),y:p.y+ri(-4,6),dur:20});   // telefon ląduje na chodniku
 if(!quiet){ftext(p.x,p.y-12,PED_GIVE[ri(0,PED_GIVE.length-1)],'#ffe9a8');u.sw=.25;if(onScreen(p))sndShush()}
 return was;
}
// Pojedyncze zastraszenie albo okrzyk całej grupy, gdy ekipa trzyma się razem.
function intimidateAt(p,u){
 const crewNear=crew().filter(c=>!c.down&&!c.car&&dist(c,u)<CIV.SHOUT_CREW_R).length;
 if(crewNear>=CIV.SHOUT_CREW){
  let n=0;for(const q of S.ents)if(q.k==='ped'&&!q.gone&&!(q.down>0)&&(q===p||q.st==='report')&&dist(q,u)<CIV.SHOUT_R&&los(u.x,u.y,q.x,q.y)){if(intimidate(q,u,q!==p))n++}
  fx({type:'ring',x:u.x,y:u.y,r:CIV.SHOUT_R,col:'#ff6b3d',dur:.7});ftext(u.x,u.y-16,'WYPAD STĄD!','#ff6b3d');
  if(onScreen(u))sndShush();
  msg(n>1?`Ekipa ryczy chórem – ${n} świadków chowa telefony.`:`${u.name} z kolegami ucisza świadka.`);
 }else{if(intimidate(p,u))msg(`${u.name} ucisza świadka. Telefon schowany.`)}
}
// Pobicie: alarm w górę, a kto to widział, dzwoni dwa razy szybciej.
function assaultPed(p,src){
 p.down=8;p.call=null;p.st='idle';p.silent=S.t+CIV.SILENT;p.path=[];
 fx({type:'hit',x:p.x,y:p.y,dur:.4});
 for(const q of S.ents)if(q.k==='ped'&&q!==p&&!q.gone&&!(q.down>0)&&dist(q,p)<POL.VIEW_CIV&&los(q.x,q.y,p.x,p.y)){q.fast=S.t+CIV.PANIC_DUR;if(q.st==='report'&&q.call)q.call.dur=Math.min(q.call.dur,CIV.PANIC_CALL_T)}
 if(S.t-(S.assaultMsgT??-99)>8){S.assaultMsgT=S.t;msg('Pobicie na oczach ludzi – świadkowie w panice dzwonią dwa razy szybciej!')}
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
 msg(beat?`${u.name} idzie spuścić łomot przechodniowi.`:p.st==='report'?`${u.name} biegnie uciszyć świadka!`:`${u.name} idzie postraszyć przechodnia.`);
}
// Wywoływane z crewUpdate: prowadzi jednostkę do cywila i wykonuje akcję.
function pedJob(u,sp,dt){
 const j=u.pedJob,p=byId(j.id);
 if(!p||p.gone||p.down>0||(!j.beat&&pedSilent(p)&&p.st!=='report')){u.pedJob=null;return false}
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

/* ---------- maszyna stanów cywila ---------- */
function pedUpdate(e,dt){
 if(e.down>0){e.down-=dt;if(e.down<=0){e.st='flee';e.stT=CIV.FLEE_T;e.thx=e.x+1;e.thy=e.y}return}
 const sp=PEDS[e.v].sp;
 switch(e.st){
  case 'report':{                                       // 2. dzwoni na policję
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
 if(e.wait>0){e.wait-=dt;return}
 if(!e.path.length){if(e.walked){e.walked=0;e.wait=1+Math.random()*5;return}
  const a=Math.random()*6.283,r=(4+Math.random()*10)*T;e.path=astar(e.x,e.y,e.x+Math.cos(a)*r,e.y+Math.sin(a)*r);e.walked=1;if(!e.path.length)e.wait=1;return}
 stepMove(e,sp,dt);
}
/* ===================== koniec modułu świadków ===================== */
