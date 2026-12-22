"""Check committed outputs without requiring the source ZIP."""
import json
import re
import unittest
from pathlib import Path
from reconcile import compare

ROOT=Path(__file__).resolve().parents[1]
load=lambda name:json.loads((ROOT/name).read_text())

class SnapshotTests(unittest.TestCase):
    def test_independent_answers_match(self):
        checks=compare(load('reconciliation.json')['answers'],load('results.json'))
        self.assertEqual(len(checks),28)

    def test_query_copies_match(self):
        parts=re.split(r'-- (Q\d\d)\s*\n',(ROOT/'sql/questions.sql').read_text())
        for key,query in zip(parts[1::2],parts[2::2]):
            self.assertEqual((ROOT/'sql/answers'/f'{key}.sql').read_text().strip(),query.strip())

    def test_dashboard_and_sensitivity_match_q6(self):
        results=load('results.json')
        for row in load('refund_sensitivity.json'):
            q6=next(x for x in results['Q06'] if x['period']==row['period'])
            self.assertEqual(row['orders'],q6['n'])
            self.assertLess(abs(row['baseline_cm']-q6['cm_per_order']),.0051)
            self.assertLessEqual(row['full_refund_cash_cm'],row['margin_haircut_cm'])
            self.assertLessEqual(row['margin_haircut_cm'],row['baseline_cm'])

if __name__=='__main__':
    unittest.main()
