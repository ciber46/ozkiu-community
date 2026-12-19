"use strict";
const games={
 chess:["Ajedrez",2,2,"♞","Mueve una pieza y selecciona una casilla legal. Las blancas empiezan."],
 checkers:["Damas",2,2,"◉","Damas inglesas: capturas obligatorias, solo hacia delante para peones; las damas se mueven en ambas direcciones."],
 naval:["Batalla naval",2,2,"⚓","Las flotas se colocan al azar. Dispara una vez por turno hasta hundir la flota rival."],
 connect:["Cuatro en línea",2,2,"●","Toca una columna para soltar una ficha. Gana al conectar cuatro."],
 tic:["Tres en raya",2,2,"✕","Completa tres símbolos en fila, columna o diagonal."],
 othello:["Reversi",2,2,"◐","Coloca una ficha donde puedas encerrar fichas rivales. Gana quien tenga más."],
 domino:["Dominó",2,4,"▦","Doble seis: conecta números iguales, roba si no puedes jugar y pasa cuando no queden fichas."],
 trivia:["Trivia familiar",2,6,"?","Cinco preguntas por jugador. Pulsa Aceptar para revelar cada pregunta y comenzar el tiempo. Cada acierto suma un punto."],
 cards:["Cambio de color",2,6,"▰","Combina color o símbolo; roba una carta y pasa el turno. Las cartas especiales saltan, giran, añaden dos o cambian color."]
};
const labels={coral:"Coral",amber:"Amarillo",teal:"Verde",blue:"Azul",wild:"Comodín"};
const app=document.querySelector("#app"),toastEl=document.querySelector("#toast");
let room=null, selectedGame="chess",selected=null,device=null,busy=false,polling=false,toastTimer,networkDown=false;
let lobbyMode="network",handoff=null,localNames=[],localCount=2,networkName="",joinName="",joinCode="",triviaSeconds=30,difficulty="normal";
const difficultyLabels={easy:"Fácil",normal:"Normal",hard:"Difícil"};
let syncedTimer=null,lastTimeoutRequest=0;
const hiddenGames=new Set(["naval","domino","cards","trivia"]);
let invite=new URL(location.href).searchParams.get("sala")||"";
try{device=JSON.parse(localStorage.getItem("ozkiu.arena.session")||"null")}catch{}
function esc(v){return String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
function toast(t){toastEl.textContent=t;toastEl.style.display="block";clearTimeout(toastTimer);toastTimer=setTimeout(()=>toastEl.style.display="none",4000)}
function saveDevice(v){device=v;try{if(v)localStorage.setItem("ozkiu.arena.session",JSON.stringify(v));else localStorage.removeItem("ozkiu.arena.session")}catch{}}
function cachedName(){try{return localStorage.getItem("ozkiu.arena.name")||""}catch{return ""}}
function storeName(s){try{localStorage.setItem("ozkiu.arena.name",s)}catch{}}
async function api(path,body={},auth=device?.local?device.tokens[room?.you??0]:device?.token){
 const r=await fetch("/arena/api/"+path,{method:"POST",headers:{"Content-Type":"application/json",...(auth?{"Authorization":"Bearer "+auth}:{})},body:JSON.stringify(body),cache:"no-store",signal:AbortSignal.timeout(9000)});
 const j=await r.json();if(!r.ok)throw new Error(j.error||"No se pudo conectar.");return j
}
function syncTimer(meta){
 if(!meta||meta.deadline==null||!Number.isFinite(meta.server_now)){syncedTimer=null;return}
 if(syncedTimer?.deadline!==meta.deadline)lastTimeoutRequest=0;
 syncedTimer={deadline:meta.deadline,ms:Math.max(0,(meta.deadline-meta.server_now)*1000),at:Date.now(),seconds:meta.seconds};
}
function remainingMs(){return syncedTimer?Math.max(0,syncedTimer.ms-(Date.now()-syncedTimer.at)):0}
function countdown(){
 const ms=remainingMs(),seconds=syncedTimer?.seconds||30,pct=Math.min(100,ms/(seconds*1000)*100);
 return '<div class="trivia-timer '+(ms<6000?"urgent":"")+'"><div class="row spread"><span>Tiempo restante</span><strong class="trivia-clock" aria-label="Segundos restantes">'+Math.ceil(ms/1000)+' s</strong></div><div class="timer-track"><div class="timer-fill" style="width:'+pct+'%"></div></div></div>';
}
function timerTick(){
 if(!syncedTimer)return;
 const ms=remainingMs(),sec=Math.ceil(ms/1000);
 const el=document.querySelector(".trivia-clock"),fill=document.querySelector(".timer-fill"),timer=document.querySelector(".trivia-timer");
 if(el)el.textContent=sec+" s";
 if(fill)fill.style.width=Math.min(100,ms/(syncedTimer.seconds*1000)*100)+"%";
 if(timer)timer.classList.toggle("urgent",ms<6000);
 if(ms<=0){
  document.querySelectorAll('[data-action="answer"]').forEach(b=>b.disabled=true);
  if(!busy&&!polling&&Date.now()-lastTimeoutRequest>1000){lastTimeoutRequest=Date.now();refresh(true)}
 }
}
setInterval(timerTick,150);
function feedbackText(f,names){
 if(!f)return "";
 return '<p class="trivia-feedback">'+esc(names[f.player])+(f.timeout?" se quedó sin tiempo. Respuesta: "+esc(f.answer):f.correct?" acertó.":" falló. Respuesta: "+esc(f.answer))+'</p>';
}
function sharedMeta(r){
 const {state,...meta}=r;
 return {...meta,turn:state.turn,winners:state.winners,moves:state.moves,message:"",
 ...(r.game==="trivia"?{deadline:state.deadline,server_now:state.deadline!=null?state.deadline-remainingMs()/1000:state.server_now,seconds:state.seconds,number:state.number,total:state.total,feedback:state.feedback,trivia_scores:state.scores}:{})};
}
function update(r,force=false){if(room&&room.code===r.code&&r.rev<room.rev)return;syncTimer(r.game==="trivia"&&r.status==="playing"?r.state:null);if(r.mode==="shared"&&hiddenGames.has(r.game)&&document.visibilityState==="hidden"){showLocalPass(sharedMeta(r));return;}if(!room||room.rev!==r.rev||room.code!==r.code||force){room=r;selected=null;renderRoom()}else room=r}
async function operate(path,data={}){
 if(busy||!room)return;busy=true;
 try{
  const response=await api(path,{code:room.code,rev:room.rev,...data});
  if(response.handoff)await switchLocal(response.handoff);else update(response,true);
 }
 catch(e){toast(e.message);await refresh(true)}
 finally{busy=false}
}
function makeMove(action){return operate("move",{action})}
async function refresh(force=false){
 if(!device||polling||busy&&!force)return;polling=true;const current=device;
 try{
 if(current.local){
  const summary=await api("local_status",{code:current.code},current.tokens[0]);
  if(device===current)await switchLocal(summary);
  return;
 }
 const r=await api("state",{code:current.code},current.token);
 if(device!==current)return;
 if(networkDown){networkDown=false;toast("Conexión recuperada.");force=true}
 update(r,force)
 }catch(e){if(device!==current)return;if(!networkDown){networkDown=true;toast("Conexión no disponible: "+e.message)}if(!room){showLobby();toast("No se pudo recuperar la sala. Revisa el código o crea otra.")}}
 finally{polling=false}
}
setInterval(()=>{if(room&&!device?.local&&document.visibilityState==="visible")refresh()},1000);
document.addEventListener("visibilitychange",()=>{if(room&&!device?.local&&document.visibilityState==="visible")refresh(true)});
document.addEventListener("visibilitychange",()=>{
 if(device?.local&&room&&hiddenGames.has(room.game)&&document.visibilityState==="hidden"){
  // Clear the board immediately; recalculate turn on return or explicit resume.
  showLocalPass(sharedMeta(room));
 }
});
function button(label,action,cls="",disabled=false,attrs=""){return '<button type="button" class="'+cls+'" data-action="'+action+'" '+(disabled?'disabled ':'')+attrs+'>'+label+'</button>'}
function rememberDraft(){
 const diff=document.querySelector("#difficulty");if(diff)difficulty=diff.value;
 const timing=document.querySelector("#triviaSeconds");if(timing)triviaSeconds=Number(timing.value);
 const name=document.querySelector("#name"),jn=document.querySelector("#joinName"),jc=document.querySelector("#joinCode"),cap=document.querySelector("#capacity");
 if(name)networkName=name.value;
 if(jn)joinName=jn.value;
 if(jc)joinCode=jc.value;
 if(cap)localCount=Number(cap.value);
 document.querySelectorAll(".local-name").forEach((el,i)=>localNames[i]=el.value);
}
function showLobby(){
 room=null;selected=null;handoff=null;syncTimer(null);
 const g=games[selectedGame],local=lobbyMode==="local",solo=lobbyMode==="solo";
 localCount=Math.min(g[2],Math.max(g[1],localCount));
 app.innerHTML='<section class="hero"><div class="eyebrow">Juegos en familia</div><h1>Una partida en familia.</h1><p class="sub">Juega contra OZKIU, con la familia en la misma pantalla o desde distintos dispositivos.</p></section>'+
 '<section class="panel"><h2>Crear partida</h2><div class="mode-picker">'+button("Mismo dispositivo","modeLocal",local?"primary":"ghost")+button("Varios dispositivos","modeNetwork",lobbyMode==="network"?"primary":"ghost")+button("Contra OZKIU","modeSolo",solo?"primary":"ghost")+'</div>'+
 '<div class="row">'+(!local?'<label>Tu nombre<input id="name" maxlength="24" autocomplete="nickname" value="'+esc(networkName||cachedName())+'" placeholder="Tu nombre"></label>':"")+'<label>'+(solo?"Jugadores (tú + rivales)":"Jugadores")+'<select id="capacity">'+Array.from({length:g[2]-g[1]+1},(_,i)=>'<option '+(i+g[1]===localCount?"selected":"")+'>'+String(i+g[1])+'</option>').join("")+'</select></label></div>'+
 (solo?'<label>Dificultad<select id="difficulty">'+Object.entries(difficultyLabels).map(([k,v])=>'<option value="'+k+'" '+(difficulty===k?"selected":"")+'>'+v+'</option>').join("")+'</select></label>':"")+
 (selectedGame==="trivia"?'<label>Tiempo por pregunta<select id="triviaSeconds">'+[15,30,45,60].map(n=>'<option value="'+n+'" '+(n===triviaSeconds?"selected":"")+'>'+n+' segundos</option>').join("")+'</select></label>':"")+
 (local?'<div class="local-names">'+Array.from({length:localCount},(_,i)=>'<label>Jugador '+(i+1)+'<input class="local-name" maxlength="24" autocomplete="off" value="'+esc(localNames[i]??(i===0?cachedName():""))+'" placeholder="Nombre jugador '+(i+1)+'"></label>').join("")+'</div>':"")+
 '<div class="games">'+Object.entries(games).map(([k,v])=>'<button type="button" class="tile '+(selectedGame===k?"selected":"")+'" data-action="selectGame" data-key="'+k+'"><span class="symbol">'+v[3]+'</span><strong>'+v[0]+'</strong><span class="players">'+v[1]+(v[1]===v[2]?"":"–"+v[2])+' jugadores</span><span class="descr">'+({chess:"Estrategia clásica",checkers:"Captura y corona",naval:"Descubre la flota rival",connect:"Conecta cuatro fichas",tic:"Completa una línea",othello:"Rodea al rival",domino:"Encadena las fichas",trivia:"Demuestra lo que sabes",cards:"Cambia el color y gana"}[k])+'</span></button>').join("")+'</div>'+button((solo?"Jugar contra OZKIU · ":local?"Jugar a ":"Crear sala de ")+g[0],solo?"createSolo":local?"createLocal":"create","primary")+'</section>'+
 (lobbyMode==="network"?'<section class="panel join"><h2>Unirse a una partida</h2><div class="row"><label>Tu nombre<input id="joinName" maxlength="24" autocomplete="nickname" value="'+esc(joinName||cachedName())+'" placeholder="Tu nombre"></label><label>Código de sala<input id="joinCode" autocapitalize="characters" maxlength="8" value="'+esc(joinCode||invite)+'" placeholder="Código de 8 caracteres"></label></div>'+button("Entrar a la sala","join","primary")+'</section>':"")+
 (device?'<section class="panel join">'+button("Recuperar mi partida anterior","resume","ghost")+'</section>':"");
}
function showLocalPass(r){
 room=null;selected=null;handoff=r;
 syncTimer(r.game==="trivia"&&r.status==="playing"?r:null);
 const trivia=r.game==="trivia",running=trivia&&r.deadline!=null;
 const finished=r.status==="finished",title=finished?(r.winners.length?"Victoria de "+r.winners.map(i=>r.names[i]).join(", "):"Empate"):(trivia?"Jugador "+(r.turn+1)+": ":"Turno de ")+r.names[r.turn];
 app.innerHTML='<section class="hero"><div class="eyebrow">'+esc(games[r.game][0])+' · Mismo dispositivo</div><div class="row spread"><h1>'+esc(games[r.game][0])+'</h1>'+button("Salir al menú","leave","ghost")+'</div></section>'+
 '<section class="panel handoff"><div class="pass-symbol">'+(finished?"★":"↔")+'</div><h2>'+esc(title)+'</h2>'+
 '<p class="sub">'+(finished?esc(r.message||"Ronda terminada."):trivia?(running?"La pregunta ya está en curso. El reloj sigue avanzando.":"¿Listo, "+esc(r.names[r.turn])+"? Pulsa Aceptar para revelar la pregunta y comenzar los "+r.seconds+" segundos."):"Entrega el dispositivo a "+esc(r.names[r.turn])+". La partida está oculta hasta que toque Continuar.")+'</p>'+
 (trivia?'<p class="sub">Pregunta '+r.number+' de '+r.total+'</p>'+feedbackText(r.feedback,r.names):"")+
 (running&&!finished?countdown():"")+
 '<div class="people">'+r.names.map((n,i)=>'<span class="person '+(!finished&&i===r.turn?"active":"")+'">'+esc(n)+' · '+(trivia&&r.trivia_scores?r.trivia_scores[i]+' pts':r.scores[i]+' victorias')+'</span>').join("")+'</div>'+
 (finished?button("Jugar revancha","localRematch","primary") :button((trivia&&!running?"Aceptar":"Continuar")+" — "+esc(r.names[r.turn]),"localReveal","primary"))+'</section>'+
 (r.history.length?'<section class="panel join"><h2>Historial de la partida</h2><div class="history">'+r.history.slice().reverse().map(h=>'<div>Ronda '+h.round+' · '+esc(h.winners.length?h.winners.map(i=>r.names[i]).join(", "):"Empate")+' · '+esc(h.message)+'</div>').join("")+'</div></section>':"");
}
async function revealLocal(){
 const current=device,r=handoff;
 if(!current?.local||!r||r.status!=="playing")return;
 const auth=current.tokens[r.turn],active=r.game==="trivia"&&r.deadline==null
   ?await api("move",{code:current.code,rev:r.rev,action:{type:"ready"}},auth)
   :await api("state",{code:current.code},auth);
 if(device===current&&handoff===r){
  if(active.handoff)await switchLocal(active.handoff);
  else{handoff=null;update(active,true)}
 }
}
async function switchLocal(summary){
 showLocalPass(summary);
 // Chess, checkers, tic-tac-toe, four-in-line and reversi use public boards.
 // No handoff is necessary: directly rotate the board/select the current seat.
 if(summary.status==="playing"&&!hiddenGames.has(summary.game))await revealLocal();
}
app.addEventListener("change",e=>{
 if(e.target.id==="capacity"&&lobbyMode==="local"){rememberDraft();showLobby()}
});
function roomHeader(){
 const g=games[room.game],s=room.state;
 return '<section class="hero"><div class="eyebrow">'+esc(g[0])+' · Ronda '+room.round+'</div><div class="row spread"><h1>'+g[0]+'</h1>'+button("Salir al menú","leave","ghost")+'</div><p class="sub">'+(room.mode==="shared"?"Mismo dispositivo":room.mode==="solo"?"Contra OZKIU · "+difficultyLabels[room.difficulty]:"Sala "+esc(room.code))+'</p></section>'+
 '<div class="people">'+room.names.map((n,i)=>'<span class="person '+(room.status==="playing"&&s.turn===i?"active":"")+'">'+esc(n)+(i===room.you&&room.mode!=="shared"?" (tú)":"")+' · '+(room.scores[i]||0)+' victorias</span>').join("")+'</div>';
}
function renderRoom(){
 const s=room.state,playing=room.status==="playing",mine=playing&&s.turn===room.you;
 let body=roomHeader();
 if(room.status==="waiting"){
  body+='<section class="panel"><h2>Invita a los jugadores</h2><div class="code">'+esc(room.code)+'</div><p class="muted">Comparte el código o el enlace. '+room.names.length+' de '+room.capacity+' jugadores conectados a la sala.</p><div class="row">'+button("Copiar código","copyCode","primary")+button("Copiar enlace","copyLink","ghost")+'</div>'+
  (room.you===0?button("Comenzar partida","start","primary",room.names.length<games[room.game][1]):'<p class="sub">Esperando que el anfitrión inicie.</p>')+'</section>';
 }else{
  let status=playing?(mine?(room.mode==="shared"?"Turno de "+room.names[s.turn]:"Tu turno"):'Turno de '+room.names[s.turn]):(s.winners.length?"Ganador"+(s.winners.length>1?"es":"")+": "+s.winners.map(i=>room.names[i]).join(", "):"Empate");
  body+='<section class="panel gamearea"><div class="status"><span class="turn">'+esc(status)+'</span><span>Jugada '+s.moves+'</span></div>'+
  (s.message?'<p>'+esc(s.message)+'</p>':"")+gameBoard(s,mine)+
  (room.mode==="solo"&&room.bot_log?.length?'<details class="bot-log"><summary>Últimas jugadas de OZKIU</summary>'+room.bot_log.map(m=>'<p>'+esc(m)+'</p>').join("")+'</details>':"")+
  '<p class="rules">'+esc(games[room.game][4])+'</p>'+
  (playing&&(room.names.length===2||room.mode==="solo")?button("Rendirse","resign","ghost"):"")+
  (!playing?button(room.mode==="solo"?"Jugar revancha":room.rematch.includes(room.you)?"Esperando a los demás ("+room.rematch.length+"/"+room.names.length+")":"Pedir revancha","rematch","primary",room.rematch.includes(room.you)):"")+'</section>';
 }
 if(room.history.length)body+='<section class="panel"><h2>Historial de la sala</h2><div class="history">'+room.history.slice().reverse().map(h=>'<div>Ronda '+h.round+' · '+esc(h.winners.length?h.winners.map(i=>room.names[i]).join(", "):"Empate")+' · '+esc(h.message)+'</div>').join("")+'</div></section>';
 app.innerHTML='<div class="room">'+body+'</div>';
}
function board(rows,cols,classes,fn,reverse=false){
 let ids=Array.from({length:rows*cols},(_,i)=>i);if(reverse)ids.reverse();
 return '<div class="board '+classes+'" style="--cols:'+cols+'">'+ids.map(fn).join("")+'</div>'
}
function square(i,html,cls,action,disabled=false,extra=""){return button(html,action,"square "+cls,disabled,'data-index="'+i+'" aria-label="Casilla '+(i+1)+'" '+extra)}
function checkerColored(v){return v===0?"":'<span class="chip p'+(v>0?0:1)+'">'+(Math.abs(v)===2?"♛":"")+'</span>'}
function gameBoard(s,mine){
 const g=room.game,p=room.you;
 if(g==="tic")return board(3,3,"tic",i=>square(i,s.board[i]===-1?"":'<span class="p'+s.board[i]+'">'+(s.board[i]===0?"✕":"○")+'</span>',"","cell",!mine||s.board[i]!==-1));
 if(g==="connect")return board(6,7,"connect",i=>square(i,s.board[i]===-1?"":'<span class="chip p'+s.board[i]+'"></span>',"","col",!mine||s.board[i%7]!==-1));
 if(g==="othello")return board(8,8,"",i=>square(i,s.board[i]===-1?"":'<span class="chip p'+s.board[i]+'"></span>',"dark "+(s.legal.includes(i)?"legal":""),"cell",!mine||!s.legal.includes(i)));
 if(g==="chess"||g==="checkers"){
  const symbols={k:"♚",q:"♛",r:"♜",b:"♝",n:"♞",p:"♟"};
  return board(8,8,g,i=>{
   let v=s.board[i],html=g==="checkers"?checkerColored(v):v==="."?"":'<span class="'+(v===v.toUpperCase()?"whitepiece":"blackpiece")+'">'+symbols[v.toLowerCase()]+'</span>';
   let from=s.legal.some(m=>m[0]===i),to=s.legal.some(m=>m[0]===selected&&m[1]===i);
   return square(i,html,((Math.floor(i/8)+i%8)%2?"dark":"light")+(selected===i?" selected":"")+(to?" legal":""),"piece",!mine||(!from&&!to));
  },p===1);
 }
 if(g==="naval"){
  return '<div class="fleetgrid"><div><h3>Rival · '+s.remaining[1]+' barcos</h3>'+board(8,8,"nav",i=>square(i,s.shots[i]==="hit"?"✕":s.shots[i]==="miss"?"•":"",s.shots[i]||"","cell",!mine||Object.hasOwn(s.shots,i)))+'</div><div><h3>Tu flota · '+s.remaining[0]+' barcos</h3>'+board(8,8,"nav",i=>square(i,s.incoming.includes(i)?(s.own.includes(i)?"✕":"•"):"",s.incoming.includes(i)?(s.own.includes(i)?"hit":"miss"):(s.own.includes(i)?"ship":""),"none",true))+'</div></div>';
 }
 if(g==="trivia"){
  const stats='<div class="people">'+s.scores.map((v,i)=>'<span class="person">'+esc(room.names[i])+': '+v+' pts</span>').join("")+'</div>';
  const info=room.mode==="solo"&&room.human_feedback&&s.feedback?.player!==0?feedbackText(room.human_feedback,room.names)+feedbackText(s.feedback,room.names):feedbackText(s.feedback,room.names);
  if(s.done)return stats+info;
  const progress='<p class="sub">Pregunta '+s.number+' de '+s.total+'</p>';
  if(s.deadline==null){
   const label="Jugador "+(s.turn+1)+": "+esc(room.names[s.turn]);
   return stats+info+progress+'<div class="trivia-ready"><h2>'+label+'</h2><p class="sub">'+(mine?"Pulsa Aceptar cuando estés listo. Tendrás "+s.seconds+" segundos para responder.":"Esperando a que el jugador acepte.")+'</p>'+(mine?button("Aceptar","triviaReady","primary"):"")+'</div>';
  }
  const timer=countdown();
  if(!s.question)return stats+info+progress+timer+'<p class="sub">'+esc(room.names[s.turn])+' está respondiendo.</p>';
  return stats+info+progress+timer+'<div class="question">'+esc(s.question[0])+'</div><div class="answers">'+s.question[1].map((a,i)=>button(esc(a),"answer","",!mine||remainingMs()<=0,'data-index="'+i+'"')).join("")+'</div>';
 }
 if(g==="domino"){
  const domino=(t)=>'<b>'+t[0]+'</b><i></i><b>'+t[1]+'</b>';
  return '<div class="people">'+s.counts.map((n,i)=>'<span class="person">'+esc(room.names[i])+': '+n+' fichas</span>').join("")+'</div><h3>Mesa</h3><div class="tiles">'+(s.chain.length?s.chain.map(t=>'<div class="domino">'+domino(t)+'</div>').join(""):'<p class="muted">Sin fichas aún.</p>')+'</div><h3>Tus fichas</h3><div class="tiles">'+s.hand.map((t,i)=>button(domino(t),"dominoSelect","domino "+(selected===i?"selected":""),!mine||!s.legal.some(l=>l[0]===i),'data-index="'+i+'"')).join("")+'</div>'+
  (selected!==null?'<div class="row">'+button("Colocar izquierda","dominoLeft","primary",!s.legal.some(l=>l[0]===selected&&l[1]==="L"))+button("Colocar derecha","dominoRight","primary",!s.legal.some(l=>l[0]===selected&&l[1]==="R"))+'</div>':"")+
  '<div class="row">'+button("Robar ("+s.pile+")","draw","",!mine||!!s.legal.length||!s.pile)+button("Pasar","pass","",!mine||!!s.legal.length||!!s.pile)+'</div>';
 }
 if(g==="cards"){
  const card=(t)=>'<span>'+esc(t[1]==="cambia"?"↔":t[1])+'</span><small>'+esc(labels[t[0]])+'</small>';
  return '<div class="people">'+s.counts.map((n,i)=>'<span class="person">'+esc(room.names[i])+': '+n+' cartas</span>').join("")+'</div><div class="row"><div class="playingcard card-'+s.top[0]+'">'+card(s.top)+'</div><div><h3>Color actual: '+labels[s.color]+'</h3><p class="sub">Mazo: '+s.pile+' cartas</p></div></div><h3>Tu mano</h3><div class="cards">'+s.hand.map((t,i)=>button(card(t),"card","playingcard card-"+t[0],!mine||!s.legal.includes(i),'data-index="'+i+'"')).join("")+'</div>'+
  (selected!==null&&s.hand[selected]?.[0]==="wild"?'<p>Elige el nuevo color:</p><div class="row">'+Object.keys(labels).filter(x=>x!=="wild").map(c=>button(labels[c],"color","card-"+c,false,'data-color="'+c+'"')).join("")+'</div>':"")+
  button("Robar una carta y pasar","draw","ghost",!mine);
 }
 return "";
}
app.addEventListener("click",async e=>{
 const b=e.target.closest("button[data-action]");if(!b||b.disabled)return;
 const a=b.dataset.action,i=Number(b.dataset.index);
 if(a==="selectGame"||a==="modeLocal"||a==="modeNetwork"||a==="modeSolo"){
  rememberDraft();
  if(a==="selectGame")selectedGame=b.dataset.key;
  else lobbyMode=a==="modeLocal"?"local":a==="modeSolo"?"solo":"network";
  showLobby();return;
 }
 if(a==="createSolo"){
  if(busy)return;
  const nm=document.querySelector("#name").value.trim();if(!nm){toast("Escribe tu nombre.");return}
  if(device&&!confirm("Se reemplazará el acceso guardado a la partida anterior en este navegador. ¿Continuar?"))return;
  busy=true;b.disabled=true;
  try{
   const data={game:selectedGame,name:nm,capacity:Number(document.querySelector("#capacity").value),difficulty:document.querySelector("#difficulty").value,...(selectedGame==="trivia"?{trivia_seconds:Number(document.querySelector("#triviaSeconds").value)}:{})};
   const j=await api("create_solo",data,null);
   storeName(nm);saveDevice({code:j.room.code,token:j.token,solo:true});update(j.room,true);history.replaceState(null,"","/arena/");
  }catch(e){toast(e.message);b.disabled=false}finally{busy=false}
  return;
 }
 if(a==="createLocal"){
  if(busy)return;
  if(device&&!confirm("Se reemplazará el acceso guardado a la partida anterior en este navegador. ¿Continuar?"))return;
  const names=Array.from(document.querySelectorAll(".local-name"),el=>el.value.trim());
  if(names.some(n=>!n)){toast("Escribe el nombre de todos los jugadores.");return}
  busy=true;b.disabled=true;
  try{
   const j=await api("create_local",{names,game:selectedGame,...(selectedGame==="trivia"?{trivia_seconds:Number(document.querySelector("#triviaSeconds").value)}:{})},null);
   storeName(names[0]);saveDevice({local:true,code:j.summary.code,tokens:j.tokens});
   history.replaceState(null,"","/arena/");await switchLocal(j.summary);
  }catch(e){toast(e.message);b.disabled=false}finally{busy=false}
  return;
 }
 if(a==="localReveal"){
  if(busy)return;busy=true;b.disabled=true;
  try{await revealLocal()}catch(e){toast(e.message);await refresh(true);b.disabled=false}finally{busy=false}return;
 }
 if(a==="localRematch"){
  if(busy||!handoff)return;busy=true;b.disabled=true;
  try{const r=await api("local_rematch",{code:handoff.code,rev:handoff.rev},device.tokens[0]);await switchLocal(r.handoff)}
  catch(e){toast(e.message);await refresh(true);b.disabled=false}finally{busy=false}return;
 }
 if(a==="create"||a==="join"){
  if(busy)return;
  if(device&&room===null&&!confirm("Crear o unirse a otra sala reemplazará el acceso guardado a tu partida anterior en este navegador. ¿Continuar?"))return;
  const nm=document.querySelector(a==="create"?"#name":"#joinName").value.trim();if(!nm){toast("Escribe tu nombre.");return}
  const payload=a==="create"?{name:nm,game:selectedGame,capacity:Number(document.querySelector("#capacity").value),...(selectedGame==="trivia"?{trivia_seconds:Number(document.querySelector("#triviaSeconds").value)}:{})}:{name:nm,code:document.querySelector("#joinCode").value.trim()};
  busy=true;b.disabled=true;
  try{const j=await api(a,payload,null);storeName(nm);saveDevice({code:j.room.code,token:j.token});update(j.room,true);history.replaceState(null,"","/arena/")}
  catch(err){toast(err.message);b.disabled=false}finally{busy=false}return;
 }
 if(a==="resume"){await refresh(true);return}
 if(a==="leave"){if(busy)return;showLobby();return}
 if(!room)return;
 if(a==="copyCode"||a==="copyLink"){
  const text=a==="copyCode"?room.code:location.origin+"/arena/?sala="+encodeURIComponent(room.code);
  try{await navigator.clipboard.writeText(text);toast("Copiado.")}catch{prompt("Copia este texto:",text)}return
 }
 if(a==="start"||a==="rematch"){operate(a);return}
 if(a==="resign"){if(confirm("¿Terminar esta partida y dar la victoria al rival?"))operate(a);return}
 if(a==="cell"){makeMove({cell:i});return}
 if(a==="col"){makeMove({col:i%7});return}
 if(a==="piece"){
  const s=room.state;
  if(selected!==null&&s.legal.some(m=>m[0]===selected&&m[1]===i)){
   let from=selected,promotion="q";
   if(room.game==="chess"&&s.board[from].toLowerCase()==="p"&&(i<8||i>=56)){
    let ch=prompt("Promoción: q (reina), r (torre), b (alfil), n (caballo)","q");
    if(ch===null)return;promotion=ch.toLowerCase();if(!["q","r","b","n"].includes(promotion)){toast("Elige q, r, b o n.");return}
   }
   makeMove({from,to:i,promotion});return
  }
  if(s.legal.some(m=>m[0]===i)){selected=selected===i?null:i;renderRoom()}return
 }
 if(a==="triviaReady"){makeMove({type:"ready"});return}
 if(a==="answer"){if(remainingMs()>0)makeMove({answer:i});else refresh(true);return}
 if(a==="dominoSelect"){selected=i;renderRoom();return}
 if(a==="dominoLeft"||a==="dominoRight"){makeMove({index:selected,edge:a==="dominoLeft"?"L":"R"});return}
 if(a==="draw"||a==="pass"){makeMove({type:a});return}
 if(a==="card"){
  if(room.state.hand[i][0]==="wild"){selected=i;renderRoom()}else makeMove({index:i});return
 }
 if(a==="color"){makeMove({index:selected,color:b.dataset.color});return}
});
showLobby();
if((device?.local||device?.solo)&&!invite){lobbyMode=device.local?"local":"solo";showLobby()}
if(device&&!invite)refresh(true);
