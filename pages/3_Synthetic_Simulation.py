import streamlit as st
import pandas as pd
from src.scenarios import generate_synthetic_agents, apply_scenario
from src.scenarios import run_synthetic_monte_carlo, save_synthetic_results, save_scenario_sweep
from src.dashboard_utils import csv_bytes
st.set_page_config(page_title="Synthetic Simulation", layout="wide")
st.title("🧬 Synthetic Simulation")
st.caption("Synthetic values are assumptions and are not observed governance data.")
with st.sidebar:
    st.header("Population design")
    n=st.slider("Agent population",100,10000,1000,step=100)
    dist=st.selectbox("Voting Power distribution",["uniform","skewed","power-law-like"])
    concentration=st.slider("Concentration shock (VP mass assigned to one whale)",0.0,0.95,0.20,0.05)
    participation=st.slider("Average participation propensity",0.0,1.0,0.40,0.05)
    inequality=st.slider("Participation group inequality",0.0,1.0,0.35,0.05)
    groups=st.slider("Agent groups",1,6,3)
    scenario=st.selectbox("Scenario",["Baseline","Voting Power Concentration","Participation Inequality","Community Growth","Combined Shock"])
    runs=st.slider("Monte Carlo runs",1,100,20)
    seed=st.number_input("Seed",min_value=0,max_value=2**31-1,value=42,step=1)
if st.button("Generate and run",type="primary"):
    with st.spinner("Simulating multiple stochastic runs..."):
        base=generate_synthetic_agents(n,dist,concentration,participation,inequality,groups,int(seed))
        pop=apply_scenario(base,scenario)
        result=run_synthetic_monte_carlo(pop,int(runs),int(seed))
    config={"scenario":scenario,"seed":int(seed),"runs":int(runs),"population_size":len(pop),"vp_distribution":dist,"whale_concentration_share":concentration,"mean_participation_propensity":participation,"group_inequality":inequality,"groups":groups}
    st.session_state["synthetic_results"]=result; st.session_state["synthetic_population"]=pop; st.session_state["synthetic_config"]=config
    st.session_state["synthetic_saved_files"]=save_synthetic_results(result,pop,config)
    st.success("Monte Carlo complete")

with st.expander("Scenario sweep — compare all five scenarios"):
    sweep_runs=st.slider("Runs per scenario",1,50,10,key="scenario_sweep_runs")
    if st.button("Run scenario sweep"):
        with st.spinner("Comparing scenarios..."):
            base_pop=generate_synthetic_agents(n,dist,concentration,participation,inequality,groups,int(seed))
            scenario_names=["Baseline","Voting Power Concentration","Participation Inequality","Community Growth","Combined Shock"]
            sweep=[]
            for sc_name in scenario_names:
                scenario_pop=apply_scenario(base_pop,sc_name)
                scenario_df=run_synthetic_monte_carlo(scenario_pop,int(sweep_runs),int(seed))
                row={"Scenario":sc_name,"Population":len(scenario_pop)}
                for metric_name in ["participation_rate","hhi","gini","effective_voters","top10_share"]:
                    values=scenario_df[metric_name].dropna()
                    mean=values.mean() if len(values) else None
                    sd=values.std(ddof=1) if len(values)>1 else 0.0
                    ci=1.96*sd/(len(values)**0.5) if len(values)>1 else 0.0
                    row[metric_name+"_mean"]=mean
                    row[metric_name+"_sd"]=sd
                    row[metric_name+"_ci95_lower"]=mean-ci if mean is not None else None
                    row[metric_name+"_ci95_upper"]=mean+ci if mean is not None else None
                sweep.append(row)
        st.session_state["scenario_sweep_results"]=pd.DataFrame(sweep)
        st.session_state["scenario_sweep_saved_file"]=save_scenario_sweep(st.session_state["scenario_sweep_results"])
        st.success("Scenario sweep finished")
if "scenario_sweep_results" in st.session_state:
    st.subheader("Scenario sweep result")
    st.dataframe(st.session_state["scenario_sweep_results"],width="stretch")
    st.download_button("Export scenario sweep CSV",csv_bytes(st.session_state["scenario_sweep_results"]),"synthetic_scenario_sweep.csv","text/csv")
    if st.session_state.get("scenario_sweep_saved_file"): st.caption("Saved: " + st.session_state["scenario_sweep_saved_file"])

if "synthetic_results" in st.session_state:
    result=st.session_state["synthetic_results"]; cfg=st.session_state["synthetic_config"]
    st.subheader(f"Scenario: {cfg['scenario']} • {cfg['runs']} runs")
    summary=result.drop(columns=["run","seed"]).agg(["mean","std","min","max"]).T.rename(columns={"mean":"Mean","std":"SD","min":"Min","max":"Max"})
    if len(result)>1:
        summary["95% CI Lower"]=summary["Mean"]-1.96*summary["SD"]/(len(result)**0.5)
        summary["95% CI Upper"]=summary["Mean"]+1.96*summary["SD"]/(len(result)**0.5)
    st.dataframe(summary,width="stretch")
    st.subheader("Participation rate by run"); st.line_chart(result.set_index("run")["participation_rate"])
    st.subheader("Concentration metrics by run"); st.line_chart(result.set_index("run")[["hhi","gini","effective_voters","top10_share"]])
    st.download_button("Export run-level metrics CSV",csv_bytes(result),"synthetic_monte_carlo.csv","text/csv")
    st.download_button("Export generated population CSV",csv_bytes(st.session_state["synthetic_population"]),"synthetic_agents.csv","text/csv")
    if st.session_state.get("synthetic_saved_files"): st.caption("Saved files: " + " • ".join(st.session_state["synthetic_saved_files"]))
