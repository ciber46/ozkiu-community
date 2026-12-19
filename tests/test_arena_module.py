"""Run the standalone Arena suites as part of the repository's normal checks."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest

ARENA = Path(__file__).resolve().parents[1] / "modules" / "arena"


class ArenaModule(unittest.TestCase):
    def test_arena_suites(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, ARENA_DB=str(Path(tmp) / "arena.sqlite3"),
                       PYTHONDONTWRITEBYTECODE="1")
            for suite in ("test_arena.py", "test_shared.py", "test_trivia.py",
                          "test_solo.py", "test_http.py"):
                with self.subTest(suite=suite):
                    result = subprocess.run([sys.executable, suite], cwd=ARENA,
                                            env=env, capture_output=True, text=True,
                                            timeout=90)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
