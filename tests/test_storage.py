import tempfile
import unittest
from pathlib import Path
from saluani_pipeline.storage import parse_batch, preserve_raw


class Storage(unittest.TestCase):
    def test_raw_hash_replay_preserves_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'source.jsonl'
            source.write_bytes(b'{"event_id":"test"}\n')
            content, digest = preserve_raw(source, Path(directory) / 'state')
            self.assertEqual(preserve_raw(source, Path(directory) / 'state'), (content, digest))
            self.assertEqual((Path(directory) / 'state/raw' / (digest+'.jsonl')).read_bytes(), content)

    def test_bad_rows_have_one_based_references(self):
        rows, errors = parse_batch(b'{}\nnot json\n\n')
        self.assertEqual(rows, [(1, {})])
        self.assertEqual([e['row'] for e in errors], [2, 3])
        self.assertTrue(parse_batch(b'')[1])
