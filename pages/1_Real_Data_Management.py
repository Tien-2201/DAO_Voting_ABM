import streamlit as st
import pandas as pd
from src.data_loader import load_uniswap_dataset
from src.data_processor import process_dataset
from src.calibration import calibrate_participation
from src.agent_profiles import build_agent_profiles
from src.data_validator import validate_dataset
from src.dashboard_utils import csv_bytes, ensure_data_in_ui, refresh_from_snapshot
from src import data_fetcher
st.set_page_config(page_title="Real Data Management", layout="wide")
st.title("📂 Real Data Management")
ensure_data_in_ui()
try:
    raw = load_uniswap_dataset()
    report = validate_dataset(raw)
    votes, proposals, agents = raw["votes"], raw["proposals"], raw["agent_profiles"]
    dao_name=str(proposals.dao_id.iloc[0]) if "dao_id" in proposals.columns and len(proposals) else "Unknown"
    a,b,c,d=st.columns(4)
    a.metric("Proposals", f"{len(proposals):,}"); b.metric("Vote records", f"{len(votes):,}"); c.metric("Observed wallets", f"{agents.voter.nunique():,}"); d.metric("DAO", dao_name)
    info = data_fetcher.read_source_info()
    st.caption("Nguồn: " + (f"Snapshot space `{info.get('space')}`, tải lúc {info.get('fetched_at_utc')} (UTC)" if info else "dữ liệu mẫu có sẵn / không rõ"))
    with st.expander("🔄 Tải lại dữ liệu từ Uniswap (Snapshot)"):
        n_props = st.number_input("Số proposal đã đóng gần nhất cần lấy", min_value=5, max_value=100, value=data_fetcher.DEFAULT_PROPOSAL_COUNT, step=5)
        st.caption("Dữ liệu cũ trong data/real/uniswap_governance/ chỉ bị ghi đè khi tải thành công.")
        if st.button("Tải lại từ Snapshot", type="primary"):
            try:
                s = refresh_from_snapshot(int(n_props))
                st.success(f"Đã tải {s['proposal_rows']} proposal, {s['vote_rows']:,} votes, {s['unique_voters']:,} ví.")
                st.rerun()
            except Exception as exc:
                st.error(f"Tải thất bại, giữ nguyên dữ liệu cũ: {exc}")
    st.subheader("Dataset overview")
    st.write("Local source directory: `data/real/uniswap_governance/`")
    st.dataframe(pd.DataFrame([{"Table":k,"Rows":len(v),"Columns":len(v.columns)} for k,v in raw.items() if isinstance(v,pd.DataFrame)]),width="stretch")
    st.subheader("Data quality report")
    for category,label in [("errors","Errors"),("warnings","Warnings"),("info","Information")]:
        items=report.get(category,[])
        if items:
            st.markdown(f"**{label} ({len(items)})**")
            for item in items: st.write("- "+item)
        else: st.success(f"{label}: none")
    if report["errors"]:
        st.error("Pipeline/calibration stopped because the dataset has validation errors.")
        st.stop()
    processed=process_dataset(raw); calibrated=calibrate_participation(processed); profiles=build_agent_profiles(processed,calibrated)
    st.subheader("Proposal browser & details")
    st.dataframe(proposals[["proposal_id","title","state","votes_count"]],width="stretch")
    proposal_id=st.selectbox("Proposal details",processed["proposals"].proposal_id_norm.tolist(),format_func=lambda pid: str(processed["proposals"].loc[processed["proposals"].proposal_id_norm==pid,"title"].iloc[0]))
    proposal=processed["proposals"].loc[processed["proposals"].proposal_id_norm==proposal_id].iloc[0]
    st.write({"Proposal ID":proposal.get("proposal_id"),"State":proposal.get("state"),"Historical vote count":proposal.get("votes_count"),"Choices":proposal.get("choices_parsed"),"Start":proposal.get("start"),"End":proposal.get("end")})
    proposal_votes=processed["votes"].loc[processed["votes"].proposal_id_norm==proposal_id]
    st.write(f"Vote records for this Proposal: {len(proposal_votes):,}")
    st.dataframe(proposal_votes[[c for c in ["voter","voting_power","choice","created","vp_state"] if c in proposal_votes.columns]].head(100),width="stretch")
    st.download_button("Export selected Proposal votes",csv_bytes(proposal_votes),"proposal_votes.csv","text/csv")
    st.subheader("Agent profiles")
    search_wallet=st.text_input("Filter wallet address",placeholder="Search wallet (partial address)")
    group_options=["All"]+sorted(profiles.participation_group.dropna().astype(str).unique().tolist())
    selected_group=st.selectbox("Participation group",group_options)
    view_profiles=profiles.drop(columns=["vote_history"],errors="ignore")
    if search_wallet: view_profiles=view_profiles[view_profiles.voter.astype(str).str.contains(search_wallet,case=False,na=False)]
    if selected_group!="All": view_profiles=view_profiles[view_profiles.participation_group==selected_group]
    st.dataframe(view_profiles,width="stretch")
    st.download_button("Download filtered agent profiles CSV",csv_bytes(view_profiles),"agent_profiles_export.csv","text/csv")
    st.subheader("Participation calibration")
    st.caption("Observed frequency across proposals included in this dataset; not an electorate-eligibility-adjusted probability.")
    c1,c2,c3=st.columns(3); c1.metric("Mean frequency",f"{calibrated.observed_participation_rate.mean():.2%}"); c2.metric("Median frequency",f"{calibrated.observed_participation_rate.median():.2%}"); c3.metric("Profile/vote-count mismatches",int((~calibrated.proposal_count_matches_votes).sum()))
    st.bar_chart(calibrated.participation_group.value_counts())
    st.dataframe(calibrated.head(100),width="stretch")
    st.download_button("Export calibrated profiles",csv_bytes(calibrated),"calibrated_profiles.csv","text/csv")
except Exception as e:
    st.error(f"Unable to load local dataset: {e}")
