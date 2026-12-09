# Copyright (C) 2026 Jesus Nava
# SPDX-License-Identifier: AGPL-3.0-only

import io
import json
import shutil
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from core.brain import Brain, local_endpoint
from core.memory import Memory
from tools.bootstrap import initialize

ROOT = Path(__file__).resolve().parents[1]

class CommunityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copytree(ROOT / 'config', self.root / 'config', ignore=shutil.ignore_patterns('settings.json', 'personality.txt'))
        initialize(self.root)

    def test_bootstrap_does_not_overwrite(self):
        p = self.root / 'config/settings.json'
        self.assertEqual(stat.S_IMODE(p.stat().st_mode), 0o600)
        p.write_text('custom')
        initialize(self.root)
        self.assertEqual(p.read_text(), 'custom')

    def test_memory_persistence_and_permissions(self):
        path = self.root / 'memory/test.db'
        m = Memory(path)
        m.remember('a', 'test')
        self.assertEqual(Memory(path).recall('a'), ['test'])
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def test_memory_isolation_duplicates_and_delete(self):
        m = Memory(self.root / 'memory/test.db')
        m.remember('a', 'one')
        m.remember('a', 'one')
        m.remember('b', 'two')
        self.assertEqual(m.recall('a'), ['one'])
        self.assertTrue(m.forget('a', 'one'))
        self.assertFalse(m.forget('a', 'one'))
        self.assertEqual(m.recall('a'), [])
        self.assertEqual(m.recall('b'), ['two'])

    def test_spanish_commands_do_not_call_model(self):
        b = Brain(self.root)
        b.opener = Mock()
        b.ask('recuerda que ajedrez')
        self.assertEqual(b.ask('que recuerdas'), 'ajedrez')
        b.ask('olvida que ajedrez')
        self.assertIn('Sin recuerdos', b.ask('que recuerdas'))
        b.opener.open.assert_not_called()

    def test_english_commands(self):
        b = Brain(self.root)
        b.ask('remember apples')
        self.assertEqual(b.ask('show memory'), 'apples')
        self.assertIn('deleted', b.ask('forget apples'))

    def test_model_payload_and_history(self):
        b = Brain(self.root)
        b.ask('remember apples')
        b.opener = Mock()
        b.opener.open.side_effect = lambda *args, **kwargs: io.BytesIO(b'{"message":{"content":"hello"}}')
        self.assertEqual(b.ask('hi'), 'hello')
        req = b.opener.open.call_args.args[0]
        payload = json.loads(req.data)
        self.assertEqual(payload['model'], 'qwen3:0.6b')
        self.assertIn('apples', payload['messages'][0]['content'])
        self.assertEqual(payload['messages'][-1]['content'], 'hi')
        for _ in range(4):
            b.ask('hi')
        self.assertEqual(len(b.history), 6)

    def test_endpoint_policy(self):
        self.assertEqual(local_endpoint('http://127.0.0.1:11434/'), 'http://127.0.0.1:11434/api/chat')
        self.assertEqual(local_endpoint('http://[::1]:11434'), 'http://[::1]:11434/api/chat')
        for url in ['https://127.0.0.1:11434', 'http://example.com', 'http://127.0.0.1@example.com', 'http://user@127.0.0.1', 'http://127.0.0.1/test', 'http://127.0.0.1?x=1']:
            with self.subTest(url=url), self.assertRaises(ValueError):
                local_endpoint(url)

    def test_empty_prompt(self):
        b = Brain(self.root)
        b.opener = Mock()
        self.assertIn('Escribe', b.ask(' '))
        b.opener.open.assert_not_called()

if __name__ == '__main__':
    unittest.main()
