"""Build the reproducible Zippto analysis from the supplied ZIP (Python 3.9+)."""
import argparse, csv, io, json, sqlite3, zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
IST = timezone(timedelta(hours=5, minutes=30))

def normalize_timestamp(value):
    """Return an IST-naive ISO timestamp and whether the input explicitly used UTC."""
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    utc = int(dt.tzinfo is not None and dt.utcoffset() == timedelta(0))
    if dt.tzinfo is not None:
        dt = dt.astimezone(IST).replace(tzinfo=None)
    return dt.isoformat(sep=' '), utc

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('zip', help='Path to original dataset ZIP')
    parser.add_argument('--db', default=str(ROOT / 'analysis.sqlite'))
    args = parser.parse_args()
    db = Path(args.db)
    if db.exists():
        raise SystemExit(f'{db} already exists. Remove it or choose another --db path.')
    con = sqlite3.connect(db)
    con.executescript("""
    CREATE TABLE raw_orders(row_id INTEGER PRIMARY KEY, order_id TEXT, customer_id TEXT,
     store_id TEXT, rider_id TEXT, raw_city TEXT, created_at TEXT, source_system TEXT,
     status TEXT, gmv REAL, discount REAL, delivery_fee REAL, promised_minutes REAL,
     delivered_minutes REAL, is_test INTEGER, placed_ist TEXT, is_utc INTEGER);
    CREATE TABLE stores(store_id TEXT PRIMARY KEY, city TEXT, night_enabled INTEGER);
    CREATE TABLE rider_costs(hour INTEGER PRIMARY KEY, rider_cost_per_order REAL);
    CREATE TABLE costs(gross_margin REAL, packaging REAL, night_store_cost REAL);
    CREATE TABLE assignments(customer_id TEXT PRIMARY KEY, experiment_group TEXT, assigned_at TEXT);
    CREATE TABLE customers(customer_id TEXT PRIMARY KEY, city TEXT, signup_date TEXT);
    """)
    with zipfile.ZipFile(args.zip) as z:
        def rows(name):
            with z.open(name) as f:
                yield from csv.DictReader(io.TextIOWrapper(f, encoding='utf-8-sig', newline=''))
        def raw():
            for i, r in enumerate(rows('orders.csv'), 1):
                ts = r['created_at']
                placed_ist, utc = normalize_timestamp(ts)
                yield (i,r['order_id'],r['customer_id'],r['store_id'],r['rider_id'],
                       r['city'],ts,r['source_system'],r['status'],float(r['gmv']),
                       float(r['discount']),float(r['delivery_fee']),float(r['promised_minutes']),
                       float(r['delivered_minutes']) if r['delivered_minutes'] else None,
                       int(r['is_test'].lower()=='true'),placed_ist,utc)
        con.executemany('INSERT INTO raw_orders VALUES ('+','.join(['?']*17)+')', raw())
        con.executemany('INSERT INTO stores VALUES (?,?,?)',
            ((r['store_id'],r['city'],int(r['night_enabled'].lower()=='true')) for r in rows('stores.csv')))
        con.executemany('INSERT INTO rider_costs VALUES (?,?)',
            ((int(r['hour']),float(r['rider_cost_per_order'])) for r in rows('cost_rider_by_hour.csv')))
        con.executemany('INSERT INTO assignments VALUES (?,?,?)',
            ((r['customer_id'],r['experiment_group'],r['assigned_at']) for r in rows('experiment_assignment.csv')))
        con.executemany('INSERT INTO customers VALUES (?,?,?)',
            ((r['customer_id'],r['city'],r['signup_date']) for r in rows('customers.csv')))
        c=json.loads(z.read('cost_sheet.json'))
        con.execute('INSERT INTO costs VALUES (?,?,?)',(c['gross_margin_on_goods'],
             c['packaging_cost_per_order'],c['night_store_cost_per_store_per_night_inr']))
    con.executescript((ROOT/'sql/model.sql').read_text())
    con.commit()
    run_results(con)
    con.close()

def run_results(con):
    sql = (ROOT/'sql/questions.sql').read_text()
    parts = re.split(r'-- (Q\d\d)\s*\n',sql)
    result = {}
    for key, query in zip(parts[1::2],parts[2::2]):
        cur=con.execute(query.strip())
        cols=[x[0] for x in cur.description]
        result[key]=[dict(zip(cols,row)) for row in cur.fetchall()]
    (ROOT/'results.json').write_text(json.dumps(result,indent=2))
    # Daily metrics allow dashboard filters to recompute weighted rates.
    daily_sql = """
    WITH a AS (
     SELECT order_date AS date, city, period, COUNT(*) AS orders,
      SUM(gmv) AS gmv, SUM(refunded_gmv) AS refunds,
      SUM(delivered_minutes<=promised_minutes) AS on_time,
      COUNT(delivered_minutes) AS timed_orders,
      SUM(net_revenue) AS revenue, SUM(rider_cost) AS rider,
      SUM(packaging_cost) AS packaging, SUM(net_revenue-rider_cost-packaging_cost) AS contribution
     FROM launch_orders GROUP BY 1,2,3
    ), s AS (
     SELECT night_date AS date, city, SUM(cost) AS store_cost
     FROM store_nights GROUP BY 1,2
    )
    SELECT a.date,a.city,a.period,a.orders,a.gmv,a.refunds,a.on_time,a.timed_orders,
      a.revenue, a.rider, a.packaging,
      CASE WHEN a.period='night' THEN COALESCE(s.store_cost,0) ELSE 0 END AS store_cost,
      a.contribution-CASE WHEN a.period='night' THEN COALESCE(s.store_cost,0) ELSE 0 END AS contribution
    FROM a LEFT JOIN s ON a.date=s.date AND a.city=s.city
    UNION ALL
    SELECT s.date,s.city,'night',0,0,0,0,0,0,0,0,s.store_cost,-s.store_cost
    FROM s WHERE NOT EXISTS (
      SELECT 1 FROM a WHERE a.date=s.date AND a.city=s.city AND a.period='night'
    )
    ORDER BY 1,2,3
    """
    cur=con.execute(daily_sql)
    cols=[x[0] for x in cur.description]
    daily=[dict(zip(cols,row)) for row in cur.fetchall()]
    (ROOT/'daily.json').write_text(json.dumps(daily,separators=(',',':')))
    (ROOT/'sql/dashboard.sql').write_text(daily_sql.strip()+';\n')
    from analytics import export
    export(con)

if __name__=='__main__':
    main()
