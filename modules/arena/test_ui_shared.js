// Headless logic smoke test with minimal DOM fixture; no actual browser rendering.
const vm=require("node:vm"),fs=require("node:fs"),assert=require("node:assert/strict");
let markup="";
const handlers={};
const app={set innerHTML(v){markup=v},get innerHTML(){return markup},addEventListener(k,fn){handlers[k]=fn}};
const toast={style:{},textContent:""};
const storage=new Map();
const c=vm.createContext({
 document:{querySelector:s=>s==="#app"?app:s==="#toast"?toast:null,querySelectorAll:()=>[],addEventListener(){},visibilityState:"visible"},
 localStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)},
 location:{href:"http://127.0.0.1:18096/arena/",origin:"http://127.0.0.1:18096"},
 history:{replaceState(){}},URL,AbortSignal,
 fetch:(url,opts)=>fetch("http://127.0.0.1:18096"+url,opts),
 setInterval(){},setTimeout(){},clearTimeout(){},console
});
const run=code=>vm.runInContext(code,c);
(async()=>{
 run(fs.readFileSync(__dirname+"/app.js","utf8"));
 assert(markup.includes("Mismo dispositivo"));
 await run(`(async()=>{let j=await api("create_local",{game:"chess",names:["Jugador A","Jugador B"]},null);saveDevice({local:true,code:j.summary.code,tokens:j.tokens});await switchLocal(j.summary)})()`);
 assert(markup.includes("Turno de Jugador A"));assert.match(markup,/data-index="0"/);
 assert.equal(run("room.you"),0);
 await run('makeMove({from:52,to:36})');
 assert(markup.includes("Turno de Jugador B"));assert.equal(run("room.you"),1);
 assert.equal(markup.match(/data-index="(\d+)"/)[1],"63");
 await run('makeMove({from:12,to:28})');
 assert.equal(run("room.you"),0);
 assert.equal(markup.match(/data-index="(\d+)"/)[1],"0");
 // Private game: no board or hand in the handoff screen; fetch only after continue.
 await run(`(async()=>{let j=await api("create_local",{game:"cards",names:["A","B","C","D","E","F"]},null);saveDevice({local:true,code:j.summary.code,tokens:j.tokens});await switchLocal(j.summary)})()`);
 assert(markup.includes("Continuar — A"));assert(!markup.includes('class="playingcard'));assert.equal(run("room"),null);
 await run('revealLocal()');assert(markup.includes("Tu mano"));assert.equal(run("room.you"),0);
 await run('makeMove({type:"draw"})');
 assert(markup.includes("Continuar — B"));assert(!markup.includes('class="playingcard'));assert.equal(run("room"),null);
 await run('revealLocal()');assert.equal(run("room.you"),1);
 await run(`(async()=>{let j=await api("create_local",{game:"trivia",names:["A","B"],trivia_seconds:15},null);saveDevice({local:true,code:j.summary.code,tokens:j.tokens});await switchLocal(j.summary)})()`);
 assert(markup.includes("Jugador 1: A"));assert(markup.includes("Aceptar — A"));assert(!markup.includes('class="question"'));assert(!markup.includes('class="trivia-clock"'));
 await run('revealLocal()');
 assert(markup.includes('class="question"'));assert(markup.includes('class="trivia-clock"'));assert(run("remainingMs()")>0);
 await run('makeMove({answer:0})');
 assert(markup.includes("Jugador 2: B"));assert(markup.includes("Aceptar — B"));assert(!markup.includes('class="question"'));assert.equal(run("syncedTimer"),null);
 await run(`(async()=>{let j=await api("create",{game:"trivia",name:"A",capacity:2,trivia_seconds:45},null);let k=await api("join",{code:j.room.code,name:"B"},null);saveDevice({code:j.room.code,token:j.token});let r=await api("start",{code:j.room.code,rev:k.room.rev});update(r,true)})()`);
 assert(markup.includes("Jugador 1: A"));assert(markup.includes('data-action="triviaReady"'));assert(!markup.includes('class="question"'));
 await run('makeMove({type:"ready"})');
 assert(markup.includes('class="question"'));assert(run("remainingMs()")>44000);
 await run('makeMove({answer:0})');
 assert(markup.includes("Jugador 2: B"));assert(!markup.includes('data-action="triviaReady"'));assert(!markup.includes('class="question"'));
 await run(`(async()=>{let j=await api("create_solo",{game:"othello",name:"Jugador",capacity:2,difficulty:"hard"},null);saveDevice({code:j.room.code,token:j.token,solo:true});update(j.room,true)})()`);
 assert(markup.includes("Contra OZKIU · Difícil"));assert.equal(run("room.mode"),"solo");
 let legal=run("room.state.legal[0]");await run("makeMove({cell:"+legal+"})");
 assert.equal(run("room.state.turn"),0);assert(markup.includes("Últimas jugadas de OZKIU"));
 await run(`(async()=>{let j=await api("create_solo",{game:"cards",name:"Jugador",capacity:6,difficulty:"normal"},null);saveDevice({code:j.room.code,token:j.token,solo:true});update(j.room,true)})()`);
 assert.equal(run("room.names.length"),6);assert(markup.includes("OZKIU 5"));assert(markup.includes("Tu mano"));
 await run('makeMove({type:"draw"})');assert.equal(run("room.state.turn"),0);
 assert(markup.includes("Últimas jugadas de OZKIU"));
 console.log("Solo UI: Reversi y cartas con cinco rivales probados contra el servidor.");
 console.log("Trivia UI: aceptación, revelación, cuenta regresiva y siguiente jugador verificados en ambos modos.");
 console.log("Lógica de interfaz OK: ajedrez rota 0→63→0 y cartas oculta manos en cambios de turno.");
})().catch(e=>{console.error(e);process.exit(1)});
