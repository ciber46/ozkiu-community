import unittest,tempfile,os
from pathlib import Path
import games as g
import server as s

class Games(unittest.TestCase):
    def test_chess_perft(self):
        def perft(state,depth):
            if not depth:return 1
            from copy import deepcopy
            p=state["turn"];result=0
            for i,j in g.legal_chess(state,p):
                x=deepcopy(state);g.move("chess",x,p,{"from":i,"to":j},2)
                result+=perft(x,depth-1)
            return result
        state=g.initial("chess",2)
        self.assertEqual(perft(state,1),20)
        self.assertEqual(perft(state,2),400)
        # Fool's mate.
        for i,j in [(53,45),(12,28),(54,38),(3,39)]:
            g.move("chess",state,state["turn"],{"from":i,"to":j},2)
        self.assertTrue(state["done"]);self.assertEqual(state["winners"],[1])
    def test_chess_castle(self):
        x=g.initial("chess",2); x["board"]=list("r...k..r"+"."*48+"R...K..R")
        self.assertIn([60,62],g.legal_chess(x,0))
        g.move("chess",x,0,{"from":60,"to":62},2)
        self.assertEqual(x["board"][61:64],list("RK."))
    def test_en_passant(self):
        x=g.initial("chess",2)
        for i,j in [(52,36),(8,16),(36,28),(11,27),(28,19)]:
            g.move("chess",x,x["turn"],{"from":i,"to":j},2)
        self.assertEqual(x["board"][27],".");self.assertEqual(x["board"][19],"P")
    def test_checkers(self):
        x=g.initial("checkers",2);x["board"]=[0]*64
        x["board"][42]=1;x["board"][35]=-1;x["board"][21]=-1;x["board"][1]=-1
        self.assertEqual(g.check_options(x,0),[[42,28]])
        g.move("checkers",x,0,{"from":42,"to":28},2)
        self.assertEqual(x["turn"],0);self.assertEqual(g.check_options(x,0),[[28,14]])
        g.move("checkers",x,0,{"from":28,"to":14},2);self.assertEqual(x["turn"],1)
    def test_tic(self):
        x=g.initial("tic",2)
        for i in (0,3,1,4,2):g.move("tic",x,x["turn"],{"cell":i},2)
        self.assertEqual(x["winners"],[0])
    def test_connect(self):
        x=g.initial("connect",2)
        for i in (0,1,0,1,0,1,0):g.move("connect",x,x["turn"],{"col":i},2)
        self.assertEqual(x["winners"],[0])
    def test_othello(self):
        x=g.initial("othello",2)
        for _ in range(64):
            if x["done"]:break
            p=x["turn"];opts=g.view("othello",x,p,2)["legal"];self.assertTrue(opts)
            g.move("othello",x,p,{"cell":opts[0]},2)
        self.assertTrue(x["done"])
    def test_naval_privacy(self):
        x=g.initial("naval",2);v=g.view("naval",x,0,2)
        self.assertNotIn("fleets",v);self.assertEqual(len(set(v["own"])),14)
        targets=[i for sh in x["fleets"][1] for i in sh]
        for i,j in enumerate(targets):
            g.move("naval",x,0,{"cell":j},2)
            if not x["done"]:g.move("naval",x,1,{"cell":next(k for k in range(64) if k not in v["own"] and k not in x["shots"][1])},2)
        self.assertEqual(x["winners"],[0])
    def test_domino(self):
        x=g.initial("domino",4)
        self.assertNotIn("hands",g.view("domino",x,0,4))
        for _ in range(250):
            if x["done"]:break
            p=x["turn"];opts=g.domino_opts(x,p)
            a={"index":opts[0][0],"edge":opts[0][1]} if opts else {"type":"draw" if x["pile"] else "pass"}
            g.move("domino",x,p,a,4)
        self.assertTrue(x["done"])
    def test_trivia_six(self):
        x=g.initial("trivia",6); self.assertNotIn("order",g.view("trivia",x,0,6))
        for _ in range(30):
            p=x["turn"];g.move("trivia",x,p,{"type":"ready"},6);g.move("trivia",x,p,{"answer":g.QUESTIONS[x["order"][x["index"]]][2]},6)
        self.assertEqual(x["scores"],[5]*6);self.assertTrue(x["done"])
    def test_cards_six(self):
        for _ in range(12):
            x=g.initial("cards",6)
            self.assertEqual([len(h) for h in x["hands"]],[7]*6)
            self.assertNotIn("hands",g.view("cards",x,0,6))
            for _ in range(600):
                if x["done"]:break
                p=x["turn"];legal=g.view("cards",x,p,6)["legal"]
                a={"index":legal[0],"color":"coral"} if legal else {"type":"draw"}
                g.move("cards",x,p,a,6)
            self.assertTrue(x["done"])
    def test_room_6_users_and_privacy(self):
        with tempfile.TemporaryDirectory() as d:
            s.DB=Path(d)/"test.sqlite";s.setup()
            host=s.action("create",{"name":"P1","game":"cards","capacity":6},"")
            code=host["room"]["code"];tokens=[host["token"]]
            for i in range(2,7):
                j=s.action("join",{"code":code,"name":f"P{i}"},"");tokens.append(j["token"])
            with self.assertRaises(ValueError):s.action("join",{"code":code,"name":"P7"},"")
            with self.assertRaises(ValueError):s.action("state",{"code":code},"invalid")
            r=s.action("start",{"code":code,"rev":5},tokens[0])
            self.assertEqual(len(r["names"]),6)
            self.assertEqual(len(r["state"]["hand"]),7)
            self.assertNotIn("players",r)
            for t in tokens:
                r=s.action("state",{"code":code},t);self.assertEqual(len(r["state"]["hand"]),7)
            with self.assertRaises(ValueError):s.action("move",{"code":code,"rev":r["rev"],"action":{"type":"draw"}},tokens[1])
            with self.assertRaises(ValueError):s.action("move",{"code":code,"rev":0,"action":{"type":"draw"}},tokens[0])
            r=s.action("move",{"code":code,"rev":r["rev"],"action":{"type":"draw"}},tokens[0]);self.assertEqual(r["state"]["turn"],1)

if __name__=="__main__":unittest.main(verbosity=2)
