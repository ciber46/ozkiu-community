"""Timed trivia: acceptance, no hidden prompt leakage, server deadline, timeout."""
import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import server as s
import games as g

class TimedTrivia(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        s.DB=Path(self.temp.name)/"arena.db";s.setup()
        self.clock=1_000_000.
        self.patcher=patch("time.time",side_effect=lambda:self.clock)
        self.patcher.start();self.addCleanup(self.patcher.stop)
    def create_shared(self,n=2,seconds=30):
        j=s.action("create_local",{"game":"trivia","names":[f"J{i+1}" for i in range(n)],"trivia_seconds":seconds},"")
        return j["summary"],j["tokens"]
    def create_network(self,seconds=15):
        j=s.action("create",{"game":"trivia","name":"J1","capacity":2,"trivia_seconds":seconds},"")
        code=j["room"]["code"];k=s.action("join",{"code":code,"name":"J2"},"")
        r=s.action("start",{"code":code,"rev":k["room"]["rev"]},j["token"])
        return r,[j["token"],k["token"]]
    def call(self,endpoint,r,t,**kw):
        return s.action(endpoint,{"code":r["code"],"rev":r["rev"],**kw},t)
    def test_wait_and_accept(self):
        r,t=self.create_network()
        self.assertIsNone(r["state"]["question"]);self.assertIsNone(r["state"]["deadline"])
        self.clock+=300
        r=self.call("state",r,t[0]);self.assertIsNone(r["state"]["deadline"])
        with self.assertRaises(ValueError):self.call("move",r,t[0],action={"answer":0})
        with self.assertRaises(ValueError):self.call("move",r,t[1],action={"type":"ready"})
        r=self.call("move",r,t[0],action={"type":"ready"})
        self.assertEqual(r["state"]["deadline"],self.clock+15)
        self.assertEqual(len(r["state"]["question"]),2)
        spectator=self.call("state",r,t[1]);self.assertIsNone(spectator["state"]["question"])
        self.assertEqual(spectator["state"]["deadline"],r["state"]["deadline"])
        with self.assertRaises(ValueError):self.call("move",r,t[0],action={"type":"ready"})
    def test_timeout_rejects_late_answer(self):
        r,t=self.create_network()
        r=self.call("move",r,t[0],action={"type":"ready"});self.clock+=15
        r=self.call("move",r,t[0],action={"answer":0})
        self.assertEqual(r["state"]["turn"],1);self.assertEqual(r["state"]["scores"],[0,0])
        self.assertTrue(r["state"]["feedback"]["timeout"]);self.assertIsNone(r["state"]["deadline"])
        self.assertEqual(r["state"]["number"],2)
        self.clock+=100
        unchanged=self.call("state",r,t[1]);self.assertEqual(unchanged["rev"],r["rev"])
        self.assertIsNone(unchanged["state"]["deadline"])
    def test_shared_privacy_and_resume(self):
        r,t=self.create_shared(6,45)
        self.assertIsNone(r["deadline"]);self.assertNotIn("question",r)
        r=self.call("move",r,t[0],action={"type":"ready"})
        deadline=r["state"]["deadline"];self.clock+=6
        summary=self.call("local_status",r,t[0])
        self.assertEqual(summary["deadline"],deadline);self.assertNotIn("question",summary)
        self.assertAlmostEqual(summary["deadline"]-summary["server_now"],39)
        s.setup();self.assertEqual(self.call("state",r,t[0])["state"]["deadline"],deadline)
        self.clock+=40
        summary=self.call("local_status",r,t[0]);self.assertEqual(summary["turn"],1)
        self.assertTrue(summary["feedback"]["timeout"]);self.assertIsNone(summary["deadline"])
        fresh=self.call("move",summary,t[1],action={"type":"ready"})
        self.assertEqual(fresh["state"]["deadline"],self.clock+45)
    def test_correct_before_deadline(self):
        r,t=self.create_shared()
        r=self.call("move",r,t[0],action={"type":"ready"})
        with s.connection() as db:raw=s.get(db,r["code"])
        correct=g.QUESTIONS[raw["state"]["order"][0]][2]
        self.clock+=29.9
        summary=self.call("move",r,t[0],action={"answer":correct})["handoff"]
        self.assertEqual(summary["trivia_scores"],[1,0])
        self.assertEqual(summary["turn"],1);self.assertIsNone(summary["deadline"])
        self.assertNotIn("question",summary)
    def test_timeout_finishes_round_and_rematch(self):
        r,t=self.create_shared()
        for _ in range(10):
            active=self.call("move",r,t[r["turn"]],action={"type":"ready"})
            self.clock+=30
            r=self.call("local_status",active,t[0])
        self.assertEqual(r["status"],"finished");self.assertEqual(len(r["history"]),1)
        self.assertEqual(r["trivia_scores"],[0,0])
        r=self.call("local_rematch",r,t[0])["handoff"]
        self.assertEqual(r["round"],2);self.assertEqual(r["seconds"],30)
        self.assertIsNone(r["deadline"])
    def test_duration_validation(self):
        with self.assertRaises(ValueError):self.create_shared(seconds=0)
        with self.assertRaises(ValueError):self.create_shared(seconds=31)
if __name__=="__main__":unittest.main(verbosity=2)
