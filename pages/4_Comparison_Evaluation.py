import streamlit as st
import pandas as pd
from src.dashboard_utils import csv_bytes
from src.utils import ensure_results_dir, utc_timestamp_slug
st.set_page_config(page_title="Comparison & Evaluation", layout="wide")
st.title("📊 Comparison & Evaluation")
st.write("Trang so sánh các kết quả đã chạy và lưu trong session hiện tại.")
real=st.session_state.get("real_result"); synth=st.session_state.get("synthetic_results")
if not real and synth is None:
    st.info("Hãy chạy Real Data Simulation và/hoặc Synthetic Simulation trước, sau đó quay lại đây.")
else:
    rows=[]
    if real:
        r=real["result"]; m=real["metrics"]; p=m["participation"]; v=m["voting_power"]
        rows.append({"Dataset":"Real observed sample simulation","Agents":r["total_agents"],"Participation rate":p["participation_rate"],"HHI":v["hhi"],"Gini":v["gini"],"Effective voters":v["effective_voters"],"Top 1% share":v["top1_share"],"Top 5% share":v["top5_share"],"Top 10% share":v["top10_share"]})
    if synth is not None:
        s=st.session_state.get("synthetic_config",{}); avg=synth.mean(numeric_only=True)
        rows.append({"Dataset":f"Synthetic: {s.get('scenario','scenario')} (mean)","Agents":int(avg.get("agents",0)),"Participation rate":avg.get("participation_rate"),"HHI":avg.get("hhi"),"Gini":avg.get("gini"),"Effective voters":avg.get("effective_voters"),"Top 1% share":avg.get("top1_share"),"Top 5% share":avg.get("top5_share"),"Top 10% share":avg.get("top10_share")})
    compare=pd.DataFrame(rows); st.subheader("Summary table"); st.dataframe(compare,width="stretch")
    st.caption("Real and synthetic populations have different sampling frames and assumptions. Direct comparison is exploratory, not a validation claim.")
    if len(compare)>1:
        st.subheader("Metric comparison"); st.bar_chart(compare.set_index("Dataset")[["Participation rate","HHI","Gini","Top 10% share"]])
    st.download_button("Export comparison CSV",csv_bytes(compare),"dao_comparison.csv","text/csv")
    if st.button("Save comparison to project results"):
        path=ensure_results_dir()/f"comparison_{utc_timestamp_slug()}.csv"
        compare.to_csv(path,index=False,encoding="utf-8-sig")
        st.success(f"Saved: {path}")
if "scenario_sweep_results" in st.session_state:
    st.subheader("Baseline vs. synthetic scenarios")
    sweep=st.session_state["scenario_sweep_results"]
    st.dataframe(sweep,width="stretch")
    st.bar_chart(sweep.set_index("Scenario")[["hhi_mean","gini_mean","top10_share_mean","participation_rate_mean"]])
    st.download_button("Download scenario sweep",csv_bytes(sweep),"scenario_comparison.csv","text/csv")

if "synthetic_results" in st.session_state:
    st.subheader("Synthetic run distribution")
    sr=st.session_state["synthetic_results"]
    st.dataframe(sr.describe().T,width="stretch")
