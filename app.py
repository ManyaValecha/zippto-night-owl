"""Zippto Night Owl dashboard. Run with streamlit run app.py."""
import json
from pathlib import Path
import pandas as pd
import streamlit as st

ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title="Zippto Night Owl",page_icon="◈",layout="wide")
st.markdown("""<style>
.block-container {padding-top:2rem;max-width:1350px}
[data-testid="stMetric"] {border:1px solid #dce4ed;border-radius:14px;padding:14px;background:#f6f9fc}
</style>""",unsafe_allow_html=True)
st.caption("ZIP PTO  /  BUSINESS ANALYTICS".replace("ZIP PTO","ZIP"+"PTO"))
st.title("Night Owl")
st.write("Launch economics, customer behavior and experiment results")
st.caption("28 September to 22 November 2026 · IST · INR")
load=lambda name:json.loads((ROOT/name).read_text())
df=pd.DataFrame(load("daily.json"))
df["date"]=pd.to_datetime(df["date"])
cities=sorted(df.city.unique())
with st.sidebar:
    st.header("Explore the launch")
    city=st.selectbox("City",["All cities"]+cities)
    period=st.selectbox("Order period",["All periods","night","day"])
    dates=st.date_input("Date range",(df.date.min().date(),df.date.max().date()),
                        min_value=df.date.min().date(),max_value=df.date.max().date())
    st.caption("Filters apply to Overview and Economics. Experiment and audit use the full launch cohort.")
if len(dates)!=2:
    st.info("Select both dates to view results.")
    st.stop()
base=df[(df.date.dt.date>=dates[0]) & (df.date.dt.date<=dates[1])]
if city!="All cities":
    base=base[base.city==city]
d=base if period=="All periods" else base[base.period==period]
overview,econ,experiment,audit,answers=st.tabs(
    ["Overview","Unit economics","Experiment","Data quality","12 answers"])
money=lambda x:f"₹{x:,.2f}"
pct=lambda x:f"{x:,.2f}%"

with overview:
    if d.empty or not d.orders.sum():
        st.info("No orders match these filters.")
    else:
        n=d.orders.sum()
        a,b,c,e=st.columns(4)
        a.metric("Delivered orders",f"{n:,.0f}")
        b.metric("Net GMV",f"₹{(d.gmv.sum()-d.refunds.sum())/1e6:,.2f}m")
        c.metric("Contribution / order",money(d.contribution.sum()/n))
        e.metric("On-time",pct(100*d.on_time.sum()/d.timed_orders.sum()))
        st.subheader("Daily contribution per order")
        trend=d.groupby(["date","period"])[["contribution","orders"]].sum()
        trend["Contribution / order"]=trend.contribution/trend.orders.replace(0,float("nan"))
        st.line_chart(trend["Contribution / order"].unstack("period"))
        st.subheader("City performance")
        city_data=d.groupby(["city","period"])[
            ["orders","gmv","refunds","contribution","on_time","timed_orders"]].sum()
        city_data["CM / order"]=city_data.contribution/city_data.orders.replace(0,float("nan"))
        city_data["Net GMV"]=city_data.gmv-city_data.refunds
        city_data["On-time %"]=100*city_data.on_time/city_data.timed_orders.replace(0,float("nan"))
        city_data["Refund %"]=100*city_data.refunds/city_data.gmv.replace(0,float("nan"))
        st.dataframe(city_data[["orders","Net GMV","CM / order","On-time %","Refund %"]].round(2),
                     use_container_width=True)
        st.caption("Rates are calculated from summed amounts and counts. Night costs include all enabled store-nights.")

with econ:
    st.subheader("Contribution bridge")
    st.write("Revenue follows the supplied cost sheet. Each component is shown per delivered order.")
    if not d.empty and d.orders.sum():
        bridge=d.groupby("period")[["orders","revenue","rider","packaging","store_cost","contribution"]].sum()
        for col in ["revenue","rider","packaging","store_cost","contribution"]:
            bridge[col]=bridge[col]/bridge.orders.replace(0,float("nan"))
        st.dataframe(bridge.rename(columns={"revenue":"Revenue / order","rider":"Rider / order",
            "packaging":"Packaging / order","store_cost":"Store / order",
            "contribution":"CM / order"}).round(2),use_container_width=True)
        st.subheader("Refund sensitivity")
        rate=load("refund_sensitivity.json")[0]["margin_rate"]
        sensitivity=d.groupby("period")[["orders","contribution","refunds"]].sum()
        denom=sensitivity.orders.replace(0,float("nan"))
        sensitivity["Cost-sheet CM / order"]=sensitivity.contribution/denom
        sensitivity["Margin haircut / order"]=(sensitivity.contribution-rate*sensitivity.refunds)/denom
        sensitivity["Full refund cash / order"]=(sensitivity.contribution-sensitivity.refunds)/denom
        st.dataframe(sensitivity[["Cost-sheet CM / order","Margin haircut / order",
                                 "Full refund cash / order"]].round(2),use_container_width=True)
        st.caption("Illustrative alternatives deduct either 22% of refunded GMV or the full refund cash. "
                   "They assume no additional fee reversal or recovery. Q06 retains the cost-sheet formula.")
    night=base[base.period=="night"]
    n=night.orders.sum()
    if n>0:
        fixed=night.store_cost.sum()
        variable=(night.revenue.sum()-night.rider.sum()-night.packaging.sum())/n
        st.subheader("Night cost sensitivity")
        st.caption("Uses the selected cities and dates, regardless of the order-period filter.")
        st.write(f"Current variable contribution is {money(variable)} per night order. "
                 f"Fixed store cost is {money(fixed/n)} per order.")
        left,right=st.columns(2)
        volume=left.slider("Night order volume change (%)",-30,100,0,5)
        savings=right.slider("Fixed store cost reduction (%)",0,50,0,5)
        uplift=st.slider("Extra retained revenue per order (INR)",-20,50,0,1)
        projected_n=n*(1+volume/100)
        projected_fixed=fixed*(1-savings/100)
        projected_variable=variable+uplift
        projected_cm=projected_variable-projected_fixed/projected_n
        x,y=st.columns(2)
        x.metric("Scenario CM / night order",money(projected_cm))
        y.metric("Break-even night orders",
                 f"{projected_fixed/projected_variable:,.0f}" if projected_variable>0 else "No finite break-even")
        st.caption("Illustrative scenario with unchanged variable costs and mix. Revenue uplift is retained revenue, "
                   "not a gross delivery fee. Demand response is unknown.")
    else:
        st.info("No night orders in the selected dates and cities.")

with experiment:
    exp=load("experiment.json")
    st.subheader("Free-delivery experiment")
    st.caption("Full launch cohort · all assigned users, including users with zero night orders")
    a,b,c=st.columns(3)
    a.metric("Free delivery",f"{exp['groups']['free_delivery']['mean']:.4f} orders / user")
    b.metric("Control",f"{exp['groups']['control']['mean']:.4f} orders / user")
    c.metric("Relative lift",pct(exp["lift_pct"]))
    lo,hi=exp["lift_ci95_pct"]
    st.write(f"**95% interval** {lo:.2f}% to {hi:.2f}% using the log-ratio delta method.")
    lo,hi=exp["bootstrap_ci95_pct"]
    st.write(f"User-level bootstrap check {lo:.2f}% to {hi:.2f}% "
             f"({exp['bootstrap_replicates']:,} resamples, fixed seed).")
    st.write(f"Sample-ratio check against 50:50 allocation · "
             f"χ² = {exp['srm_chi2']:.3f}, p = {exp['srm_p']:.3f}.")
    st.dataframe(pd.DataFrame(exp["groups"].values())[
        ["experiment_group","users","orders","mean"]].round(4),use_container_width=True)
    st.subheader("Exploratory city estimates")
    ec=pd.DataFrame(load("experiment_city.json"))
    st.vega_lite_chart(ec,{
      "layer":[
        {"mark":{"type":"rule","strokeWidth":3,"color":"#087a68"},
         "encoding":{"x":{"field":"ci95_low","type":"quantitative","title":"Lift (%)"},
                     "x2":{"field":"ci95_high"},"y":{"field":"city","type":"nominal","title":None}}},
        {"mark":{"type":"point","filled":True,"size":90,"color":"#14283f"},
         "encoding":{"x":{"field":"lift_pct","type":"quantitative"},
                     "y":{"field":"city","type":"nominal"},
                     "tooltip":[{"field":"city"},{"field":"lift_pct","format":".2f"},
                                {"field":"ci95_low","format":".2f"},{"field":"ci95_high","format":".2f"}]}}
      ]},use_container_width=True)
    st.dataframe(ec.round(2),use_container_width=True)
    st.caption("City is the registered customer city. Intervals are unadjusted exploratory estimates. "
               "They do not establish differences between cities. Order lift does not establish profit lift.")
    st.subheader("Contribution per assigned user")
    effect=load("experiment_contribution.json")
    st.dataframe(pd.DataFrame([{"Scope":k,**v} for k,v in effect.items()])[
        ["Scope","free_mean","control_mean","difference"]].round(2),use_container_width=True,hide_index=True)
    for k,v in effect.items():
        st.write(f"{k.title()} orders, free minus control · {money(v['difference'])} "
                 f"(95% interval {money(v['ci95'][0])} to {money(v['ci95'][1])}).")
    st.caption("Variable contribution excludes shared fixed store costs and any extra refund adjustment.")
    with st.expander("Experiment SQL and method"):
        st.code((ROOT/"sql/experiment_detail.sql").read_text(),language="sql")
        st.code((ROOT/"sql/experiment_city.sql").read_text(),language="sql")
        st.code((ROOT/"sql/experiment_contribution.sql").read_text(),language="sql")
        st.write(exp["method"])

with audit:
    st.subheader("Data-quality audit")
    st.dataframe(pd.DataFrame(load("quality.json")),use_container_width=True,hide_index=True)
    st.write("Timestamps with an explicit UTC offset were converted to IST. Naive timestamps were treated as IST. "
             "Deduplication uses order ID and prefers app records. Store IDs supply canonical city names. "
             "Refunds link to the original order by removing the -R suffix.")
    st.subheader("Service promise comparison")
    service=pd.DataFrame(load("service.json"))
    st.dataframe(service.round(2),use_container_width=True,hide_index=True)
    st.write("Night orders promise 15 minutes and day orders promise 10. On-time percentages therefore use "
             "different thresholds. Compare actual minutes or the same 10-minute threshold when assessing speed.")
    with st.expander("City spelling audit"):
        st.dataframe(pd.DataFrame(load("city_normalization.json")),use_container_width=True,hide_index=True)
        st.code((ROOT/"sql/city_normalization.sql").read_text(),language="sql")
    with st.expander("AI assistance and verification"):
        st.markdown((ROOT/"ai_judgment.md").read_text())
    with st.expander("Audit SQL"):
        st.code((ROOT/"sql/quality_audit.sql").read_text(),language="sql")
        st.code((ROOT/"sql/service_mix.sql").read_text(),language="sql")

with answers:
    st.subheader("Business answers and SQL")
    st.caption("Full-scope answers. Q01, Q10 and Q11 cover all raw weeks or the full cleaning process.")
    lines=[line for line in (ROOT/"answer_table.md").read_text().splitlines()
           if line.startswith("| ") and line[2:3].isdigit()]
    for line in lines:
        cells=[v.strip() for v in line.strip("|").split("|")]
        with st.expander(cells[0]):
            st.write(cells[1])
            key=f"Q{int(cells[0].split('.')[0]):02}"
            st.code((ROOT/"sql/answers"/f"{key}.sql").read_text(),language="sql")
