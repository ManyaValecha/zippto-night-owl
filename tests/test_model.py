"""Synthetic regression cases for timestamp, refund, cost and assignment rules."""
import sqlite3
import unittest
from pathlib import Path
from build import normalize_timestamp

ROOT = Path(__file__).resolve().parents[1]

class TimestampTests(unittest.TestCase):
    def test_utc_crosses_date_and_launch_boundary(self):
        self.assertEqual(normalize_timestamp('2026-09-27T18:30:00Z'),
                         ('2026-09-28 00:00:00', 1))

    def test_naive_is_ist_and_offset_is_converted(self):
        self.assertEqual(normalize_timestamp('2026-09-28 04:00:00'),
                         ('2026-09-28 04:00:00', 0))
        self.assertEqual(normalize_timestamp('2026-09-28T00:00:00+05:30'),
                         ('2026-09-28 00:00:00', 0))

class ModelTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.executescript("""
        CREATE TABLE raw_orders(row_id INTEGER PRIMARY KEY, order_id TEXT, customer_id TEXT,
          store_id TEXT, rider_id TEXT, raw_city TEXT, created_at TEXT, source_system TEXT,
          status TEXT, gmv REAL, discount REAL, delivery_fee REAL, promised_minutes REAL,
          delivered_minutes REAL, is_test INTEGER, placed_ist TEXT, is_utc INTEGER);
        CREATE TABLE stores(store_id TEXT PRIMARY KEY, city TEXT, night_enabled INTEGER);
        CREATE TABLE rider_costs(hour INTEGER PRIMARY KEY, rider_cost_per_order REAL);
        CREATE TABLE costs(gross_margin REAL, packaging REAL, night_store_cost REAL);
        CREATE TABLE assignments(customer_id TEXT PRIMARY KEY, experiment_group TEXT, assigned_at TEXT);
        INSERT INTO stores VALUES ('s1','City',1),('s2','City',1);
        INSERT INTO costs VALUES (0.22,7,2300);
        INSERT INTO rider_costs VALUES (0,58),(3,58),(4,42);
        INSERT INTO assignments VALUES ('u1','free_delivery','2026-09-28'),
          ('u2','control','2026-09-28');
        """)
        # Each row is an independently specified normalized raw record.
        records = [
          ('a','u1','s1','app','DELIVERED',100,10,0,0,'2026-09-28 00:00:00'),
          ('a','u1','s1','legacy_pos','DELIVERED',100,10,0,0,'2026-09-28 00:00:00'),
          ('a-R','u1','s1','app','REFUNDED',-20,0,0,0,'2026-09-28 06:00:00'),
          ('a-R','u1','s1','app','REFUNDED',-20,0,0,0,'2026-09-28 06:00:00'),
          ('b','u1','s1','app','DELIVERED',100,0,15,0,'2026-09-28 03:59:59'),
          ('c','u1','s1','app','DELIVERED',100,0,15,0,'2026-09-28 04:00:00'),
          ('test','u1','s1','app','DELIVERED',100,0,15,1,'2026-09-28 00:30:00'),
          ('cancel','u1','s1','app','CANCELLED',100,0,15,0,'2026-09-28 00:30:00'),
          ('next','u1','s1','app','DELIVERED',100,0,15,0,'2026-09-29 04:00:00'),
          ('before','u1','s1','app','DELIVERED',100,0,15,0,'2026-09-27 23:59:59'),
        ]
        for i,(oid,user,store,source,status,gmv,discount,fee,test,ts) in enumerate(records,1):
            self.db.execute('INSERT INTO raw_orders VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
              (i,oid,user,store,'r','City',ts,source,status,gmv,discount,fee,10,9,test,ts,0))
        self.db.executescript((ROOT/'sql/model.sql').read_text())

    def tearDown(self):
        self.db.close()

    def test_boundaries_dedup_and_refund_attribution(self):
        rows = self.db.execute('SELECT order_id,period,refunded_gmv FROM launch_orders ORDER BY order_id').fetchall()
        self.assertEqual(rows,[('a','night',20),('b','night',0),('c','day',0),('next','day',0)])

    def test_empty_store_nights_are_charged(self):
        self.assertEqual(self.db.execute('SELECT COUNT(*),SUM(cost) FROM store_nights').fetchone(),(4,9200))
        q6 = (ROOT/'sql/answers/Q06.sql').read_text()
        night = next(row for row in self.db.execute(q6) if row[0]=='night')
        self.assertEqual(night[1],2)
        # Revenue 19.8 + 37, rider 116, packaging 14, fixed 9200.
        self.assertEqual(night[2],round((19.8+37-116-14-9200)/2,2))

    def test_refund_sensitivity_preserves_baseline(self):
        rows=self.db.execute((ROOT/'sql/refund_sensitivity.sql').read_text()).fetchall()
        night=next(r for r in rows if r[0]=='night')
        self.assertAlmostEqual(night[5],night[4]-.22*20/2)
        self.assertAlmostEqual(night[6],night[4]-20/2)

    def test_assigned_user_with_zero_orders_is_in_denominator(self):
        rows = self.db.execute((ROOT/'sql/answers/Q12.sql').read_text()).fetchall()
        self.assertEqual([(r[0],r[1],r[2]) for r in rows],
                         [('control',1,0),('free_delivery',1,2)])

if __name__ == '__main__':
    unittest.main()
