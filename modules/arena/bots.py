"""Lightweight local opponents. All actions are validated by the Arena engine."""
import random
from copy import deepcopy
from functools import lru_cache
import games as g

LEVELS=("easy","normal","hard")
MATERIAL={"p":100,"n":320,"b":330,"r":500,"q":900,"k":0}

def choose(items,score,level):
    if level=="easy" and random.random()<.65:return random.choice(items)
    ranked=[(score(x),random.random(),x) for x in items]
    return max(ranked,key=lambda v:(v[0],v[1]))[2]

@lru_cache(maxsize=30000)
def tic_value(b,p,turn,depth=0):
    lines=((0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6))
    if any(all(b[i]==p for i in line) for line in lines):return 10-depth
    if any(all(b[i]==1-p for i in line) for line in lines):return depth-10
    free=[i for i,v in enumerate(b) if v==-1]
    if not free:return 0
    values=[]
    for i in free:
        x=list(b);x[i]=turn;values.append(tic_value(tuple(x),p,1-turn,depth+1))
    return max(values) if turn==p else min(values)

def connect_position(b,c,p):
    i=next((r*7+c for r in range(5,-1,-1) if b[r*7+c]==-1),None)
    if i is None:return None
    x=b.copy();x[i]=p;return x

def connect_score(b,p):
    score=0
    for r in range(6):
        for c in range(7):
            for dr,dc in ((0,1),(1,0),(1,1),(1,-1)):
                if not(0<=r+3*dr<6 and 0<=c+3*dc<7):continue
                cells=[b[(r+k*dr)*7+c+k*dc] for k in range(4)]
                if 1-p not in cells:score+=(0,1,5,25,20000)[cells.count(p)]
                if p not in cells:score-=(0,1,7,40,20000)[cells.count(1-p)]
    return score+3*sum(1 if b[r*7+3]==p else -1 if b[r*7+3]==1-p else 0 for r in range(6))

def reversi_eval(b,p):
    if -1 not in b or not any(g.flips(b,i,p) or g.flips(b,i,1-p) for i in range(64)):
        return (b.count(p)-b.count(1-p))*1000
    value=b.count(p)-b.count(1-p)
    for i in range(64):
        if b[i]==-1:continue
        r,c=divmod(i,8);w=1
        if i in (0,7,56,63):w=35
        elif r in (0,7) or c in (0,7):w=7
        for corner,near in [(0,(1,8,9)),(7,(6,14,15)),(56,(48,49,57)),(63,(54,55,62))]:
            if i in near and b[corner]==-1:w=-10
        value+=w if b[i]==p else -w
    value+=5*(sum(bool(g.flips(b,i,p)) for i in range(64))-sum(bool(g.flips(b,i,1-p)) for i in range(64)))
    return value

def reversi_board(b,i,p):
    x=b.copy();x[i]=p
    for j in g.flips(b,i,p):x[j]=p
    return x

def chess_eval(b,p):
    score=0
    for i,v in enumerate(b):
        if v==".":continue
        r,c=divmod(i,8);kind=v.lower();side=g.side(v)
        center=7-abs(3.5-r)-abs(3.5-c)
        extra=0 if kind=="k" else center*(5 if kind in "nb" else 2)
        if kind=="p":extra+=((6-r) if side==0 else (r-1))*8
        score+=(MATERIAL[kind]+extra)*(1 if side==p else -1)
    return score

def visible_naval_score(s,p,i):
    # Use only already fired shots, never read the other player's unhit cells.
    shots=g.view("naval",s,p,2)["shots"]
    r,c=divmod(i,8);adjacent=0
    for dr,dc in ((1,0),(-1,0),(0,1),(0,-1)):
        rr,cc=r+dr,c+dc
        if 0<=rr<8 and 0<=cc<8 and shots.get(str(rr*8+cc))=="hit":adjacent+=1
    return adjacent*20+(r+c)%2

def action_for(game,s,p,n,level="normal"):
    if game=="tic":
        b=s["board"];opts=[i for i,v in enumerate(b) if v==-1]
        def score(i):
            x=b.copy();x[i]=p
            if level=="normal":
                # Prefer winning/blocking immediately; leave room for beginner mistakes.
                if g.line_win(x,3,3,p,3):return 100
                y=b.copy();y[i]=1-p
                return 90 if g.line_win(y,3,3,1-p,3) else (3 if i==4 else 2 if i%2==0 else 1)
            return tic_value(tuple(x),p,1-p,1)
        return {"cell":choose(opts,score,level)}
    if game=="connect":
        b=s["board"];opts=[c for c in range(7) if b[c]==-1]
        def score(c):
            x=connect_position(b,c,p)
            if g.line_win(x,7,6,p,4):return 1_000_000
            y=connect_position(b,c,1-p)
            if g.line_win(y,7,6,1-p,4):return 500_000
            val=connect_score(x,p)
            if level=="hard":
                replies=[connect_position(x,j,1-p) for j in range(7) if x[j]==-1]
                if replies:val=min(connect_score(z,p) for z in replies)
            return val
        return {"col":choose(opts,score,level)}
    if game=="othello":
        b=s["board"];opts=[i for i in range(64) if g.flips(b,i,p)]
        def score(i):
            x=reversi_board(b,i,p)
            val=reversi_eval(x,p)
            if level=="hard":
                replies=[reversi_board(x,j,1-p) for j in range(64) if g.flips(x,j,1-p)]
                if replies:val=min(reversi_eval(z,p) for z in replies)
            return val
        return {"cell":choose(opts,score,level)}
    if game=="checkers":
        opts=g.check_options(s,p)
        def score(m):
            i,j=m;x=deepcopy(s);g.move(game,x,p,{"from":i,"to":j},n)
            if x["done"]:return 1000 if p in x["winners"] else -1000
            sign=1 if p==0 else -1
            score=sum((3 if abs(v)==2 else 1)*(1 if v*sign>0 else -1) for v in x["board"] if v)*10
            if level=="hard" and x["turn"]!=p:
                score-=max((10 if abs(a//8-b//8)==2 else 0 for a,b in g.check_options(x,1-p)),default=0)
            return score+(4 if j%8 in (0,7) else 0)+random.random()
        i,j=choose(opts,score,level);return {"from":i,"to":j}
    if game=="chess":
        opts=g.legal_chess(s,p)
        def score(m):
            i,j=m
            if level=="easy":
                return chess_eval(g.chess_board(s,i,j,p),p)
            x=deepcopy(s);g.move(game,x,p,{"from":i,"to":j,"promotion":"q"},n)
            if x["done"]:return 100000 if p in x["winners"] else 0 if not x["winners"] else -100000
            result=chess_eval(x["board"],p)
            replies=g.legal_chess(x,1-p)
            if level=="hard" and replies:
                result=min(chess_eval(g.chess_board(x,a,b,1-p),p) for a,b in replies)
            elif replies:
                # Cheap material safety check for normal difficulty.
                result-=max((MATERIAL.get(x["board"][b].lower(),0) for a,b in replies if x["board"][b]!="."),default=0)*.75
            return result
        i,j=choose(opts,score,level);return {"from":i,"to":j,"promotion":"q"}
    if game=="naval":
        opts=[i for i in range(64) if i not in s["shots"][p]]
        return {"cell":choose(opts,lambda i:visible_naval_score(s,p,i),level)}
    if game=="domino":
        opts=g.domino_opts(s,p)
        if not opts:return {"type":"draw" if s["pile"] else "pass"}
        i,edge=choose(opts,lambda m:sum(s["hands"][p][m[0]])+(2 if len(set(s["hands"][p][m[0]]))==1 else 0),level)
        return {"index":i,"edge":edge}
    if game=="cards":
        hand=s["hands"][p];opts=[i for i,c in enumerate(hand) if g.can_card(s,c)]
        if not opts:return {"type":"draw"}
        def score(i):
            color,v=hand[i]
            return (15 if v in ("+2","salta") else 8 if v=="gira" else -4 if color=="wild" else 2)+sum(c[0]==color for c in hand)
        i=choose(opts,score,level)
        color=max(g.COLORS,key=lambda c:sum(x[0]==c for x in hand)+random.random()*.1)
        return {"index":i,"color":color}
    if game=="trivia":
        if s.get("deadline") is None:return {"type":"ready"}
        correct=g.QUESTIONS[s["order"][s["index"]]][2]
        probability={"easy":.35,"normal":.60,"hard":.85}[level]
        return {"answer":correct if random.random()<probability else random.choice([i for i in range(4) if i!=correct])}
    raise ValueError("Juego sin rival automático.")

def describe(game,s,p,action,nm):
    if game=="cards":
        return nm+(" robó una carta." if action.get("type")=="draw" else " jugó una carta.")
    if game=="domino":
        return nm+(" robó una ficha." if action.get("type")=="draw" else " pasó." if action.get("type")=="pass" else " colocó una ficha.")
    if game=="trivia":
        return nm+(" acertó." if s["feedback"]["correct"] else " falló.")
    if game=="naval":return nm+" disparó. "+s["message"]
    if game=="chess":
        def coord(i):return "abcdefgh"[i%8]+str(8-i//8)
        return nm+" jugó "+coord(action["from"])+" → "+coord(action["to"])+"."
    return nm+" realizó una jugada."
