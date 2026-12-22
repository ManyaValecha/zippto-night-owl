"""Check model invariants and all saved answers against the SQL."""
import json, re, sqlite3, sys
from pathlib import Path
root=Path(__file__).resolve().parent
db=sqlite3.connect(f'file:{Path(sys.argv[1]).resolve()}?mode=ro',uri=True)
expected=json.loads((root/'results.json').read_text())
parts=re.split(r'-- (Q\d\d)\s*\n',(root/'sql/questions.sql').read_text())
for key,sql in zip(parts[1::2],parts[2::2]):
    cursor=db.execute(sql.strip())
    names=[d[0] for d in cursor.description]
    actual=[dict(zip(names,row)) for row in cursor]
    assert actual==expected[key], (key,actual,expected[key])
    print(key,'OK')
checks={
 'unique clean orders':"SELECT COUNT(*)-COUNT(DISTINCT order_id) FROM orders_clean",
 'unlinked refunds':"SELECT COUNT(*) FROM refunds f LEFT JOIN orders_clean o ON o.order_id=f.original_id WHERE o.order_id IS NULL",
 'unassigned night orders':"SELECT COUNT(*) FROM launch_orders o LEFT JOIN assignments a ON a.customer_id=o.customer_id WHERE o.period='night' AND a.customer_id IS NULL",
 'store-night count':"SELECT COUNT(*)-896 FROM store_nights",
 'duplicate timestamp differences':"SELECT COUNT(*) FROM raw_orders r JOIN canonical c USING(order_id) WHERE r.placed_ist<>c.placed_ist",
}
for name,sql in checks.items():
    value=db.execute(sql).fetchone()[0]
    assert value==0,(name,value)
    print(name,'OK')
daily=json.loads((root/'daily.json').read_text())
for period in ('day','night'):
    rows=[r for r in daily if r['period']==period]
    q6=next(r for r in expected['Q06'] if r['period']==period)
    assert sum(r['orders'] for r in rows)==q6['n']
    assert abs(sum(r['contribution'] for r in rows)/q6['n']-q6['cm_per_order'])<0.0051
print('Dashboard totals OK')
exp=json.loads((root/'experiment.json').read_text())
assert abs(exp['lift_pct']-expected['Q12'][0]['lift_pct'])<0.000001
assert exp['lift_ci95_pct'][0]<exp['lift_pct']<exp['lift_ci95_pct'][1]
assert exp['bootstrap_ci95_pct'][0]<exp['lift_pct']<exp['bootstrap_ci95_pct'][1]
cities=json.loads((root/'city_normalization.json').read_text())
assert all(r['store_city']==r['spelling_city'] for r in cities)
effects=json.loads((root/'experiment_contribution.json').read_text())
assert abs(effects['night']['free_mean']-effects['night']['control_mean']-effects['night']['difference'])<1e-8
assert effects['all']['ci95'][0]<effects['all']['difference']<effects['all']['ci95'][1]
print('Supplementary experiment and city checks OK')
db.close()
