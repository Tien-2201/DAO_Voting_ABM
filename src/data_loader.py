
from pathlib import Path
import json
import pandas as pd


# Xác định thư mục gốc của dự án
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Thư mục chứa dữ liệu Uniswap
DATA_DIR = (
    PROJECT_ROOT
    / "data"
    / "real"
    / "uniswap_governance"
)


def load_csv(filename: str) -> pd.DataFrame:
    """
    Đọc một file CSV từ thư mục dữ liệu Uniswap.
    """

    file_path = DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(
            f"Không tìm thấy file: {file_path}"
        )

    try:
        df = pd.read_csv(file_path)
        if df.empty:
            raise ValueError(f"File CSV rỗng: {filename}")
    except Exception as error:
        raise RuntimeError(
            f"Lỗi khi đọc file {filename}: {error}"
        ) from error

    return df


def load_json(filename: str) -> dict:
    """
    Đọc một file JSON từ thư mục dữ liệu Uniswap.
    """

    file_path = DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(
            f"Không tìm thấy file: {file_path}"
        )

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
    except Exception as error:
        raise RuntimeError(
            f"Lỗi khi đọc file {filename}: {error}"
        ) from error

    return data


def load_uniswap_dataset() -> dict:
    """
    Đọc toàn bộ các bảng dữ liệu cần thiết
    cho mô hình DAO Voting ABM.
    """

    required = {"votes.csv", "proposals.csv", "agent_profiles.csv", "inspection_summary.json"}
    for filename in required:
        if not (DATA_DIR / filename).exists():
            raise FileNotFoundError(f"Thiếu dataset cốt lõi: {DATA_DIR / filename}")
    core = {"votes": load_csv("votes.csv"), "proposals": load_csv("proposals.csv"),
            "agent_profiles": load_csv("agent_profiles.csv"), "inspection_summary": load_json("inspection_summary.json")}
    optional_csv = ["proposals_enriched.csv", "proposal_concentration.csv", "agent_rank_stability.csv",
                    "agent_top10_persistence.csv", "proposal_strategy_check.csv", "vote_score_validation.csv"]
    for filename in optional_csv:
        key = filename.removesuffix(".csv")
        core[key] = load_csv(filename) if (DATA_DIR / filename).exists() else pd.DataFrame()
    dataset = core

    return dataset
