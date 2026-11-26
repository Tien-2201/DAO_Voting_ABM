
import json
import pandas as pd


def parse_json_value(value):
    """
    Chuyển chuỗi JSON thành dữ liệu Python.
    Nếu dữ liệu không hợp lệ, trả về None.
    """

    if pd.isna(value):
        return None

    if isinstance(value, (list, dict)):
        return value

    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return None


def normalize_identifier(df, column):
    """
    Tạo cột định danh chuẩn hóa để liên kết dữ liệu.

    Không ghi đè lên cột gốc.
    """

    if column in df.columns:
        df[f"{column}_norm"] = (
            df[column]
            .astype("string")
            .str.strip()
            .str.lower()
        )

    return df


def process_votes(votes):
    """
    Chuẩn hóa bảng votes.
    Mỗi dòng vẫn tương ứng với một lượt bỏ phiếu.
    """

    df = votes.copy()

    # Chuẩn hóa định danh
    for column in ["dao_id", "proposal_id", "vote_id", "voter"]:
        df = normalize_identifier(df, column)

    # Chuẩn hóa kiểu dữ liệu
    df["voting_power"] = pd.to_numeric(
        df["voting_power"],
        errors="coerce"
    )

    df["created"] = pd.to_datetime(
        df["created"],
        unit="s",
        utc=True,
        errors="coerce"
    )

    # Chuyển lựa chọn thành chỉ số số học
    df["choice_index"] = pd.to_numeric(
        df["choice"],
        errors="coerce"
    )

    # Phân tích dữ liệu Voting Power theo chiến lược
    df["vp_by_strategy_parsed"] = (
        df["vp_by_strategy"].apply(parse_json_value)
    )

    return df


def process_proposals(proposals):
    """
    Chuẩn hóa bảng proposals.
    """

    df = proposals.copy()

    # Chuẩn hóa định danh
    for column in ["dao_id", "proposal_id"]:
        df = normalize_identifier(df, column)

    # Phân tích các trường JSON
    df["choices_parsed"] = (
        df["choices"].apply(parse_json_value)
    )

    df["scores_parsed"] = (
        df["scores"].apply(parse_json_value)
    )

    # Chuẩn hóa thời gian
    for column in ["start", "end"]:
        df[column] = pd.to_datetime(
            df[column],
            unit="s",
            utc=True,
            errors="coerce"
        )

    return df


def process_agent_profiles(agent_profiles):
    """
    Chuẩn hóa bảng hồ sơ Agent.
    """

    df = agent_profiles.copy()

    # Chuẩn hóa địa chỉ ví
    df = normalize_identifier(df, "voter")

    # Chuẩn hóa các đặc trưng số
    numeric_columns = [
        "proposal_count",
        "avg_vp",
        "median_vp",
        "avg_vp_share",
        "median_vp_share",
        "max_vp_share",
        "avg_rank_score",
        "median_rank_score",
        "observed_participation_rate"
    ]

    for column in numeric_columns:
        if column in df.columns:
            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

    return df


def process_dataset(dataset):
    """
    Xử lý toàn bộ dữ liệu Uniswap.

    Trả về ba bảng đã chuẩn hóa.
    """

    processed = {
        "votes": process_votes(dataset["votes"]),
        "proposals": process_proposals(dataset["proposals"]),
        "agents": process_agent_profiles(
            dataset["agent_profiles"]
        )
    }

    return processed
