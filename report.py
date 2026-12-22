"""Generate the PDF report and answer table. Requires reportlab."""
import json, re, textwrap
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, Preformatted

root=Path(__file__).resolve().parent
results=json.loads((root/'results.json').read_text())
r=lambda k: results[k][0]
money=lambda v: f'INR {v:,.2f}'
pct=lambda v: f'{v:.2f}%'
period=lambda k: {x['period']:x for x in results[k]}
city='; '.join(f"{i}. {x['city']} {money(x['net_gmv'])}" for i,x in enumerate(results['Q02'],1))
answers=[
 ('Delivered orders, all weeks',f"{r('Q01')['delivered_orders']:,}"),
 ('Net GMV by city, ranked',city),
 ('Night share of orders',pct(r('Q03')['night_share_pct'])),
 ('Average order value',f"Night {money(period('Q04')['night']['aov'])}; day {money(period('Q04')['day']['aov'])}"),
 ('On-time delivery',f"Night {pct(period('Q05')['night']['on_time_pct'])}; day {pct(period('Q05')['day']['on_time_pct'])}"),
 ('Contribution per order',f"Night {money(period('Q06')['night']['cm_per_order'])}; day {money(period('Q06')['day']['cm_per_order'])}"),
 ('Lowest night margin city',f"{r('Q07')['city']} · {money(r('Q07')['cm_per_night_order'])} per order"),
 ('Night repeat rate',f"{pct(r('Q08')['repeat_pct'])} ({r('Q08')['repeat_customers']:,} of {r('Q08')['night_customers']:,} customers)"),
 ('Refund rate',f"Night {pct(period('Q09')['night']['refund_pct'])}; day {pct(period('Q09')['day']['refund_pct'])}"),
 ('Duplicate rows removed',f"{r('Q10')['duplicate_rows_removed']:,}"),
 ('UTC-stamped raw rows',f"{r('Q11')['utc_raw_rows']:,}"),
 ('Experiment orders per assigned user',f"Free delivery 0.746706; control 0.650129; lift +{results['Q12'][0]['lift_pct']:.2f}%")
]
parts=re.split(r'-- (Q\d\d)\s*\n',(root/'sql/questions.sql').read_text())
queries=dict(zip(parts[1::2],parts[2::2]))
md=['# Zippto Night Owl — answer table','',
    'All figures except Q01, Q10 and Q11 use orders placed from 28 September 2026, 00:00 IST. Night covers 00:00–03:59 IST. Each query runs against the model created by `build.py`.','',
    '| Question | Answer | SQL query |','|---|---|---|']
for i,(label,ans) in enumerate(answers,1):
 k=f'Q{i:02}'
 md.append(f'| {i}. {label} | {ans} | [{k}](sql/answers/{k}.sql) |')
md+=['','## Method','',
 'Normalize timestamps to IST, deduplicate on order ID, prefer the app record when sources overlap, remove test orders and retain delivered orders. Store IDs supply canonical city names. Refund rows link to the original order by removing the -R suffix. Their amounts are attributed to the original order date and period.',
 '',
 'Contribution uses the cost sheet formula of 22% of (GMV minus discount), plus delivery fees, less hourly rider cost and packaging. The 16 enabled stores incur INR 2,300 each per night across 56 dates, for INR 2,060,800. This includes store-nights with zero orders. The cost sheet does not specify a refund adjustment to revenue, so the margin calculation follows its stated formula. Refunds are deducted for net GMV and used for refund rates.',
 '',
 'The experiment uses all assigned users, including those with zero night orders. Lift compares orders per assigned user, using unrounded rates. The result measures order frequency, not incremental profit.']
(root/'answer_table.md').write_text('\n'.join(md)+'\n')

styles=getSampleStyleSheet()
navy=colors.HexColor('#14283f'); teal=colors.HexColor('#087a68'); gray=colors.HexColor('#526579')
styles.add(ParagraphStyle(name='HeroX',fontName='Helvetica-Bold',fontSize=29,leading=33,textColor=navy,spaceAfter=10))
styles.add(ParagraphStyle(name='HeadX',fontName='Helvetica-Bold',fontSize=16,leading=20,textColor=navy,spaceAfter=8,spaceBefore=10))
styles.add(ParagraphStyle(name='BodyX',fontName='Helvetica',fontSize=10.5,leading=15,textColor=navy,spaceAfter=9))
styles.add(ParagraphStyle(name='SmallX',fontName='Helvetica',fontSize=9,leading=12,textColor=navy))
styles.add(ParagraphStyle(name='CodeX',fontName='Courier',fontSize=8,leading=10,textColor=navy,spaceAfter=8))
styles.add(ParagraphStyle(name='TagX',fontName='Helvetica-Bold',fontSize=10,leading=13,textColor=teal,spaceAfter=8))
P=lambda s,style='BodyX':Paragraph(s,styles[style])
doc=SimpleDocTemplate(str(root/'report.pdf'),pagesize=A4,rightMargin=42,leftMargin=42,topMargin=52,bottomMargin=43,
 title='Zippto Night Owl | CFO report',author='Zippto Night Owl analysis')
story=[]
exp=json.loads((root/'experiment.json').read_text())
effects=json.loads((root/'experiment_contribution.json').read_text())
economics=json.loads((root/'economics.json').read_text())
service=json.loads((root/'service.json').read_text())
night=[x for x in economics if x['period']=='night']
night_n=sum(x['orders'] for x in night)
variable=sum(x['revenue']-x['rider']-x['packaging'] for x in night)/night_n
fixed=sum(x['store_cost'] for x in night)
night_effect=effects['night']
refund_scenarios={x['period']:x for x in json.loads((root/'refund_sensitivity.json').read_text())}
lo,hi=exp['lift_ci95_pct']
story += [P('DECISION BRIEF / FINANCE','TagX'),P('Free delivery lifts night orders, but contribution falls','HeroX'),
 P('CFO memo  |  28 September to 22 November 2026  |  IST','TagX'),
 P('<b>Recommendation.</b> Pause broad expansion of free night delivery. Pilot a paid night fee or minimum basket and a separate staffing change, starting in Hyderabad. Set a contribution threshold before testing.'),
 P(f'<b>Economics.</b> Night contribution is INR -21.52 per order versus INR 97.17 by day. Night volume is {night_n:,} orders. Fixed store costs total INR {fixed:,.0f} across 896 store-nights. Hyderabad is lowest at INR -52.14 per night order.'),
 P(f'<b>Cost bridge.</b> Night variable contribution is INR {variable:.2f} per order before INR {fixed/night_n:.2f} of fixed store cost. At unchanged variable contribution and fixed cost, break-even needs about {fixed/variable:,.0f} night orders, roughly 44% above actual volume.'),
 P(f'<b>Experiment.</b> Free delivery raised night orders per assigned user by {exp["lift_pct"]:.2f}% (95% interval {lo:.2f}% to {hi:.2f}%). Night variable contribution per assigned user fell INR {-night_effect["difference"]:.2f}, with a 95% interval of INR {night_effect["ci95"][0]:.2f} to {night_effect["ci95"][1]:.2f} for free minus control.'),
 P('<b>Service.</b> Night on-time delivery was 80.31% versus 66.58% by day. Promises were 15 and 10 minutes respectively. Actual delivery averaged 12.51 and 9.12 minutes. Night refunds were 2.72% of GMV versus 1.81% by day.'),
 P('<b>Decision gate.</b> Run a pre-powered pilot for at least four weeks. Scale only if the 95% lower bound for incremental contribution per assigned user, after incremental fixed costs, exceeds INR 0. Keep on-time decline within 2 percentage points and refund-rate increase within 0.5 points. Test pricing and staffing separately.'),
 P('<b>Limits.</b> Variable contribution follows the cost-sheet revenue formula and excludes shared fixed store costs and any additional refund adjustment in the experiment comparison. Break-even assumes unchanged order mix and costs.','SmallX'),PageBreak()]
for start,end in [(0,6),(6,12)]:
 story += [P('RESULTS / ANSWER TABLE','TagX'),P(f'Questions {start+1:02}–{end:02}','HeroX'),
           P('Each query identifier links to its full SQL in the appendix. Amounts are in INR.','BodyX')]
 rows=[[P('Question','SmallX'),P('Answer','SmallX'),P('SQL','SmallX')]]
 for i in range(start,end):
  label,ans=answers[i]; k=f'Q{i+1:02}'
  rows.append([P(f'<b>{i+1}. {escape(label)}</b>','SmallX'),P(escape(ans),'SmallX'),
               P(f'<link href="#{k}" color="#087a68">{k}</link>','SmallX')])
 t=Table(rows,colWidths=[135,310,50],repeatRows=1,hAlign='LEFT')
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e7f3ef')),
   ('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),8),
   ('RIGHTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),9),
   ('BOTTOMPADDING',(0,0),(-1,-1),9),('LINEBELOW',(0,0),(-1,-1),0.5,colors.HexColor('#dbe2eb'))]))
 story += [t,Spacer(1,12)]
 if start==0: story.append(PageBreak())
 else:
  story += [P('Definitions and assumptions','HeadX'),
    P('Night covers 00:00–03:59 IST. Launch begins 28 September 2026 at 00:00 IST. Refunds follow the original order and are deducted from GMV. Deduplication uses order ID and prefers app records. Store IDs supply the canonical city.','SmallX'),
    P('Revenue is 22% of GMV after discounts plus delivery fees, as specified in the cost sheet. Rider costs use the IST hour. Packaging is INR 7 per order. Night store costs cover every enabled store on each launch-period date.','SmallX'),PageBreak()]
story += [P('SUPPLEMENT / BONUS ANALYSIS','TagX'),P('Economics and experiment checks','HeroX'),
 P('City night contribution includes the full cost of enabled store-nights. Values below use the same cost-sheet formula as Q06.','BodyX')]
rows=[[P('City','SmallX'),P('Night orders','SmallX'),P('CM / order','SmallX')]]
for x in sorted(night,key=lambda x:x['contribution']/x['orders']):
 rows.append([P(x['city'],'SmallX'),P(f"{x['orders']:,}",'SmallX'),
              P(money(x['contribution']/x['orders']),'SmallX')])
t=Table(rows,colWidths=[185,140,150],hAlign='LEFT')
t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e7f3ef')),
 ('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),7),
 ('BOTTOMPADDING',(0,0),(-1,-1),7),('LINEBELOW',(0,0),(-1,-1),0.5,colors.HexColor('#dbe2eb'))]))
story += [t,P('Experiment robustness','HeadX'),
 P(f'The user-level bootstrap gives a 95% lift interval of {exp["bootstrap_ci95_pct"][0]:.2f}% to {exp["bootstrap_ci95_pct"][1]:.2f}% from {exp["bootstrap_replicates"]:,} resamples. The 50:50 sample-ratio check gives p = {exp["srm_p"]:.3f}. This check cannot prove randomization was flawless.'),
 P(f'Across all launch orders, variable contribution per assigned user was INR {effects["all"]["free_mean"]:.2f} for free delivery and INR {effects["all"]["control_mean"]:.2f} for control. The difference was INR {effects["all"]["difference"]:.2f} with an approximate 95% interval of INR {effects["all"]["ci95"][0]:.2f} to {effects["all"]["ci95"][1]:.2f}. Shared store costs and any additional refund adjustment are excluded.'),
 P('Refund sensitivity','HeadX'),
 P(f'Night CM is INR {refund_scenarios["night"]["baseline_cm"]:.2f} per order under the cost sheet. Deducting 22% of refunded GMV gives INR {refund_scenarios["night"]["margin_haircut_cm"]:.2f}. Deducting the full refund cash gives INR {refund_scenarios["night"]["full_refund_cash_cm"]:.2f}. These scenarios assume no additional fee reversal or recovery.','SmallX'),
 P('Service comparison','HeadX'),
 P('Only 28.35% of night orders arrived within 10 minutes, compared with 66.58% of day orders. Different promises explain why the on-time percentages alone cannot establish faster night delivery.'),
 P('Supplementary SQL and methods are in the project archive. City experiment intervals are exploratory and have no multiple-comparison adjustment.','SmallX'),PageBreak()]
story += [P('METHOD / SQL APPENDIX','TagX'),P('Queries','HeroX'),
 P('These SQLite queries use the tables and views built by build.py and sql/model.sql. The repository contains the same SQL in individual files.','BodyX')]
for k,q in queries.items():
 lines=[]
 for line in q.strip().splitlines():
  lines.extend(textwrap.wrap(line,width=96,subsequent_indent='  ',break_long_words=False,replace_whitespace=False) or [''])
 block=Preformatted('\n'.join(lines),styles['CodeX'])
 story.append(KeepTogether([P(f'<a name="{k}"/>{k}  |  {escape(answers[int(k[1:])-1][0])}','HeadX'),block]))
def footer(canvas,doc):
 w,h=A4
 canvas.setStrokeColor(colors.HexColor('#dbe2eb'));canvas.line(42,35,w-42,35)
 canvas.setFont('Helvetica',8);canvas.setFillColor(gray)
 canvas.drawString(42,23,'ZIPPTO NIGHT OWL  /  ANALYTICS')
 canvas.drawRightString(w-42,23,str(doc.page))
doc.build(story,onFirstPage=footer,onLaterPages=footer)
