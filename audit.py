from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
DATA, OUT = ROOT / "data", ROOT / "outputs"
CHARTS = OUT / "charts"
OUT.mkdir(exist_ok=True)
CHARTS.mkdir(exist_ok=True)

# Place the original Task 3 CSV files in ./data before running.
ret = pd.read_csv(DATA / "qc_retests_aug_nov2026.csv")
ctrl = pd.read_csv(DATA / "lab_control_samples.csv")
analysers = pd.read_csv(DATA / "analysers.csv")
service = pd.read_csv(DATA / "analyser_service_log.csv")
vol = pd.read_csv(DATA / "centre_daily_volumes.csv")
rates = pd.read_csv(DATA / "payment_cycles.csv")

for c in ["collected_at", "tested_at"]:
    ret[c] = pd.to_datetime(ret[c])
ctrl["test_date"] = pd.to_datetime(ctrl["test_date"])
vol["date"] = pd.to_datetime(vol["date"])
rates["start_date"] = pd.to_datetime(rates["start_date"])
rates["end_date"] = pd.to_datetime(rates["end_date"])

# Daily lab control validity is measure-specific.
ctrl["fat_ok"] = ctrl.measured_fat.between(3.95, 4.05)
ctrl["snf_ok"] = ctrl.measured_snf.between(8.42, 8.58)
flags = ctrl.groupby(["test_date", "technician"]).agg(
    fat_ok=("fat_ok", "all"), snf_ok=("snf_ok", "all")
).reset_index()
ret["test_date"] = ret.tested_at.dt.normalize()
ret = ret.merge(flags, left_on=["test_date", "lab_tech"],
                right_on=["test_date", "technician"], how="left")
base = ((ret.tested_at - ret.collected_at) <= pd.Timedelta(hours=24)) & (ret.sample_temp_c <= 8)
ret["fat_valid"] = base & ret.fat_ok.fillna(False) & ret.lab_fat.notna() & (ret.lab_fat <= 15)
ret["snf_valid"] = base & ret.snf_ok.fillna(False) & ret.lab_snf.notna() & (ret.lab_snf <= 15)
ret["fat_diff"] = ret.centre_fat - ret.lab_fat
ret["snf_diff"] = ret.centre_snf - ret.lab_snf
ret["day"] = ret.collected_at.dt.date

def metrics(x, spread):
    x = pd.Series(x).dropna()
    n = len(x)
    if not n:
        return [0] + [np.nan] * 6
    mean, sd = x.mean(), x.std(ddof=1)
    ci = 1.96 * sd / np.sqrt(n)
    loa = 1.96 * sd
    return [n, mean, mean-ci, mean+ci, mean-loa, mean+loa, (x.abs() <= spread).mean()*100]

periods = {
    "Aug": ("2026-08-01", "2026-08-31"),
    "Sep": ("2026-09-01", "2026-09-30"),
    "Oct": ("2026-10-01", "2026-10-31"),
    "Last4w": ("2026-11-02", "2026-11-29")
}
score_rows, period_rows = [], []
for aid in sorted(analysers.analyser_id):
    fails = []
    vals = {}
    for period, (start, end) in periods.items():
        d = ret[(ret.analyser_id == aid) & ret.day.between(pd.Timestamp(start).date(), pd.Timestamp(end).date())]
        for measure, valid, diff, spread, bias_limit in [
            ("fat", "fat_valid", "fat_diff", .30, .10),
            ("snf", "snf_valid", "snf_diff", .40, .15)
        ]:
            m = metrics(d.loc[d[valid], diff], spread)
            vals[(period, measure)] = m
            period_rows.append([aid, period, measure, *m])
            if not (abs(m[1]) <= bias_limit and m[6] >= 95):
                fails.append(period)
    f, s = vals[("Last4w", "fat")], vals[("Last4w", "snf")]
    months = ";".join(sorted(set(fails) - {"Last4w"})) or "None"
    status = "FAIL" if "Last4w" in fails else ("WATCH" if fails else "PASS")
    score_rows.append([aid, int(f[0]), *f[1:6], f[6], int(s[0]), *s[1:6], s[6], months, status])

cols = ["analyser_id","fat_n_last4w","fat_bias_last4w","fat_bias_ci95_low","fat_bias_ci95_high",
        "fat_loa_low","fat_loa_high","fat_pct_within_0_30","snf_n_last4w","snf_bias_last4w",
        "snf_bias_ci95_low","snf_bias_ci95_high","snf_loa_low","snf_loa_high",
        "snf_pct_within_0_40","months_failed","status"]
score = pd.DataFrame(score_rows, columns=cols).merge(
    analysers[["analyser_id","centre_code"]], on="analyser_id"
)
score["note"] = score.analyser_id.map({
    "A05":"Buffalo fat bias after 14 Sep firmware v3.2 update; cow readings near zero.",
    "A09":"Fat/SNF spread failed Sep/Oct; tubing replaced 5 Sep and chamber cleaned 24 Oct.",
    "A12":"SNF bias increased; Sep/Oct/Nov calibrations postponed."
}).fillna("Meets protocol limits in required periods.")
score.to_csv(OUT / "analyser_scorecard.csv", index=False)
pd.DataFrame(period_rows, columns=["analyser_id","period","measure","n","bias","ci_low","ci_high","loa_low","loa_high","pct_within"]).to_csv(OUT/"period_metrics.csv",index=False)

# Independent exclusion summary (counts can overlap).
ex = pd.DataFrame([
 ["Tested >24h after collection", int(((ret.tested_at-ret.collected_at)>pd.Timedelta(hours=24)).sum()), int(((ret.tested_at-ret.collected_at)>pd.Timedelta(hours=24)).sum())],
 ["Sample temperature >8.0 C", int((ret.sample_temp_c>8).sum()), int((ret.sample_temp_c>8).sum())],
 ["Failed technician/date fat control", int((base & ~ret.fat_ok.fillna(False)).sum()), 0],
 ["Failed technician/date SNF control", 0, int((base & ~ret.snf_ok.fillna(False)).sum())],
 ["Impossible lab value >15", int((ret.lab_fat>15).sum()), int((ret.lab_snf>15).sum())]
], columns=["reason","fat_invalid_rows","snf_invalid_rows"])
ex.to_csv(OUT/"exclusions.csv",index=False)

# Technician daily-control summary.
ctrl["fat_error"] = ctrl.measured_fat - ctrl.certified_fat
ctrl["snf_error"] = ctrl.measured_snf - ctrl.certified_snf
cs = ctrl.groupby("technician").agg(
    days_tested=("test_date","count"), fat_mean_error=("fat_error","mean"),
    fat_outside_tolerance=("fat_ok",lambda x:int((~x).sum())),
    snf_mean_error=("snf_error","mean"),
    snf_outside_tolerance=("snf_ok",lambda x:int((~x).sum()))
).reset_index()
cs.to_csv(OUT/"lab_control_summary.csv",index=False)

# Weekly trends and charted service markers for all non-PASS analysers.
weekly_all = []
for measure, valid, diff in [("fat","fat_valid","fat_diff"),("snf","snf_valid","snf_diff")]:
    d = ret[ret[valid]].copy()
    d["week"] = d.collected_at.dt.to_period("W-SUN").apply(lambda p:p.start_time)
    g = d.groupby(["analyser_id","week"])[diff].agg(["count","mean","std"]).reset_index()
    g["measure"] = measure
    weekly_all.append(g)
pd.concat(weekly_all).to_csv(OUT/"weekly_trends.csv",index=False)

marks = {
 "A05":[("2026-09-14","Firmware v3.2")],
 "A09":[("2026-09-05","Tubing replaced"),("2026-10-24","Chamber cleaned")],
 "A12":[("2026-09-10","Calibration postponed"),("2026-10-08","Calibration postponed"),("2026-11-05","Calibration postponed")]
}
for aid, measure in [("A05","fat"),("A09","fat"),("A09","snf"),("A12","snf")]:
    valid, diff = measure+"_valid", measure+"_diff"
    d = ret[(ret.analyser_id==aid)&ret[valid]].copy()
    d["week"] = d.collected_at.dt.to_period("W-SUN").apply(lambda p:p.start_time)
    fig, ax = plt.subplots(figsize=(10,5))
    for species, part in d.groupby("species"):
        g = part.groupby("week")[diff].mean()
        ax.plot(g.index,g.values,marker="o",label=species)
    lim = .10 if measure=="fat" else .15
    ax.axhline(0,color="black",lw=.8)
    ax.axhspan(-lim,lim,alpha=.12,label=f"bias limit ±{lim}")
    for date,label in marks[aid]:
        dt=pd.Timestamp(date); ax.axvline(dt,ls="--",lw=1)
        ax.text(dt,.98,label,rotation=90,va="top",ha="right",transform=ax.get_xaxis_transform(),fontsize=8)
    ax.set(title=f"{aid} {measure.upper()} weekly mean difference (centre − lab)",
           xlabel="Collection week",ylabel="Difference (percentage points)")
    ax.grid(alpha=.25); ax.legend(); fig.autofmt_xdate(); fig.tight_layout()
    fig.savefig(CHARTS/f"{aid}_{measure}_weekly.svg"); plt.close(fig)

# Payment impact using fault periods and 10-day rates.
v = vol.merge(analysers[["centre_code","analyser_id"]],on="centre_code")
v["fat_rate"],v["snf_rate"]=np.nan,np.nan
for _,r in rates.iterrows():
    m=v.date.between(r.start_date,r.end_date)
    v.loc[m,"fat_rate"]=r.fat_rate_inr_per_kg
    v.loc[m,"snf_rate"]=r.snf_rate_inr_per_kg
faults=[
 ("A05","fat","buffalo","2026-09-14","2026-11-29"),
 ("A09","fat","all","2026-09-07","2026-10-25"),
 ("A09","snf","all","2026-09-07","2026-10-25"),
 ("A12","snf","all","2026-10-12","2026-11-29")
]
imp=[]
for aid,measure,species,start,end in faults:
    start,end=pd.Timestamp(start),pd.Timestamp(end)
    valid,diff=("fat_valid","fat_diff") if measure=="fat" else ("snf_valid","snf_diff")
    q=ret[(ret.analyser_id==aid)&ret[valid]&ret.collected_at.between(start,end)]
    if species!="all": q=q[q.species==species]
    bias=q[diff].mean()
    spp=sorted(v[(v.analyser_id==aid)&v.date.between(start,end)].species.unique()) if species=="all" else [species]
    for sp in spp:
        milk=v[(v.analyser_id==aid)&(v.species==sp)&v.date.between(start,end)]
        rate="fat_rate" if measure=="fat" else "snf_rate"
        inr=(milk.litres*1.03*(bias/100)*milk[rate]).sum()
        imp.append([aid,measure,sp,start.date(),end.date(),milk.litres.sum(),bias,inr,
                    "Farmers overpaid" if inr>0 else "Farmers underpaid",
                    "Mean-bias exposure estimate; A09 is a spread fault so its signed net is provisional."])
pd.DataFrame(imp,columns=["analyser_id","measure","species","fault_start","fault_end","litres_affected","bias_used","estimated_inr","direction","note"]).to_csv(OUT/"payment_impact.csv",index=False)

print("Completed:", score.status.value_counts().to_dict())
print("Valid fat:",int(ret.fat_valid.sum()),"Valid SNF:",int(ret.snf_valid.sum()))
