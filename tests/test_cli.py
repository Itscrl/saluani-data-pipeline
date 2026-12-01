import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class CLI(unittest.TestCase):
    def test_demo_replay_and_invalid_batch_exit_code(self):
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / 'state'
            command = [sys.executable, '-m', 'saluani_pipeline']
            first = subprocess.run([*command, 'demo', '--state', str(state)], capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(first.stdout)['inserted_rows'], 10)
            again = subprocess.run([*command, 'demo', '--state', str(state)], capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(again.stdout)['inserted_rows'], 0)
            source = Path(directory) / 'bad.jsonl'
            source.write_text('{}\n', encoding='utf-8')
            failed = subprocess.run([*command, 'run', str(source), '--state', str(state)], capture_output=True, text=True)
            self.assertEqual(failed.returncode, 1)
            self.assertEqual(json.loads(failed.stdout)['status'], 'rejected')
