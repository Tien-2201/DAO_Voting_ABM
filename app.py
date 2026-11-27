import streamlit as st
from src.dashboard_utils import ensure_data_in_ui
st.set_page_config(page_title="DAO Voting ABM", page_icon="🗳️", layout="wide")
st.markdown("""<style>
body { background:#f6f8fb; } .block-container {padding-top:1.7rem;} div[data-testid='stMetric'] {background:#fff;border:1px solid #e7eaf0;padding:14px;border-radius:12px;}
</style>""", unsafe_allow_html=True)
st.title("🗳️ DAO Voting ABM")
ensure_data_in_ui()   # first launch: download Uniswap data from Snapshot into data/real/uniswap_governance/
st.caption("Agent-Based Modeling • Uniswap Governance observed data • Synthetic scenarios")
st.markdown("### Research objective")
st.write("Phân tích tác động của mức tham gia, quy mô cộng đồng và phân phối Voting Power đến mức độ tập trung quyền biểu quyết. Mô hình không dự đoán Proposal được thông qua hay lựa chọn For/Against.")
col1,col2,col3=st.columns(3)
with col1: st.info("**Observed data**\n\nDataset local Uniswap Governance, wallet/proposal vote history.")
with col2: st.info("**ABM mechanism**\n\nParticipation decision stochastic theo propensity proxy và random seed.")
with col3: st.info("**Concentration metrics**\n\nHHI, Gini, Effective Voters, Top 1% / 5% / 10% share.")
st.markdown("### Dashboard navigation")
st.write("Dùng menu trang ở thanh bên để mở các phần:")
for title,desc in [("Real Data Management","Kiểm tra dataset, chất lượng dữ liệu, agent profiles và calibration."),("Real Data Simulation","Chọn Proposal và mô phỏng tham gia trên Voting Power quan sát theo Proposal."),("Synthetic Simulation","Tạo quần thể giả định, chạy kịch bản và Monte Carlo nhiều lần."),("Comparison & Evaluation","So sánh kết quả real/synthetic, baseline/scenario và exports.")]:
    st.markdown(f"**{title}** — {desc}")
try:
    from src.data_loader import load_uniswap_dataset
    from src.data_fetcher import read_source_info
    _d = load_uniswap_dataset(); _src = read_source_info()
    st.success(f"Dữ liệu hiện có: {len(_d['proposals'])} proposal • {len(_d['votes']):,} votes • {_d['agent_profiles'].voter.nunique():,} ví"
               + (f" • tải lúc {_src['fetched_at_utc']} (UTC)" if _src.get("fetched_at_utc") else " • (dữ liệu mẫu có sẵn)")
               + ". Muốn tải lại từ Uniswap: vào trang **Real Data Management**.")
except Exception as _e:
    st.error(f"Không đọc được dữ liệu: {_e}")
st.warning("Các ví trong dataset chỉ là tập wallet quan sát được, không đại diện đầy đủ toàn bộ electorate. Participation propensity là proxy từ lịch sử tham gia trên Proposal được quan sát.")
