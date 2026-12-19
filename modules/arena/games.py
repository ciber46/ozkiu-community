"""OZKIU Arena: deterministic server-side rules, no external dependencies."""
import random
import time
from copy import deepcopy

GAMES = {
    "chess": ("Ajedrez", 2, 2, "♞", "Estrategia clásica"),
    "checkers": ("Damas", 2, 2, "◉", "Captura y corona"),
    "naval": ("Batalla naval", 2, 2, "⚓", "Descubre la flota rival"),
    "connect": ("Cuatro en línea", 2, 2, "●", "Conecta cuatro fichas"),
    "tic": ("Tres en raya", 2, 2, "✕", "Completa una línea"),
    "othello": ("Reversi", 2, 2, "◐", "Rodea las fichas rivales"),
    "domino": ("Dominó", 2, 4, "▦", "Encadena las fichas"),
    "trivia": ("Trivia familiar", 2, 6, "?", "Conocimiento y diversión"),
    "cards": ("Cambio de color", 2, 6, "▰", "Cartas de colores y números"),
}
TRIVIA_SECONDS = (15, 30, 45, 60)
DEFAULT_TRIVIA_SECONDS = 30
COLORS = ["coral", "amber", "teal", "blue"]
QUESTIONS = [
("¿Cuánto es 9 × 7?",["54","63","72","56"],1),
("¿Cuál es el planeta rojo?",["Venus","Marte","Júpiter","Mercurio"],1),
("¿Cuál es la capital de Chile?",["Valdivia","Santiago","Temuco","Arica"],1),
("¿Cuántos lados tiene un hexágono?",["5","8","6","7"],2),
("¿Qué animal es un mamífero?",["Tiburón","Pulpo","Delfín","Cocodrilo"],2),
("¿Qué pieza de ajedrez se mueve en L?",["Torre","Alfil","Caballo","Reina"],2),
("¿Qué gas necesitan las personas para respirar?",["Helio","Oxígeno","Argón","Hidrógeno"],1),
("¿Cuál es el océano más grande?",["Atlántico","Índico","Ártico","Pacífico"],3),
("¿Cuántos minutos tiene una hora y media?",["60","80","90","100"],2),
("¿Cuál es el satélite natural de la Tierra?",["Luna","Sol","Marte","Saturno"],0),
("¿Qué instrumento tiene teclas blancas y negras?",["Trompeta","Violín","Piano","Tambor"],2),
("¿Cuántos centímetros hay en un metro?",["10","1000","100","50"],2),
("¿Qué animal produce miel?",["Abeja","Mariposa","Hormiga","Libélula"],0),
("¿Qué continente contiene Chile?",["África","Europa","Asia","América"],3),
("¿Cuál es el resultado de 144 ÷ 12?",["10","11","12","14"],2),
("¿Cuántas patas tiene una araña?",["6","8","10","4"],1),
("¿Qué órgano bombea la sangre?",["Cerebro","Pulmón","Corazón","Estómago"],2),
("¿Cuál es el estado del agua cuando se congela?",["Gaseoso","Líquido","Sólido","Plasma"],2),
("¿En qué deporte se usa una canasta?",["Fútbol","Tenis","Básquetbol","Natación"],2),
("¿Qué número romano representa diez?",["V","X","L","C"],1),
("¿Qué animal es conocido por sus rayas blancas y negras?",["Cebra","Jirafa","Rinoceronte","Elefante"],0),
("¿Cuántos días tiene una semana?",["5","6","7","8"],2),
("¿Cuál es el planeta más grande del sistema solar?",["Tierra","Marte","Júpiter","Neptuno"],2),
("¿Con qué sentido percibimos los sonidos?",["Vista","Gusto","Oído","Tacto"],2),
("¿Cuál es el doble de 48?",["86","96","98","100"],1),
("¿Qué es un triángulo equilátero?",["Tres lados iguales","Cuatro lados","Dos lados iguales","Sin lados"],0),
("¿Qué estación suele ser la más fría?",["Primavera","Verano","Otoño","Invierno"],3),
("¿Qué continente tiene el país Japón?",["Asia","Oceanía","Europa","África"],0),
("¿Cuántos segundos tiene un minuto?",["30","100","60","90"],2),
("¿Cuál de estos instrumentos es de cuerda?",["Flauta","Tambor","Guitarra","Trombón"],2),
("¿Cuál es la raíz cuadrada de 81?",["7","8","9","10"],2),
("¿Cómo se llama el proceso por el que las plantas utilizan la luz?",["Evaporación","Fotosíntesis","Digestión","Erosión"],1),
("¿Cuántos bits hay en un byte?",["4","8","16","32"],1),
("¿Qué animal vive principalmente en el agua?",["Caballo","Ballena","Gato","Gallina"],1),
("¿Cuál es el resultado de 25 + 37?",["52","58","62","72"],2),
("¿Qué color resulta al mezclar pintura azul y amarilla?",["Verde","Rojo","Marrón","Morado"],0),
]

def require(condition, msg="Movimiento no permitido."):
    if not condition:
        raise ValueError(msg)

def integer(value, lo, hi):
    require(type(value) is int and lo <= value <= hi, "Valor inválido.")
    return value

def end(s, winners, message):
    s.update(done=True, winners=winners, message=message)

def next_turn(s, n, step=1):
    s["turn"] = (s["turn"] + step) % n

def line_win(b,w,h,p,k):
    return any(all(0<=r+i*dr<h and 0<=c+i*dc<w and b[(r+i*dr)*w+c+i*dc]==p for i in range(k))
               for r in range(h) for c in range(w) for dr,dc in [(0,1),(1,0),(1,1),(1,-1)])

def fleet():
    while True:
        ships=[]
        for length in (4,3,3,2,2):
            candidates=[]
            for r in range(8):
                for c in range(8):
                    for dr,dc in [(1,0),(0,1)]:
                        if r+(length-1)*dr>=8 or c+(length-1)*dc>=8: continue
                        cells=[(r+i*dr)*8+c+i*dc for i in range(length)]
                        if not any(x in sh for x in cells for sh in ships): candidates.append(cells)
            if not candidates: break
            ships.append(random.choice(candidates))
        if len(ships)==5: return ships

def initial(game,n):
    s={"turn":0,"done":False,"winners":[],"message":"","moves":0}
    if game=="tic": s["board"]=[-1]*9
    elif game=="connect": s["board"]=[-1]*42
    elif game=="othello":
        s["board"]=[-1]*64
        for i,p in [(27,1),(28,0),(35,0),(36,1)]: s["board"][i]=p
    elif game=="checkers":
        s["board"]=[0]*64
        for i in range(64):
            r,c=divmod(i,8)
            if (r+c)%2: s["board"][i]=-1 if r<3 else 1 if r>=5 else 0
        s.update(forced=None,quiet=0)
    elif game=="chess":
        s.update(board=list("rnbqkbnrpppppppp"+"."*32+"PPPPPPPPRNBQKBNR"),castle="KQkq",ep=None,half=0,positions={})
        s["positions"][chess_key(s)]=1
    elif game=="naval": s.update(fleets=[fleet(),fleet()],shots=[[],[]])
    elif game=="domino":
        tiles=[[i,j] for i in range(7) for j in range(i,7)]
        random.shuffle(tiles)
        count=7 if n<=3 else 5
        s.update(hands=[tiles[i*count:(i+1)*count] for i in range(n)],pile=tiles[n*count:],chain=[],passes=0)
    elif game=="trivia":
        order=random.sample(range(len(QUESTIONS)),n*5)
        s.update(order=order,index=0,scores=[0]*n,feedback=None,seconds=DEFAULT_TRIVIA_SECONDS,deadline=None)
    elif game=="cards":
        deck=[[c,str(v)] for c in COLORS for v in range(10) for _ in range(2)]
        deck += [[c,v] for c in COLORS for v in ["salta","+2","gira"] for _ in range(2)]
        deck += [["wild","cambia"] for _ in range(4)]
        random.shuffle(deck)
        hands=[[deck.pop() for _ in range(7)] for _ in range(n)]
        i=next(i for i,c in enumerate(deck) if c[1].isdigit())
        top=deck.pop(i); s.update(hands=hands,pile=deck,discard=[top],color=top[0],direction=1)
    return s

# Reversi
def flips(b,i,p):
    if b[i]!=-1:return []
    r,c=divmod(i,8); out=[]
    for dr in (-1,0,1):
        for dc in (-1,0,1):
            if not (dr or dc):continue
            rr,cc=r+dr,c+dc; row=[]
            while 0<=rr<8 and 0<=cc<8 and b[rr*8+cc]==1-p:
                row.append(rr*8+cc);rr+=dr;cc+=dc
            if row and 0<=rr<8 and 0<=cc<8 and b[rr*8+cc]==p:out+=row
    return out

# American checkers: man captures forward, mandatory captures and chains.
def check_options(s,p):
    b=s["board"]; sign=1 if p==0 else -1; captures=[]; simple=[]
    for i,v in enumerate(b):
        if v*sign<=0 or (s["forced"] is not None and i!=s["forced"]):continue
        r,c=divmod(i,8)
        for dr in ((-1,1) if abs(v)==2 else (-sign,)):
            for dc in (-1,1):
                rr,cc=r+dr,c+dc
                if not (0<=rr<8 and 0<=cc<8):continue
                j=rr*8+cc
                if b[j]==0:simple.append([i,j])
                elif b[j]*sign<0 and 0<=rr+dr<8 and 0<=cc+dc<8 and b[(rr+dr)*8+cc+dc]==0:
                    captures.append([i,(rr+dr)*8+cc+dc])
    return captures or ([] if s["forced"] is not None else simple)

# Chess: board indices a8..h1. Full legal-move validation on server.
def side(v): return 0 if v.isupper() else 1
def enemy(v,p): return v!="." and side(v)!=p

def attacks(b,i,p):
    r,c=divmod(i,8)
    for dr,dc,types in [(-1,0,"rq"),(1,0,"rq"),(0,-1,"rq"),(0,1,"rq"),(-1,-1,"bq"),(-1,1,"bq"),(1,-1,"bq"),(1,1,"bq")]:
        rr,cc=r+dr,c+dc; d=1
        while 0<=rr<8 and 0<=cc<8:
            v=b[rr*8+cc]
            if v!=".":
                if side(v)==p and (v.lower() in types or (d==1 and v.lower()=="k") or (d==1 and dr==(1 if p==0 else -1) and dc!=0 and v.lower()=="p")):return True
                break
            rr+=dr;cc+=dc;d+=1
    for dr,dc in [(1,2),(2,1),(-1,2),(-2,1),(1,-2),(2,-1),(-1,-2),(-2,-1)]:
        rr,cc=r+dr,c+dc
        if 0<=rr<8 and 0<=cc<8 and b[rr*8+cc]==("N" if p==0 else "n"):return True
    return False

def checked(b,p): return attacks(b,b.index("K" if p==0 else "k"),1-p)

def pseudo(s,p):
    b=s["board"]
    for i,v in enumerate(b):
        if v=="." or side(v)!=p:continue
        r,c=divmod(i,8);kind=v.lower()
        if kind=="p":
            d=-1 if p==0 else 1; rr=r+d
            if 0<=rr<8:
                j=rr*8+c
                if b[j]==".":
                    yield [i,j]
                    if r==(6 if p==0 else 1) and b[(r+2*d)*8+c]==".":yield [i,(r+2*d)*8+c]
                for dc in (-1,1):
                    if 0<=c+dc<8:
                        j=rr*8+c+dc
                        if (enemy(b[j],p) and b[j].lower()!="k") or (j==s["ep"] and b[j]=="."):yield [i,j]
            continue
        dirs=[]
        if kind=="n":dirs=[(1,2),(2,1),(-1,2),(-2,1),(1,-2),(2,-1),(-1,-2),(-2,-1)]
        if kind in "rkq":dirs += [(-1,0),(1,0),(0,-1),(0,1)]
        if kind in "bkq":dirs += [(-1,-1),(-1,1),(1,-1),(1,1)]
        for dr,dc in dirs:
            for d in range(1,2 if kind in "nk" else 8):
                rr,cc=r+dr*d,c+dc*d
                if not(0<=rr<8 and 0<=cc<8):break
                j=rr*8+cc
                if b[j]==".":yield [i,j]
                else:
                    if enemy(b[j],p) and b[j].lower()!="k":yield [i,j]
                    break
        if kind=="k" and i==(60 if p==0 else 4) and not checked(b,p):
            for flag,rook,empty,path,target in [
                ("K" if p==0 else "k",i+3,[i+1,i+2],[i+1,i+2],i+2),
                ("Q" if p==0 else "q",i-4,[i-1,i-2,i-3],[i-1,i-2],i-2)]:
                if flag in s["castle"] and b[rook]==("R" if p==0 else "r") and all(b[x]=="." for x in empty):
                    safe=True
                    for pos in path:
                        temp=b.copy();temp[i]=".";temp[pos]=v
                        if attacks(temp,pos,1-p):safe=False
                    if safe:yield [i,target]

def chess_board(s,i,j,p,promo="q"):
    b=s["board"].copy();v=b[i];b[i]="."
    if v.lower()=="p" and j==s["ep"] and b[j]=="." and i%8!=j%8:b[j+(8 if p==0 else -8)]="."
    if v.lower()=="k" and abs(j-i)==2:
        rook=i+3 if j>i else i-4;dest=i+1 if j>i else i-1
        b[dest]=b[rook];b[rook]="."
    if v.lower()=="p" and j//8 in (0,7):v=promo.upper() if p==0 else promo.lower()
    b[j]=v
    return b

def legal_chess(s,p):
    return [[i,j] for i,j in pseudo(s,p) if not checked(chess_board(s,i,j,p),p)]

def chess_key(s):
    # En passant affects repetition only when there is a legal en-passant move.
    ep=s["ep"]
    if ep is not None and not any(j==ep and s["board"][i].lower()=="p" for i,j in legal_chess(s,s["turn"])):ep=None
    return "".join(s["board"])+"|"+s["castle"]+"|"+str(ep)+"|"+str(s["turn"])

def insufficient(b):
    pieces=[(i,v.lower()) for i,v in enumerate(b) if v!="." and v.lower()!="k"]
    if not pieces:return True
    if len(pieces)==1 and pieces[0][1] in "bn":return True
    return all(v=="b" for i,v in pieces) and len({(i//8+i%8)%2 for i,v in pieces})==1

def domino_opts(s,p):
    out=[]
    for i,(a,b) in enumerate(s["hands"][p]):
        if not s["chain"]:out.append([i,"R"])
        else:
            if s["chain"][0][0] in (a,b):out.append([i,"L"])
            if s["chain"][-1][1] in (a,b):out.append([i,"R"])
    return out

def can_card(s,card):return card[0] in (s["color"],"wild") or card[1]==s["discard"][-1][1]
def draw_card(s,p):
    if not s["pile"] and len(s["discard"])>1:
        s["pile"]=s["discard"][:-1];s["discard"]=s["discard"][-1:];random.shuffle(s["pile"])
    if s["pile"]:s["hands"][p].append(s["pile"].pop());return True
    return False

def trivia_advance(s,n,answer=None):
    p=s["turn"];q=QUESTIONS[s["order"][s["index"]]]
    timeout=answer is None;good=not timeout and answer==q[2]
    s["scores"][p]+=int(good)
    s["feedback"]={"player":p,"correct":good,"answer":q[1][q[2]],"timeout":timeout}
    s["index"]+=1;s["deadline"]=None
    if s["index"]==len(s["order"]):
        high=max(s["scores"]);w=[i for i,v in enumerate(s["scores"]) if v==high]
        end(s,w if len(w)<n else [],"¡Trivia terminada!")
    else:next_turn(s,n)

def expire_trivia(s,n,clock=None):
    clock=time.time() if clock is None else clock
    deadline=s.get("deadline")
    if not s["done"] and deadline is not None and clock>=deadline:
        trivia_advance(s,n)
        s["moves"]+=1
        return True
    return False

def trivia_meta(s):
    return dict(seconds=s.get("seconds",DEFAULT_TRIVIA_SECONDS),
                deadline=s.get("deadline"),server_now=time.time(),
                number=min(s["index"]+1,len(s["order"])),total=len(s["order"]),
                feedback=s["feedback"])

def move(game,s,p,a,n,clock=None):
    require(not s["done"],"La partida terminó.")
    require(s["turn"]==p,"Es el turno de otro jugador.")
    require(isinstance(a,dict),"Acción inválida.")
    s["message"]=""
    if game in ("tic","connect"):
        b=s["board"]
        if game=="tic":i=integer(a.get("cell"),0,8);w=h=k=3
        else:
            c=integer(a.get("col"),0,6);w,h,k=7,6,4
            i=next((r*7+c for r in range(5,-1,-1) if b[r*7+c]==-1),None)
            require(i is not None,"Columna llena.")
        require(b[i]==-1,"Casilla ocupada.")
        b[i]=p
        if line_win(b,w,h,p,k):end(s,[p],"¡Línea completada!")
        elif -1 not in b:end(s,[],"Empate.")
        else:next_turn(s,n)
    elif game=="othello":
        b=s["board"];i=integer(a.get("cell"),0,63);f=flips(b,i,p);require(f,"Debes rodear fichas.");b[i]=p
        for j in f:b[j]=p
        if any(flips(b,j,1-p) for j in range(64)):next_turn(s,n)
        elif any(flips(b,j,p) for j in range(64)):s["message"]="El rival no tiene jugadas: repites turno."
        else:
            score=[b.count(0),b.count(1)];end(s,[i for i,v in enumerate(score) if v==max(score)] if score[0]!=score[1] else [],f"Resultado {score[0]}–{score[1]}.")
    elif game=="checkers":
        i=integer(a.get("from"),0,63);j=integer(a.get("to"),0,63)
        require([i,j] in check_options(s,p))
        b=s["board"];v=b[i];b[i]=0;b[j]=v;capture=abs(j//8-i//8)==2
        if capture:b[(i+j)//2]=0
        crowned=abs(v)==1 and j//8==(0 if p==0 else 7)
        if crowned:b[j]=2*v
        s["quiet"]=0 if capture or crowned else s["quiet"]+1
        s["forced"]=j if capture and not crowned else None
        if s["forced"] is None or not check_options(s,p):
            s["forced"]=None;next_turn(s,n)
            if not check_options(s,s["turn"]):end(s,[p],"El rival no tiene movimientos.")
            elif s["quiet"]>=80:end(s,[],"Empate por falta de capturas.")
    elif game=="chess":
        i=integer(a.get("from"),0,63);j=integer(a.get("to"),0,63);promo=a.get("promotion","q")
        require(promo in ("q","r","b","n"),"Promoción inválida.")
        require([i,j] in legal_chess(s,p))
        b=s["board"];v=b[i];target=b[j];new=chess_board(s,i,j,p,promo)
        flags={0:"q",7:"k",56:"Q",63:"K"}
        remove=("KQ" if p==0 else "kq") if v.lower()=="k" else ""
        remove+=flags.get(i,"")+flags.get(j,"")
        s["castle"]="".join(x for x in s["castle"] if x not in remove)
        s["ep"]=(i+j)//2 if v.lower()=="p" and abs(i-j)==16 else None
        s["half"]=0 if v.lower()=="p" or target!="." else s["half"]+1
        s["board"]=new;next_turn(s,n)
        check=checked(new,s["turn"]);opts=legal_chess(s,s["turn"])
        if not opts:end(s,[p] if check else [],"¡Jaque mate!" if check else "Tablas por ahogado.")
        elif insufficient(new):end(s,[],"Tablas por material insuficiente.")
        else:
            key=chess_key(s);s["positions"][key]=s["positions"].get(key,0)+1
            if s["positions"][key]>=3 or s["half"]>=100:end(s,[],"Tablas por repetición o regla de 50 jugadas.")
            elif check:s["message"]="¡Jaque!"
    elif game=="naval":
        i=integer(a.get("cell"),0,63);require(i not in s["shots"][p],"Ya disparaste allí.")
        s["shots"][p].append(i);target=s["fleets"][1-p]
        hit=any(i in ship for ship in target)
        s["message"]="¡Impacto!" if hit else "Agua."
        if hit and any(i in sh and all(j in s["shots"][p] for j in sh) for sh in target):s["message"]="¡Barco hundido!"
        if all(j in s["shots"][p] for sh in target for j in sh):end(s,[p],"¡Flota rival hundida!")
        else:next_turn(s,n)
    elif game=="domino":
        h=s["hands"][p];opts=domino_opts(s,p);action=a.get("type")
        if action=="draw":
            require(not opts and s["pile"],"Solo puedes robar si no tienes jugadas.")
            h.append(s["pile"].pop());s["passes"]=0
        elif action=="pass":
            require(not opts and not s["pile"],"Todavía puedes jugar o robar.")
            s["passes"]+=1;next_turn(s,n)
            if s["passes"]>=n:
                points=[sum(sum(t) for t in hand) for hand in s["hands"]]
                win=[i for i,v in enumerate(points) if v==min(points)]
                end(s,win if len(win)<n else [],"Juego cerrado: gana quien conserve menos puntos.")
        else:
            i=integer(a.get("index"),0,len(h)-1);edge=a.get("edge","R");require([i,edge] in opts)
            t=h.pop(i);chain=s["chain"]
            if not chain:chain.append(t)
            elif edge=="L":chain.insert(0,t if t[1]==chain[0][0] else t[::-1])
            else:chain.append(t if t[0]==chain[-1][1] else t[::-1])
            s["passes"]=0
            if not h:end(s,[p],"¡Dominó!")
            else:next_turn(s,n)
    elif game=="trivia":
        clock=time.time() if clock is None else clock
        deadline=s.get("deadline")
        if a.get("type")=="ready":
            require(deadline is None,"La pregunta ya está en curso.")
            s["deadline"]=clock+s.get("seconds",DEFAULT_TRIVIA_SECONDS)
            return
        require(deadline is not None,"Pulsa Aceptar para revelar la pregunta.")
        require(clock<deadline,"Se acabó el tiempo.")
        i=integer(a.get("answer"),0,3)
        trivia_advance(s,n,i)
    elif game=="cards":
        h=s["hands"][p];action=a.get("type")
        if action=="draw":
            if not draw_card(s,p):
                s["empty_passes"]=s.get("empty_passes",0)+1
                if s["empty_passes"]>=n:
                    counts=[len(hand) for hand in s["hands"]];w=[i for i,v in enumerate(counts) if v==min(counts)]
                    end(s,w if len(w)<n else [],"Mazo agotado.")
            else:s["empty_passes"]=0
            next_turn(s,n,s["direction"])
        else:
            i=integer(a.get("index"),0,len(h)-1);card=h[i];require(can_card(s,card),"El color o símbolo debe coincidir.")
            if card[0]=="wild":require(a.get("color") in COLORS,"Selecciona el color.")
            s["empty_passes"]=0;h.pop(i);s["discard"].append(card)
            s["color"]=a.get("color") if card[0]=="wild" else card[0]
            if not h:end(s,[p],"¡Sin cartas!")
            else:
                if card[1]=="gira":s["direction"]*=-1
                next_turn(s,n,s["direction"])
                if card[1]=="salta" or (card[1]=="gira" and n==2):next_turn(s,n,s["direction"])
                if card[1]=="+2":
                    for _ in range(2):draw_card(s,s["turn"])
                    next_turn(s,n,s["direction"])
                if len(h)==1:s["message"]="¡Una carta restante!"
    else:raise ValueError("Juego desconocido.")
    s["moves"]+=1

def view(game,s,p,n):
    v={k:deepcopy(s[k]) for k in ("turn","done","winners","message","moves")}
    if game in ("tic","connect","othello","checkers","chess"):
        v["board"]=s["board"].copy()
        if game=="checkers":v["legal"]=check_options(s,p) if s["turn"]==p and not s["done"] else []
        if game=="chess":v["legal"]=legal_chess(s,p) if s["turn"]==p and not s["done"] else []
        if game=="othello":v["legal"]=[i for i in range(64) if flips(s["board"],i,p)] if s["turn"]==p and not s["done"] else []
    elif game=="naval":
        own=s["fleets"][p];other=s["fleets"][1-p];shot=s["shots"][p];incoming=s["shots"][1-p]
        v.update(own=[i for sh in own for i in sh],incoming=incoming,
                 shots={str(i):("hit" if any(i in sh for sh in other) else "miss") for i in shot},
                 remaining=[sum(not all(j in shots for j in sh) for sh in ships) for ships,shots in [(own,incoming),(other,shot)]])
    elif game=="domino":
        v.update(hand=s["hands"][p],counts=[len(h) for h in s["hands"]],pile=len(s["pile"]),chain=s["chain"],legal=domino_opts(s,p) if s["turn"]==p and not s["done"] else [])
    elif game=="trivia":
        v.update(trivia_meta(s))
        v.update(scores=s["scores"],question=QUESTIONS[s["order"][s["index"]]][:2] if not s["done"] and s["turn"]==p and s.get("deadline") is not None else None)
    elif game=="cards":
        v.update(hand=s["hands"][p],counts=[len(h) for h in s["hands"]],pile=len(s["pile"]),top=s["discard"][-1],color=s["color"],legal=[i for i,c in enumerate(s["hands"][p]) if can_card(s,c)] if s["turn"]==p and not s["done"] else [])
    return v
