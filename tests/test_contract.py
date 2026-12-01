import unittest
from saluani_pipeline.contract import normalize, reporting_date
from saluani_pipeline.fixtures import events


class Contract(unittest.TestCase):
    def test_seed_and_ids_are_deterministic(self):
        self.assertEqual(events(), events())
        self.assertEqual(len({e['event_id'] for e in events()}), 10)

    def test_units_and_offset_are_normalized(self):
        event = normalize({**events()[0], 'unit_code': 'KG', 'occurred_at': '2026-10-31T18:00:00Z'})
        self.assertEqual(event['unit_code'], 'kg')
        self.assertEqual(str(reporting_date(event)), '2026-11-01')
        self.assertTrue(event['occurred_at'].endswith('+00:00'))

    def test_invalid_contracts_are_rejected(self):
        invalid = [dict(quantity=None), dict(quantity=True), dict(quantity='NaN'), dict(quantity=0),
                   dict(quantity=-1), dict(quantity='1.0001'), dict(quantity='1000000000'),
                   dict(unit_code='crate'), dict(business_id=None), dict(product_id='missing'),
                   dict(market_id='unknown'), dict(event_type='reservation'),
                   dict(occurred_at='2026-11-01T10:00:00'), dict(received_at='2026-01-01T00:00:00Z')]
        for change in invalid:
            with self.subTest(change=change), self.assertRaises(ValueError):
                normalize({**events()[0], **change})
        with self.assertRaises(ValueError):
            normalize({})
