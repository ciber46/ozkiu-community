"""Integration test: independent clients, real HTTP service, persistence."""
import os,tempfile,subprocess,time,urllib.request,urllib.error,json
from pathlib import Path

def run():
    with tempfile.TemporaryDirectory() as d:
        env=os.environ|{"ARENA_DB":d+"/arena.db","ARENA_PORT":"18096","PYTHONDONTWRITEBYTECODE":"1"}
        p=subprocess.Popen(["python3","server.py"],cwd=Path(__file__).parent,env=env)
        base="http://127.0.0.1:18096/arena/"
        def req(path,data=None,token=None):
            h={"Content-Type":"application/json"}
            if token:h["Authorization"]="Bearer "+token
            with urllib.request.urlopen(urllib.request.Request(base+path,data=json.dumps(data).encode() if data is not None else None,headers=h),timeout=3) as r:
                return r.read()
        def call(endpoint,data,token=None):return json.loads(req("api/"+endpoint,data,token))
        try:
            for _ in range(50):
                try:req("health");break
                except OSError:time.sleep(.1)
            assert b"OZKIU Arena" in req("")
            assert b"setInterval" in req("app.js")
            assert b".board" in req("style.css")
            a=call("create",{"name":"A","game":"cards","capacity":6})
            code=a["room"]["code"];tokens=[a["token"]]
            for i in range(5):tokens.append(call("join",{"code":code,"name":f"Jugador {i+2}"})["token"])
            r=call("start",{"code":code,"rev":5},tokens[0])
            assert len(r["names"])==6
            for i,t in enumerate(tokens):
                q=call("state",{"code":code},t);assert q["you"]==i and len(q["state"]["hand"])==7
                assert "hands" not in q["state"] and "players" not in q
            try:call("move",{"code":code,"rev":r["rev"],"action":{"type":"draw"}},tokens[5]);raise AssertionError("wrong turn accepted")
            except urllib.error.HTTPError as x:assert x.code==400
            r=call("move",{"code":code,"rev":r["rev"],"action":{"type":"draw"}},tokens[0])
            assert len(r["state"]["hand"])==8 and r["state"]["turn"]==1
            for t in tokens:assert call("state",{"code":code},t)["state"]["turn"]==1
            p.terminate();p.wait()
            p=subprocess.Popen(["python3","server.py"],cwd=Path(__file__).parent,env=env)
            for _ in range(50):
                try:req("health");break
                except OSError:time.sleep(.1)
            assert call("state",{"code":code},tokens[1])["state"]["turn"]==1
            # New 2-player match: turn, win, history and mutual rematch.
            a=call("create",{"name":"A","game":"tic","capacity":2})
            code=a["room"]["code"];b=call("join",{"name":"B","code":code})
            keys=[a["token"],b["token"]]
            r=call("start",{"code":code,"rev":1},keys[0])
            for i in (0,3,1,4,2):
                r=call("move",{"code":code,"rev":r["rev"],"action":{"cell":i}},keys[r["state"]["turn"]])
            assert r["status"]=="finished" and r["scores"]==[1,0]
            for t in keys:r=call("rematch",{"code":code,"rev":r["rev"]},t)
            assert r["status"]=="playing" and r["round"]==2 and len(r["history"])==1
            print("HTTP OK: 6 clientes independientes, privacidad, turnos, reinicio, historial y revancha.")
        finally:p.terminate();p.wait()
if __name__=="__main__":run()
