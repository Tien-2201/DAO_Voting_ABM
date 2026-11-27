"""Shared helpers for Streamlit pages."""
import pandas as pd
from src import data_loader
from src.data_loader import load_uniswap_dataset
from src.data_validator import validate_dataset
from src.data_processor import process_dataset
from src.calibration import calibrate_participation
from src.agent_profiles import build_agent_profiles
from src.environment import DAOEnvironment
from src.agents import create_agents
from src.model import DAOModel
from src.metrics import calculate_all_metrics

_CACHE = {}


def _signature():
    """Changes whenever the local dataset files change (e.g. after a refresh from Snapshot)."""
    sig = [str(data_loader.DATA_DIR)]
    for name in ("votes.csv", "proposals.csv", "agent_profiles.csv"):
        try:
            st = (data_loader.DATA_DIR / name).stat()
            sig.append((st.st_mtime_ns, st.st_size))
        except OSError:
            sig.append(None)
    return tuple(sig)


def clear_cache():
    _CACHE.clear()


def load_processed():
    sig = _signature()
    if _CACHE.get("sig") != sig:
        raw = load_uniswap_dataset()
        quality = validate_dataset(raw)
        if quality["errors"]:
            raise ValueError("Dataset validation errors: " + "; ".join(quality["errors"]))
        processed = process_dataset(raw)
        calibrated = calibrate_participation(processed)
        profiles = build_agent_profiles(processed, calibrated)
        _CACHE.update(sig=sig, value=(raw, processed, calibrated, profiles))
    return _CACHE["value"]


def run_real(proposal_id, seed=42):
    raw, processed, calibrated, profiles = load_processed()
    agents = create_agents(profiles)
    env = DAOEnvironment(processed["proposals"])
    model = DAOModel(agents, env, random_seed=int(seed))
    result = model.run_proposal(proposal_id)
    return result, calculate_all_metrics(result), raw, profiles


def csv_bytes(df):
    return df.to_csv(index=False).encode("utf-8-sig")


# ---------------------------------------------------------------- data download gate (Streamlit)
def refresh_from_snapshot(proposal_count=None):
    """Download fresh data from Snapshot with a progress bar. Raises on failure (existing data stays intact)."""
    import streamlit as st
    from src import data_fetcher
    bar = st.progress(0.0, text="Đang kết nối Snapshot ...")
    try:
        summary = data_fetcher.fetch_and_save(
            proposal_count=proposal_count or data_fetcher.DEFAULT_PROPOSAL_COUNT,
            progress=lambda frac, msg: bar.progress(min(max(frac, 0.0), 1.0), text=msg))
    finally:
        bar.empty()
    clear_cache()
    return summary


def ensure_data_in_ui():
    """Call at the top of a page: if no local dataset exists yet, download it from Uniswap (Snapshot)."""
    import streamlit as st
    from src import data_fetcher
    if data_fetcher.core_files_present():
        return
    st.info("Chưa có dữ liệu local — đang tải dữ liệu Uniswap Governance từ Snapshot (chỉ cần làm lần đầu).")
    try:
        summary = refresh_from_snapshot()
    except Exception as exc:
        st.error(f"Không tải được dữ liệu từ Snapshot: {exc}")
        st.caption("Kiểm tra kết nối Internet, hoặc đặt biến môi trường SNAPSHOT_API_KEY nếu bị giới hạn tốc độ.")
        c1, c2 = st.columns(2)
        c1.button("🔁 Thử lại")
        if c2.button("📦 Dùng dữ liệu mẫu có sẵn (offline)"):
            data_fetcher.use_bundled_sample()
            clear_cache()
            st.rerun()
        st.stop()
    st.success(f"Đã tải xong: {summary['proposal_rows']} proposal, {summary['vote_rows']:,} votes, "
               f"{summary['unique_voters']:,} ví → lưu tại data/real/uniswap_governance/")
