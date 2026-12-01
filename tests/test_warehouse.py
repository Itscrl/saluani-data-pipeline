import json
import unittest
from decimal import Decimal
import duckdb
from saluani_pipeline.contract import fingerprint, normalize
from saluani_pipeline.fixtures import events
from saluani_pipeline.warehouse import initialize, stage, dimensions
from saluani_pipeline.marts import rebuild_daily
from saluani_pipeline.quality import check_quality


class Warehouse(unittest.TestCase):
    def setUp(self):
        self.connection = duckdb.connect()
        initialize(self.connection)
        for row in events():
            event = normalize(row)
            self.connection.execute('INSERT INTO raw_events VALUES (?,?,?)', [event['event_id'], fingerprint(event), json.dumps(event)])

    def tearDown(self):
        self.connection.close()

    def test_typed_staging_preserves_event_grain_and_reporting_date(self):
        stage(self.connection)
        value, day = self.connection.execute("SELECT quantity,movement_date FROM stg_movements WHERE event_id='E001'").fetchone()
        self.assertEqual(value, Decimal('100.000'))
        self.assertEqual(str(day), '2026-11-01')
        self.assertEqual(self.connection.execute('SELECT count(*) FROM stg_movements').fetchone()[0], 10)

    def test_fact_signs_and_dimension_relationships(self):
        stage(self.connection)
        dimensions(self.connection)
        self.assertEqual(self.connection.execute("SELECT signed_quantity FROM fct_stock_movement WHERE event_id='E002'").fetchone()[0], -30)
        self.assertEqual(self.connection.execute('SELECT count(*) FROM fct_stock_movement').fetchone()[0], 10)

    def test_daily_balances_match_hand_calculations_per_unit(self):
        stage(self.connection)
        dimensions(self.connection)
        rebuild_daily(self.connection)
        actual = self.connection.execute('SELECT product_id,closing_quantity FROM daily_stock ORDER BY product_id,stock_date').fetchall()
        self.assertEqual(actual, [('P001', 70), ('P001', 50), ('P001', 48), ('P002', 8), ('P002', 5), ('P002', 10)])
        self.assertEqual(check_quality(self.connection)['fact_rows'], 10)

    def test_quality_gate_detects_damaged_balance(self):
        stage(self.connection)
        dimensions(self.connection)
        rebuild_daily(self.connection)
        self.connection.execute('UPDATE daily_stock SET closing_quantity=999')
        with self.assertRaisesRegex(ValueError, 'reconciliation'):
            check_quality(self.connection)
