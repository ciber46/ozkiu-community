"""Shared-device API regression: all games, hidden views, turns, rematch."""
import tempfile,unittest
from pathlib import Path
import server as s
import games as g

class Shared(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        s.DB=Path(self.temp.name)/"arena.db";s.setup()
    def make(self,game,n=2):
        return s.action("create_local",{"game":game,"names":[f"P{i+1}" for i in range(n)]},"")
    def test_every_game(self):
        for game in g.GAMES:
            with self.subTest(game=game):
                j=self.make(game,g.GAMES[game][2]);r=j["summary"]
                self.assertEqual(len(j["tokens"]),g.GAMES[game][2])
                self.assertEqual(r["status"],"playing")
                self.assertNotIn("state",r)
                self.assertNotIn("players",r)
                with self.assertRaises(ValueError):
                    s.action("state",{"code":r["code"]},j["tokens"][1])
                with self.assertRaises(ValueError):
                    s.action("join",{"code":r["code"],"name":"Extra"},"")
                state=s.action("state",{"code":r["code"]},j["tokens"][0])
                self.assertEqual(state["you"],0)
    def test_chess_handoff_rotate(self):
        j=self.make("chess");r=j["summary"];code=r["code"];ts=j["tokens"]
        a=s.action("state",{"code":code},ts[0]);self.assertIn([52,36],a["state"]["legal"])
        x=s.action("move",{"code":code,"rev":r["rev"],"action":{"from":52,"to":36}},ts[0])
        self.assertNotIn("state",x["handoff"]);self.assertEqual(x["handoff"]["turn"],1)
        b=s.action("state",{"code":code},ts[1]);self.assertEqual(b["state"]["board"][36],"P")
        self.assertEqual(b["you"],1);self.assertIn([12,28],b["state"]["legal"])
        with self.assertRaises(ValueError):s.action("state",{"code":code},ts[0])
        x=s.action("move",{"code":code,"rev":b["rev"],"action":{"from":12,"to":28}},ts[1])
        self.assertEqual(x["handoff"]["turn"],0)
    def test_private_handoff_six(self):
        j=self.make("cards",6);ts=j["tokens"];r=j["summary"];code=r["code"]
        for key in ("hands","hand","board","state","fleets","question"):self.assertNotIn(key,r)
        for i in range(6):
            v=s.action("state",{"code":code},ts[i])
            self.assertEqual(len(v["state"]["hand"]),7)
            x=s.action("move",{"code":code,"rev":v["rev"],"action":{"type":"draw"}},ts[i])
            r=x["handoff"];self.assertEqual(r["turn"],(i+1)%6)
            for key in ("hands","hand","board","state","fleets","question"):self.assertNotIn(key,r)
        self.assertEqual(s.action("local_status",{"code":code},ts[0])["turn"],0)
        self.assertEqual(len(s.action("state",{"code":code},ts[0])["state"]["hand"]),8)
    def test_resume_and_rematch(self):
        j=self.make("tic");r=j["summary"];ts=j["tokens"];code=r["code"]
        for cell in (0,3,1,4,2):
            x=s.action("move",{"code":code,"rev":r["rev"],"action":{"cell":cell}},ts[r["turn"]]);r=x["handoff"]
        self.assertEqual(r["status"],"finished");self.assertEqual(r["scores"],[1,0])
        # DB persists across setup/restart and shared status never shows a board.
        s.setup();r=s.action("local_status",{"code":code},ts[0]);self.assertEqual(r["scores"],[1,0])
        x=s.action("local_rematch",{"code":code,"rev":r["rev"]},ts[0]);r=x["handoff"]
        self.assertEqual(r["round"],2);self.assertEqual(r["turn"],1)
        self.assertEqual(s.action("state",{"code":code},ts[1])["state"]["board"],[-1]*9)
    def test_names_validation(self):
        with self.assertRaises(ValueError):s.action("create_local",{"game":"chess","names":["x","X"]},"")
        with self.assertRaises(ValueError):s.action("create_local",{"game":"chess","names":["x","y","z"]},"")
if __name__=="__main__":unittest.main(verbosity=2)
