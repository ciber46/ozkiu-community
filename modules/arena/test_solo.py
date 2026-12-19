"""Automatic opponents for all games; server validates every action."""
import tempfile,unittest,random,time
from pathlib import Path
from unittest.mock import patch
import server as s
import games as g
import bots

class Solo(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        s.DB=Path(self.tmp.name)/"arena.db";s.setup()
        random.seed(64)
    def create(self,game,count=2,level="normal"):
        j=s.action("create_solo",{"game":game,"name":"Jugador","capacity":count,"difficulty":level},"")
        self.assertEqual(j["room"]["status"],"playing");self.assertEqual(j["room"]["mode"],"solo")
        self.assertEqual(j["room"]["you"],0);self.assertEqual(len(j["room"]["names"]),count)
        self.assertNotIn("tokens",j)
        return j["room"],j["token"]
    def raw(self,r):
        with s.connection() as db:return s.get(db,r["code"])
    def act(self,r,t):
        if r["status"]=="finished":return r
        if r["state"]["turn"]!=0:return s.action("state",{"code":r["code"]},t)
        raw=self.raw(r)
        a=bots.action_for(r["game"],raw["state"],0,len(r["names"]),"easy")
        return s.action("move",{"code":r["code"],"rev":r["rev"],"action":a},t)
    def test_all_games(self):
        for game in g.GAMES:
            with self.subTest(game=game):
                r,t=self.create(game,g.GAMES[game][2])
                for _ in range(8):
                    if r["status"]=="finished":break
                    r=self.act(r,t)
                    self.assertIn(r["status"],("playing","finished"))
                    self.assertTrue(r["state"]["turn"]==0 or r["status"]=="finished")
                self.assertNotIn("players",r)
                self.assertNotIn("hands",r["state"])
                self.assertNotIn("fleets",r["state"])
    def test_reversi_full(self):
        r,t=self.create("othello",2,"hard")
        for _ in range(70):
            if r["status"]=="finished":break
            r=self.act(r,t)
        self.assertEqual(r["status"],"finished");self.assertEqual(len(r["history"]),1)
        r=s.action("rematch",{"code":r["code"],"rev":r["rev"]},t)
        self.assertEqual(r["status"],"playing");self.assertEqual(r["round"],2)
    def test_cards_six_full(self):
        for capacity in (2,6):
            r,t=self.create("cards",capacity,"normal")
            self.assertEqual(r["state"]["counts"],[7]*capacity)
            for _ in range(600):
                if r["status"]=="finished":break
                r=self.act(r,t)
                self.assertNotIn("hands",r["state"])
            self.assertEqual(r["status"],"finished")
    def test_bot_tokens_and_validation(self):
        r,t=self.create("checkers")
        with self.assertRaises(ValueError):
            s.action("join",{"code":r["code"],"name":"Otro"},"")
        with self.assertRaises(ValueError):
            s.action("create_solo",{"game":"cards","name":"A","capacity":7},"")
        with self.assertRaises(ValueError):
            s.action("create_solo",{"game":"cards","name":"A","capacity":3,"difficulty":"invalid"},"")
    def test_trivia_human_timer_and_bot_round(self):
        r,t=self.create("trivia",6,"normal")
        with patch("time.time",return_value=1000):
            r=s.action("move",{"code":r["code"],"rev":r["rev"],"action":{"type":"ready"}},t)
        self.assertEqual(r["state"]["deadline"],1030)
        self.assertEqual(r["state"]["turn"],0)
        with patch("time.time",return_value=1030):
            r=s.action("state",{"code":r["code"]},t)
        self.assertEqual(r["state"]["turn"],0)
        self.assertEqual(r["state"]["number"],7)
        self.assertTrue(r["human_feedback"]["timeout"])
        self.assertEqual(r["state"]["scores"][0],0)
        self.assertEqual(len(r["bot_log"]),5)
        self.assertIsNone(r["state"]["question"])
    def test_naval_bot_only_uses_visible_shots(self):
        x=g.initial("naval",2)
        # Two unrelated human fleets; the bot has not fired, so no visible difference.
        second=g.initial("naval",2)
        second["fleets"][1]=x["fleets"][1]
        random.seed(10);a=bots.action_for("naval",x,1,2,"hard")
        random.seed(10);b=bots.action_for("naval",second,1,2,"hard")
        self.assertEqual(a,b)
    def test_solo_rematch_and_resign(self):
        r,t=self.create("cards",6)
        r=s.action("resign",{"code":r["code"],"rev":r["rev"]},t)
        self.assertEqual(r["status"],"finished")
        r=s.action("rematch",{"code":r["code"],"rev":r["rev"]},t)
        self.assertEqual(r["round"],2);self.assertEqual(r["status"],"playing")
        self.assertEqual(r["state"]["turn"],0)
if __name__=="__main__":unittest.main(verbosity=2)
