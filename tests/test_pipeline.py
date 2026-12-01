import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import duckdb
from saluani_pipeline.fixtures import events, write_fixture
from saluani_pipeline.pipeline import BatchRejected, backfill, run


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.state = self.root / 'state'
        self.source = write_fixture(self.root / 'fixture.jsonl')

    def tearDown(self):
        self.temp.cleanup()

    def query(self, sql):
        with duckdb.connect(str(self.state / 'warehouse.duckdb'), read_only=True) as connection:
            return connection.execute(sql).fetchall()

    def batch(self, rows):
        path = self.root / 'next.jsonl'
        path.write_text(''.join(json.dumps(row)+'\n' for row in rows), encoding='utf-8')
        return path

    def test_exact_replay_is_idempotent_and_exports_are_readable(self):
        first = run(self.source, self.state)
        before = self.query('SELECT * FROM daily_stock ORDER BY ALL')
        again = run(self.source, self.state)
        self.assertEqual((first['inserted_rows'], again['inserted_rows'], again['duplicate_rows']), (10, 0, 10))
        self.assertEqual(before, self.query('SELECT * FROM daily_stock ORDER BY ALL'))
        with duckdb.connect() as connection:
            self.assertEqual(connection.read_parquet(str(Path(first['export_directory']) / 'fct_stock_movement.parquet')).count('*').fetchall()[0][0], 10)

    def test_duplicate_in_other_batch_does_not_change_stock(self):
        run(self.source, self.state)
        result = run(self.batch([{**events()[0], 'source_batch_id': 'second'}]), self.state)
        self.assertEqual((result['inserted_rows'], result['duplicate_rows']), (0, 1))

    def test_conflicting_duplicate_rolls_back_new_rows(self):
        run(self.source, self.state)
        rows = [{**events()[0], 'event_id': 'new', 'source_batch_id': 'second'},
                {**events()[1], 'quantity': '99', 'source_batch_id': 'second'}]
        with self.assertRaises(BatchRejected):
            run(self.batch(rows), self.state)
        self.assertEqual(self.query('SELECT count(*) FROM raw_events'), [(10,)])
        self.assertEqual(self.query('SELECT count(*) FROM loaded_batches'), [(1,)])

    def test_changed_batch_bytes_are_rejected(self):
        run(self.source, self.state)
        with self.assertRaises(BatchRejected):
            run(self.batch([{**events()[0], 'quantity': '101'}]), self.state)

    def test_invalid_batch_is_quarantined_without_partial_rows(self):
        with self.assertRaises(BatchRejected) as captured:
            run(self.batch([events()[0], {**events()[1], 'unit_code': 'crate'}]), self.state)
        report = captured.exception.report
        self.assertEqual(report['inserted_rows'], 0)
        self.assertEqual(self.query('SELECT count(*) FROM raw_events'), [(0,)])
        quarantine = json.loads((self.state / 'quarantine' / (report['run_id']+'.json')).read_text())
        self.assertEqual(quarantine['errors'][0]['row'], 2)
        self.assertEqual(len(list((self.state / 'raw').glob('*.jsonl'))), 1)

    def test_failed_transform_rolls_back_entire_batch(self):
        with patch('saluani_pipeline.pipeline.dimensions', side_effect=RuntimeError('simulated transform failure')):
            with self.assertRaises(RuntimeError):
                run(self.source, self.state)
        self.assertEqual(self.query('SELECT count(*) FROM raw_events'), [(0,)])
        self.assertEqual(run(self.source, self.state)['inserted_rows'], 10)

    def test_late_event_updates_affected_and_downstream_dates(self):
        run(self.source, self.state)
        before = self.query("SELECT * FROM daily_stock WHERE stock_date='2026-11-01' ORDER BY ALL")
        late = {**events()[3], 'event_id': 'L001', 'quantity': '10', 'received_at': '2026-11-05T10:00:00+08:00', 'source_batch_id': 'late'}
        result = run(self.batch([late]), self.state)
        self.assertEqual(result['rebuild_from'], '2026-11-02')
        self.assertEqual(before, self.query("SELECT * FROM daily_stock WHERE stock_date='2026-11-01' ORDER BY ALL"))
        self.assertEqual(self.query("SELECT closing_quantity FROM daily_stock WHERE product_id='P001' ORDER BY stock_date"), [(70,), (40,), (38,)])
        snapshot = self.query('SELECT * FROM daily_stock ORDER BY ALL')
        backfill(self.state, '2026-11-02', '2026-11-03')
        self.assertEqual(snapshot, self.query('SELECT * FROM daily_stock ORDER BY ALL'))

    def test_corrections_use_new_adjustments_and_negative_stock_is_an_alert(self):
        run(self.source, self.state)
        adjustment = {**events()[5], 'event_id': 'C001', 'quantity': '-100', 'source_batch_id': 'correction'}
        run(self.batch([adjustment]), self.state)
        self.assertEqual(self.query("SELECT closing_quantity,negative_stock,simulated_restock FROM daily_stock WHERE product_id='P001' ORDER BY stock_date DESC LIMIT 1"), [(-52, True, True)])
