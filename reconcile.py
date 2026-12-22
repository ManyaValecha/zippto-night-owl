"""Independent CSV/Decimal calculation of all 12 answers. Does not use SQLite or model code."""
import argparse
import csv
import io
import json
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone, date
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parent
IST = timezone(timedelta(hours=5, minutes=30))
LAUNCH = datetime(2026, 9, 28)

def calculate(path):
    with zipfile.ZipFile(path) as z:
        def rows(name):
            with z.open(name) as f:
                yield from csv.DictReader(io.TextIOWrapper(f, encoding='utf-8-sig', newline=''))
        stores = {r['store_id']:r for r in rows('stores.csv')}
        riders = {int(r['hour']):D(r['rider_cost_per_order']) for r in rows('cost_rider_by_hour.csv')}
        costs = json.loads(z.read('cost_sheet.json'), parse_float=D)
        assignments = {r['customer_id']:r['experiment_group'] for r in rows('experiment_assignment.csv')}
        canonical = {}
        raw_count = utc_count = 0
        for r in rows('orders.csv'):
            raw_count += 1
            ts = r['created_at']
            utc_count += ts.endswith('Z') or ts.endswith('+00:00')
            old = canonical.get(r['order_id'])
            if old is None or (old['source_system'] != 'app' and r['source_system'] == 'app'):
                canonical[r['order_id']] = r
    refunds = defaultdict(D)
    for oid,r in canonical.items():
        if r['status']=='REFUNDED' and r['is_test'].lower()!='true' and oid.endswith('-R'):
            refunds[oid[:-2]] -= D(r['gmv'])
    n_all = n_launch = n_night = 0
    city_net = defaultdict(D)
    period = {p:dict(n=0,gmv=D(0),refund=D(0),ontime=0,timed=0,cm=D(0)) for p in ('day','night')}
    city_night_n = Counter()
    city_night_cm = defaultdict(D)
    customers = Counter()
    group_orders = Counter()
    last_date = date(2026, 9, 28)
    for oid,r in canonical.items():
        if r['status']!='DELIVERED' or r['is_test'].lower()=='true':
            continue
        n_all += 1
        ts = datetime.fromisoformat(r['created_at'].replace('Z','+00:00'))
        if ts.tzinfo is not None:
            ts = ts.astimezone(IST).replace(tzinfo=None)
        if ts < LAUNCH:
            continue
        last_date = max(last_date, ts.date())
        n_launch += 1
        p = 'night' if ts.hour < 4 else 'day'
        city = stores[r['store_id']]['city']
        gmv,discount,fee = D(r['gmv']),D(r['discount']),D(r['delivery_fee'])
        refund = refunds[oid]
        cm = (gmv-discount)*costs['gross_margin_on_goods'] + fee - riders[ts.hour] - costs['packaging_cost_per_order']
        a = period[p]
        a['n'] += 1
        a['gmv'] += gmv
        a['refund'] += refund
        a['cm'] += cm
        if r['delivered_minutes']:
            a['timed'] += 1
            a['ontime'] += D(r['delivered_minutes']) <= D(r['promised_minutes'])
        city_net[city] += gmv-refund
        if p=='night':
            n_night += 1
            city_night_n[city] += 1
            city_night_cm[city] += cm
            customers[r['customer_id']] += 1
            group_orders[assignments[r['customer_id']]] += 1
    days = (last_date-LAUNCH.date()).days+1
    for store in stores.values():
        if store['night_enabled'].lower()=='true':
            cost = D(days)*costs['night_store_cost_per_store_per_night_inr']
            period['night']['cm'] -= cost
            city_night_cm[store['city']] -= cost
    group_n = Counter(assignments.values())
    rates = {g:D(group_orders[g])/D(n) for g,n in group_n.items()}
    worst = min(city_night_n, key=lambda c:city_night_cm[c]/city_night_n[c])
    def number(x):
        return float(x)
    return {
      'Q01':n_all,
      'Q02':[(c,number(v)) for c,v in sorted(city_net.items(),key=lambda x:x[1],reverse=True)],
      'Q03':number(D(100)*n_night/n_launch),
      'Q04':{p:number(v['gmv']/v['n']) for p,v in period.items()},
      'Q05':{p:number(D(100)*v['ontime']/v['timed']) for p,v in period.items()},
      'Q06':{p:number(v['cm']/v['n']) for p,v in period.items()},
      'Q07':[worst,number(city_night_cm[worst]/city_night_n[worst])],
      'Q08':number(D(100)*sum(n>=2 for n in customers.values())/len(customers)),
      'Q09':{p:number(D(100)*v['refund']/v['gmv']) for p,v in period.items()},
      'Q10':raw_count-len(canonical), 'Q11':utc_count,
      'Q12':{'users':dict(group_n),'orders':dict(group_orders),
             'rates':{g:number(v) for g,v in rates.items()},
             'lift':number(D(100)*(rates['free_delivery']/rates['control']-1))}
    }

def compare(a, saved):
    checks = []
    def eq(name, actual, expected, tolerance=0):
        if isinstance(actual,(int,float)) and isinstance(expected,(int,float)):
            assert abs(actual-expected) <= tolerance+1e-9, (name,actual,expected)
        else:
            assert actual==expected,(name,actual,expected)
        checks.append(name)
    eq('Q01',a['Q01'],saved['Q01'][0]['delivered_orders'])
    eq('Q02 cities',[x[0] for x in a['Q02']],[x['city'] for x in saved['Q02']])
    for (city,v),r in zip(a['Q02'],saved['Q02']): eq('Q02 '+city,v,r['net_gmv'],0.005)
    eq('Q03',a['Q03'],saved['Q03'][0]['night_share_pct'],0.00005)
    for key,field,tol in [('Q04','aov',0.005),('Q05','on_time_pct',0.00005),
                          ('Q06','cm_per_order',0.005),('Q09','refund_pct',0.00005)]:
        for row in saved[key]: eq(key+' '+row['period'],a[key][row['period']],row[field],tol)
    eq('Q07 city',a['Q07'][0],saved['Q07'][0]['city'])
    eq('Q07 margin',a['Q07'][1],saved['Q07'][0]['cm_per_night_order'],0.005)
    eq('Q08',a['Q08'],saved['Q08'][0]['repeat_pct'],0.00005)
    eq('Q10',a['Q10'],saved['Q10'][0]['duplicate_rows_removed'])
    eq('Q11',a['Q11'],saved['Q11'][0]['utc_raw_rows'])
    for row in saved['Q12']:
        g=row['experiment_group']
        eq('Q12 users '+g,a['Q12']['users'][g],row['assigned_users'])
        eq('Q12 orders '+g,a['Q12']['orders'][g],row['night_orders'])
        eq('Q12 rate '+g,a['Q12']['rates'][g],row['orders_per_user'],0.0000005)
        eq('Q12 lift '+g,a['Q12']['lift'],row['lift_pct'],0.0000005)
    return checks

if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('zip')
    parser.add_argument('--output', type=Path)
    args=parser.parse_args()
    independent=calculate(args.zip)
    checks=compare(independent,json.loads((ROOT/'results.json').read_text()))
    print(f'All 12 questions independently reconciled ({len(checks)} checks).')
    if args.output:
        args.output.write_text(json.dumps({'status':'passed','checks':checks,'answers':independent},indent=2))
