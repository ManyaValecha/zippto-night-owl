"""Supplementary audit, economics and experiment estimates."""
import json, math, random
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def query(con,name):
    cur=con.execute((ROOT/'sql'/name).read_text())
    cols=[c[0] for c in cur.description]
    return [dict(zip(cols,r)) for r in cur]

def save(name,data):
    (ROOT/name).write_text(json.dumps(data,indent=2))

def percentile(xs,p):
    x=(len(xs)-1)*p
    i=int(x)
    return xs[i]+(xs[min(i+1,len(xs)-1)]-xs[i])*(x-i)

def export(con):
    save('quality.json',query(con,'quality_audit.sql'))
    save('refund_sensitivity.json',query(con,'refund_sensitivity.sql'))
    save('city_normalization.json',query(con,'city_normalization.sql'))
    save('economics.json',query(con,'city_economics.sql'))
    balance=query(con,'assignment_balance.sql')
    save('balance.json',balance)
    save('service.json',query(con,'service_mix.sql'))
    # City slices are exploratory and use registered city, not order city.
    city_rows=query(con,'experiment_city.sql')
    cities={}
    for row in city_rows:
        n=row['users']; total=row['orders']
        row['mean']=total/n
        row['variance']=(row['sum_squares']-total*total/n)/(n-1)
        cities.setdefault(row['city'],{})[row['experiment_group']]=row
    city_results=[]
    for city,g in cities.items():
        a,b=g['free_delivery'],g['control']
        ratio=a['mean']/b['mean']
        se=math.sqrt(a['variance']/a['users']/a['mean']**2 +
                     b['variance']/b['users']/b['mean']**2)
        ci=[100*(math.exp(math.log(ratio)+z*se)-1) for z in (-1.96,1.96)]
        city_results.append({'city':city,'free_users':a['users'],'control_users':b['users'],
          'free_rate':a['mean'],'control_rate':b['mean'],
          'lift_pct':100*(ratio-1),'ci95_low':ci[0],'ci95_high':ci[1]})
    save('experiment_city.json',city_results)
    # Difference in mean variable contribution per assigned user.
    cm_rows=query(con,'experiment_contribution.sql')
    cm_groups={r['experiment_group']:r for r in cm_rows}
    effects={}
    for period in ('night','all'):
        vals={}
        for name,row in cm_groups.items():
            n=row['users']; total=row[period+'_sum']
            mean=total/n
            variance=(row[period+'_squares']-total*total/n)/(n-1)
            vals[name]=(mean,variance/n)
        diff=vals['free_delivery'][0]-vals['control'][0]
        se=math.sqrt(vals['free_delivery'][1]+vals['control'][1])
        effects[period]={'free_mean':vals['free_delivery'][0],
          'control_mean':vals['control'][0],'difference':diff,
          'ci95':[diff-1.96*se,diff+1.96*se]}
    save('experiment_contribution.json',effects)

    rows=query(con,'experiment_detail.sql')
    groups={g['experiment_group']:g for g in rows}
    for g in groups.values():
        n=g['users']; total=g['orders']
        g['mean']=total/n
        g['variance']=(g['sum_squares']-total*total/n)/(n-1)
    a,b=groups['free_delivery'],groups['control']
    ratio=a['mean']/b['mean']
    se=math.sqrt(a['variance']/a['users']/a['mean']**2 +
                 b['variance']/b['users']/b['mean']**2)
    ci=[100*(math.exp(math.log(ratio)+z*se)-1) for z in (-1.96,1.96)]
    # The assignment was described as a 50:50 random split.
    n=a['users']+b['users']
    chi2=sum((g['users']-n/2)**2/(n/2) for g in (a,b))
    srm_p=math.erfc(math.sqrt(chi2/2))
    # Nonparametric bootstrap resamples assigned users within each arm.
    # Zero-order users are retained. A fixed seed makes the check reproducible.
    user_sql="""WITH n AS (
      SELECT customer_id,COUNT(*) AS n FROM launch_orders
      WHERE period='night' GROUP BY customer_id
    ) SELECT a.experiment_group,COALESCE(n.n,0)
      FROM assignments a LEFT JOIN n ON n.customer_id=a.customer_id"""
    counts={k:[] for k in groups}
    for group,n_orders in con.execute(user_sql):
        counts[group].append(n_orders)
    rng=random.Random(20261222)
    # Sampling from a count histogram is equivalent to resampling users.
    from collections import Counter
    hist={k:Counter(v) for k,v in counts.items()}
    pop={k:(list(v),list(v.values())) for k,v in hist.items()}
    lifts=[]
    for _ in range(2000):
        means={}
        for k,(values,weights) in pop.items():
            means[k]=sum(rng.choices(values,weights=weights,k=len(counts[k])))/len(counts[k])
        if means['control']>0:
            lifts.append(100*(means['free_delivery']/means['control']-1))
    lifts.sort()
    bootstrap=[percentile(lifts,.025),percentile(lifts,.975)]
    out={'groups':groups,'lift_pct':100*(ratio-1),'lift_ci95_pct':ci,
         'bootstrap_ci95_pct':bootstrap,'bootstrap_replicates':len(lifts),
         'bootstrap_seed':20261222,'srm_chi2':chi2,'srm_p':srm_p,
         'method':'Log ratio delta method using user-level sample variances; percentile bootstrap resamples users within each arm.',
         'srm_method':'Pearson chi-square, 1 df, against the stated 50:50 allocation.'}
    save('experiment.json',out)
