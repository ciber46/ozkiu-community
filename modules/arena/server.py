"""Local Arena service. Uses only the Python standard library."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import os,json,sqlite3,secrets,hashlib,time,re
from urllib.parse import urlsplit
from contextlib import contextmanager
from games import GAMES,initial,move,view,require,expire_trivia,trivia_meta,TRIVIA_SECONDS,DEFAULT_TRIVIA_SECONDS
from bots import LEVELS,action_for,describe

ROOT=Path(__file__).resolve().parent
DB=Path(os.environ.get("ARENA_DB",str(ROOT/"data"/"arena.sqlite3")))
DB.parent.mkdir(parents=True,exist_ok=True)
ALPHABET="ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
def digest(token):return hashlib.sha256(token.encode()).hexdigest()
def token():return secrets.token_urlsafe(32)
def now():return int(time.time())

@contextmanager
def connection(write=False):
    db=sqlite3.connect(DB,timeout=8,isolation_level=None)
    try:
        if write:db.execute("BEGIN IMMEDIATE")
        yield db
        if write:db.commit()
    except:
        db.rollback();raise
    finally:db.close()

def setup():
    with connection() as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("CREATE TABLE IF NOT EXISTS rooms(code TEXT PRIMARY KEY, body TEXT NOT NULL, updated INTEGER NOT NULL)")

def name(value):
    require(isinstance(value,str),"Escribe tu nombre.")
    value=" ".join(value.split())
    require(1<=len(value)<=24 and all(c.isprintable() for c in value),"Nombre de 1 a 24 caracteres.")
    return value

def save(db,r):
    db.execute("INSERT OR REPLACE INTO rooms VALUES(?,?,?)",(r["code"],json.dumps(r,ensure_ascii=False),now()))
def get(db,code):
    require(isinstance(code,str),"Código inválido.")
    code=code.upper().strip();result=db.execute("SELECT body FROM rooms WHERE code=?",(code,)).fetchone()
    require(result is not None,"Sala no encontrada.");return json.loads(result[0])
def identify(r,auth):
    require(isinstance(auth,str) and 30<len(auth)<100,"Vuelve a entrar con tu dispositivo.")
    h=digest(auth)
    for i,p in enumerate(r["players"]):
        if secrets.compare_digest(p["token"],h):return i
    raise ValueError("No perteneces a esta sala.")

def public(r,p):
    data={k:r[k] for k in ("code","game","capacity","status","rev","round","history","rematch")}
    data["names"]=[x["name"] for x in r["players"]];data["you"]=p
    data["scores"]=[sum(i in h["winners"] for h in r["history"]) for i in range(len(r["players"]))]
    data["state"]=view(r["game"],r["state"],p,len(r["players"])) if r["state"] is not None else None
    data["mode"]=r.get("mode","network")
    if r["game"]=="trivia":data["trivia_seconds"]=r.get("trivia_seconds",DEFAULT_TRIVIA_SECONDS)
    if r.get("mode")=="solo":data.update(difficulty=r["difficulty"],bot_log=r.get("bot_log",[]),human_feedback=r.get("human_feedback"))
    return data

def shared_summary(r):
    # No board, hands, fleet, or active question in the handoff screen.
    data={k:r[k] for k in ("code","game","capacity","status","rev","round","history")}
    data["names"]=[x["name"] for x in r["players"]]
    data["scores"]=[sum(i in h["winners"] for h in r["history"]) for i in range(len(r["players"]))]
    data.update(turn=r["state"]["turn"],moves=r["state"]["moves"],
                winners=r["state"]["winners"],message=r["state"]["message"],mode="shared")
    if r["game"]=="trivia":
        data.update(trivia_meta(r["state"]));data["trivia_scores"]=r["state"]["scores"]
    return data

def start(r):
    r["state"]=initial(r["game"],len(r["players"]))
    if r["game"]=="trivia":
        r["state"]["seconds"]=r.get("trivia_seconds",DEFAULT_TRIVIA_SECONDS)
    # Fixed seating, alternate starter for games other than chess/checkers.
    # Chess must start with white; checkers likewise with first seat.
    if r["game"] not in ("chess","checkers","othello"):
        r["state"]["turn"]=(r["round"]-1)%len(r["players"])
    r["status"]="playing";r["rematch"]=[]
    if r.get("mode")=="solo":r.update(bot_log=[],human_feedback=None)

def finish_if_done(r):
    if r["state"]["done"] and r["status"]=="playing":
        r["status"]="finished"
        r["history"].append({"round":r["round"],"winners":r["state"]["winners"],"message":r["state"]["message"],"time":now()})

def advance_bots(r,clock=None):
    """Stop at the human's turn or round end. Limit each transaction's work."""
    if r.get("mode")!="solo" or r["status"]!="playing":return False
    clock=time.time() if clock is None else clock
    state=r["state"];n=len(r["players"]);log=[];changed=False
    # A card skip, forced checkers capture, or domino draw may allow repeated bot turns.
    for _ in range(50):
        if state["done"] or state["turn"]==0:break
        p=state["turn"];a=action_for(r["game"],state,p,n,r["difficulty"])
        move(r["game"],state,p,a,n,clock);changed=True
        if r["game"]!="trivia" or a.get("type")!="ready":
            log.append(describe(r["game"],state,p,a,r["players"][p]["name"]))
        finish_if_done(r)
    if log:r["bot_log"]=log[-8:]
    return changed

def action(endpoint,data,auth):
    require(isinstance(data,dict),"Solicitud inválida.")
    # A status request may settle an expired trivia question. Serialize it with answers.
    write=True
    with connection(write) as db:
        if endpoint in ("create","create_local","create_solo"):
            game=data.get("game");require(isinstance(game,str) and game in GAMES,"Juego inválido.")
            local=endpoint=="create_local";solo=endpoint=="create_solo"
            if local:
                values=data.get("names")
                require(isinstance(values,list) and GAMES[game][1]<=len(values)<=GAMES[game][2],"Cantidad inválida.")
                names=[name(v) for v in values];capacity=len(names)
                require(len(set(v.casefold() for v in names))==capacity,"Usa nombres diferentes para cada jugador.")
            else:
                capacity=data.get("capacity");require(type(capacity) is int and GAMES[game][1]<=capacity<=GAMES[game][2],"Cantidad inválida.")
                names=[name(data.get("name"))]
                if solo:
                    level=data.get("difficulty","normal");require(isinstance(level,str) and level in LEVELS,"Dificultad inválida.")
                    for i in range(1,capacity):
                        botname="OZKIU" if capacity==2 else "OZKIU "+str(i)
                        if botname.casefold()==names[0].casefold():botname+=" · bot"
                        names.append(botname)
            # Limit stale/abandoned rooms without deleting completed histories.
            db.execute("DELETE FROM rooms WHERE updated < ? AND json_extract(body,'$.status')='waiting'",(now()-7*86400,))
            require(db.execute("SELECT count(*) FROM rooms").fetchone()[0]<2500,"Límite de salas alcanzado.")
            while True:
                code="".join(secrets.choice(ALPHABET) for _ in range(8))
                if not db.execute("SELECT 1 FROM rooms WHERE code=?",(code,)).fetchone():break
            tokens=[token() for _ in names]
            r={"code":code,"game":game,"capacity":capacity,"players":[{"name":nm,"token":digest(t)} for nm,t in zip(names,tokens)],"status":"waiting","rev":0,"round":1,"history":[],"rematch":[],"state":None,"mode":"shared" if local else "solo" if solo else "network"}
            if game=="trivia":
                duration=data.get("trivia_seconds",DEFAULT_TRIVIA_SECONDS)
                require(type(duration) is int and duration in TRIVIA_SECONDS,"Tiempo inválido.")
                r["trivia_seconds"]=duration
            if local:
                start(r);save(db,r);return {"tokens":tokens,"summary":shared_summary(r)}
            if solo:
                r["difficulty"]=level;start(r);advance_bots(r)
            save(db,r);return {"token":tokens[0],"room":public(r,0)}
        r=get(db,data.get("code"))
        if endpoint=="join":
            require(r["status"]=="waiting" and len(r["players"])<r["capacity"],"La sala ya está llena o empezó.")
            nm=name(data.get("name"));require(not any(x["name"].casefold()==nm.casefold() for x in r["players"]),"Ese nombre ya está en la sala.")
            t=token();p=len(r["players"]);r["players"].append({"name":nm,"token":digest(t)})
            r["rev"]+=1;save(db,r);return {"token":t,"room":public(r,p)}
        p=identify(r,auth)
        if r.get("mode")=="solo":require(p==0,"Los rivales automáticos no admiten acceso externo.")
        clock=time.time()
        if r["game"]=="trivia" and r["status"]=="playing" and expire_trivia(r["state"],len(r["players"]),clock):
            if r.get("mode")=="solo" and r["state"]["feedback"]["player"]==0:r["human_feedback"]=r["state"]["feedback"]
            finish_if_done(r);advance_bots(r,clock);r["rev"]+=1;save(db,r)
            # Commit the timeout without applying an answer or readiness action to the next question.
            if endpoint=="local_status" and r.get("mode")=="shared":return shared_summary(r)
            if r.get("mode")=="shared":return {"handoff":shared_summary(r)}
            return public(r,p)
        if endpoint=="local_status":
            require(r.get("mode")=="shared","No es una partida compartida.")
            return shared_summary(r)
        if endpoint=="state":
            if advance_bots(r,clock):
                r["rev"]+=1;save(db,r)
            if r.get("mode")=="shared":
                require(r["status"]=="playing" and r["state"]["turn"]==p,"Entrega el dispositivo al jugador activo.")
            return public(r,p)
        require(type(data.get("rev")) is int and data["rev"]==r["rev"],"La sala cambió. Intenta nuevamente.")
        if endpoint=="local_rematch":
            require(r.get("mode")=="shared" and p==0 and r["status"]=="finished","La partida aún no termina.")
            require(r["round"]<100,"Crea otra partida para seguir jugando.")
            r["round"]+=1;start(r)
        elif endpoint=="start":
            require(p==0 and r["status"]=="waiting","Solo el anfitrión puede iniciar.")
            require(len(r["players"])>=GAMES[r["game"]][1],"Faltan jugadores.")
            start(r)
        elif endpoint=="move":
            require(r["status"]=="playing","La partida no está activa.")
            move(r["game"],r["state"],p,data.get("action"),len(r["players"]),clock)
            if r.get("mode")=="solo" and r["game"]=="trivia" and data["action"].get("type")!="ready":r["human_feedback"]=r["state"]["feedback"]
            finish_if_done(r);advance_bots(r,clock)
        elif endpoint=="resign":
            if r.get("mode")=="shared":require(r["state"]["turn"]==p,"Es el turno de otro jugador.")
            require(r["status"]=="playing","La partida no está activa.")
            # For multiplayer, ending the match via resignation would affect other players.
            require(len(r["players"])==2 or r.get("mode")=="solo","En partidas de grupo, termina la ronda con los demás.")
            winners=[i for i in range(len(r["players"])) if i!=p]
            r["state"].update(done=True,winners=winners,message=r["players"][p]["name"]+" se rindió.")
            finish_if_done(r)
        elif endpoint=="rematch":
            require(r.get("mode")!="shared","Usa la revancha compartida.")
            require(r["status"]=="finished","La partida aún no termina.")
            if p not in r["rematch"]:r["rematch"].append(p)
            if r.get("mode")=="solo" or len(r["rematch"])==len(r["players"]):
                require(r["round"]<100,"Crea otra sala para seguir jugando.")
                r["round"]+=1;start(r);advance_bots(r,clock)
        else:raise ValueError("Ruta desconocida.")
        r["rev"]+=1;save(db,r)
        if r.get("mode")=="shared" and (r["status"]=="finished" or r["state"]["turn"]!=p or endpoint=="local_rematch"):
            return {"handoff":shared_summary(r)}
        return public(r,p)

class Handler(BaseHTTPRequestHandler):
    protocol_version="HTTP/1.1"
    def respond(self,status,content,ctype):
        self.send_response(status);self.send_header("Content-Type",ctype);self.send_header("Content-Length",str(len(content)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.end_headers();self.wfile.write(content)
    def send_json(self,status,obj):self.respond(status,json.dumps(obj,ensure_ascii=False).encode(),"application/json; charset=utf-8")
    def do_GET(self):
        path=urlsplit(self.path).path
        if path in ("/arena/","/arena","/"):f,typ="index.html","text/html"
        elif path=="/arena/app.js":f,typ="app.js","application/javascript"
        elif path=="/arena/style.css":f,typ="style.css","text/css"
        elif path=="/arena/health":self.send_json(200,{"ok":True,"version":"1.3.0"});return
        else:self.send_json(404,{"error":"Ruta no encontrada."});return
        self.respond(200,(ROOT/f).read_bytes(),typ+"; charset=utf-8")
    def do_POST(self):
        path=urlsplit(self.path).path;endpoint=path.removeprefix("/arena/api/")
        if not path.startswith("/arena/api/"):self.send_json(404,{"error":"Ruta no encontrada."});return
        if self.headers.get("Sec-Fetch-Site")=="cross-site":
            self.send_json(403,{"error":"Origen no autorizado."});return
        try:
            size=int(self.headers.get("Content-Length","0"));require(0<size<=8192,"Solicitud inválida.")
            require(self.headers.get("Content-Type","").split(";")[0]=="application/json","Formato inválido.")
            data=json.loads(self.rfile.read(size));auth=self.headers.get("Authorization","").removeprefix("Bearer ")
            result=action(endpoint,data,auth);self.send_json(200,result)
        except (ValueError,TypeError,KeyError,IndexError) as e:
            self.send_json(400,{"error":str(e) if isinstance(e,ValueError) else "Solicitud inválida."})
        except sqlite3.Error:
            self.send_json(503,{"error":"Servidor ocupado. Intenta otra vez."})
    def log_message(self,*args):pass

if __name__=="__main__":
    setup()
    ThreadingHTTPServer(("127.0.0.1",int(os.environ.get("ARENA_PORT","8096"))),Handler).serve_forever()
