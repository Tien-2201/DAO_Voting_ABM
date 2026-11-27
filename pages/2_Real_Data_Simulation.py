import streamlit as st
import pandas as pd
import json
from src.dashboard_utils import load_processed, run_real, csv_bytes, ensure_data_in_ui
from src.simulation_runner import run_multiple_proposals, save_real_result, save_batch_results
st.set_page_config(page_title="Real Data Simulation", layout="wide")
st.title("🧪 Real Data Simulation")
ensure_data_in_ui()
try:
    _, processed, _, profiles = load_processed()
    proposals=processed["proposals"]
    ids=proposals.proposal_id_norm.tolist()
    selected=st.selectbox("Select proposal",ids,format_func=lambda x: str(proposals.loc[proposals.proposal_id_norm==x,"title"].iloc[0]))
    row=proposals.loc[proposals.proposal_id_norm==selected].iloc[0]
    st.write(f"**Proposal ID:** `{selected}`  •  **Historical votes:** {row.get('votes_count','N/A')}  •  **Choices:** {row.get('choices_parsed')}")
    seed=st.number_input("Random seed",min_value=0,max_value=2**31-1,value=42,step=1)
    if st.button("Run simulation",type="primary"):
        with st.spinner("Running model..."):
            result, metrics, raw, agent_profiles=run_real(selected,int(seed))
        st.session_state["real_result"]={"result":result,"metrics":metrics}
        st.session_state["real_saved_files"]=save_real_result(result,metrics)
        st.success("Simulation complete and saved to data/results.")
    if "real_result" in st.session_state:
        result=st.session_state["real_result"]["result"]; metrics=st.session_state["real_result"]["metrics"]
        p=metrics["participation"]; v=metrics["voting_power"]
        cols=st.columns(4); cols[0].metric("Observed VP wallets",p["agents_with_observed_vp"]); cols[1].metric("Participated",p["participated_count"]); cols[2].metric("Participation rate",f"{p['participation_rate']:.1%}"); cols[3].metric("Participating VP share",f"{result['participating_vp_share']:.1%}")
        st.subheader("Concentration among simulated participants")
        metric_names={"hhi":"HHI","gini":"Gini","effective_voters":"Effective voters","largest_holder_share":"Largest holder share","top1_share":"Top 1% share","top5_share":"Top 5% share","top10_share":"Top 10% share"}
        st.dataframe(pd.DataFrame([{"Metric":label,"Value":v.get(key)} for key,label in metric_names.items()]),width="stretch")
        st.caption("Top 1/5/10% metrics use ceil(percent × participant count). HHI/Gini and shares describe participants only, not all DAO electorate.")
        st.subheader("Simulated participation")
        st.bar_chart(pd.DataFrame({"Participated": [p["participated_count"]],"Did not participate":[p["nonparticipated_count"]]},index=[result["proposal_id"]]))
        st.subheader("Historical choice reference")
        choice_table=pd.DataFrame([{"Choice":name,"Vote count":d["vote_count"],"Vote share":metrics["choices"].get(name,{}).get("vote_share",0),
                                  "Voting Power":d["total_voting_power"],"VP share":metrics["choices"].get(name,{}).get("voting_power_share",0)}
                                 for name,d in result["choice_results"].items()])
        st.dataframe(choice_table,width="stretch")
        if not choice_table.empty: st.caption("Historical choice is shown only when the stored choice can be mapped to a single scalar code. Structured JSON choice maps are preserved but not collapsed into a single label.")
        if not choice_table.empty:
            left,right=st.columns(2)
            left.bar_chart(choice_table.set_index("Choice")[["Vote count"]])
            right.bar_chart(choice_table.set_index("Choice")[["Voting Power"]])
        st.subheader("Voting Power distribution")
        votes=pd.DataFrame(result["votes"]); votes=votes[votes.participated].sort_values("voting_power",ascending=False)
        st.dataframe(votes.head(50),width="stretch")
        st.download_button("Export vote-level results",csv_bytes(pd.DataFrame(result["votes"])),"real_simulation_votes.csv","text/csv")
        st.download_button("Export simulation JSON",json.dumps({"simulation":result,"metrics":metrics},indent=2,default=str),"real_simulation_result.json","application/json")
        if st.session_state.get("real_saved_files"): st.caption("Saved files: " + " • ".join(st.session_state["real_saved_files"]))
    st.divider()
    st.subheader("Multiple-proposal batch simulation")
    selected_many=st.multiselect("Choose proposals for batch",ids,format_func=lambda x: str(proposals.loc[proposals.proposal_id_norm==x,"title"].iloc[0]))
    batch_runs=st.slider("Runs per selected proposal",1,10,1)
    batch_seed=st.number_input("Batch seed",min_value=0,max_value=2**31-1,value=123,step=1,key="batch_seed")
    if st.button("Run batch simulation",disabled=not selected_many):
        with st.spinner("Batch processing selected proposals..."):
            batch_results, batch_failures=run_multiple_proposals(profiles,processed["proposals"],selected_many,int(batch_runs),int(batch_seed))
        st.session_state["real_batch_results"]=batch_results; st.session_state["real_batch_failures"]=batch_failures
        st.session_state["real_batch_saved_file"]=save_batch_results(batch_results,batch_failures)
        st.success(f"Batch completed: {len(batch_results)} successful run(s), {len(batch_failures)} failure(s).")
    if "real_batch_results" in st.session_state:
        st.dataframe(st.session_state["real_batch_results"],width="stretch")
        st.download_button("Export batch summary CSV",csv_bytes(st.session_state["real_batch_results"]),"real_proposal_batch.csv","text/csv")
        if st.session_state.get("real_batch_saved_file"): st.caption("Saved: " + st.session_state["real_batch_saved_file"])
        if st.session_state.get("real_batch_failures"):
            st.warning("Some Proposal runs failed:")
            st.dataframe(pd.DataFrame(st.session_state["real_batch_failures"]),width="stretch")
except Exception as e:
    st.error(f"Simulation unavailable: {e}")
