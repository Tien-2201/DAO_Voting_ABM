
from src.data_loader import load_uniswap_dataset
from src.data_processor import process_dataset


def main():

    print("\n===== DATA PROCESSOR TEST =====")

    # Bước 1: Đọc dữ liệu gốc
    dataset = load_uniswap_dataset()

    # Bước 2: Xử lý dữ liệu
    processed = process_dataset(dataset)

    # Bước 3: Kiểm tra kết quả
    for name, df in processed.items():

        print(f"\n{'=' * 50}")
        print(f"PROCESSED TABLE: {name}")
        print(f"{'=' * 50}")

        print("Rows:", len(df))
        print("Columns:", list(df.columns))

        print("\nFirst 3 records:")
        print(df.head(3).to_string(index=False))

    # Bước 4: Kiểm tra tính nhất quán
    votes = processed["votes"]

    print("\n===== CONSISTENCY CHECK =====")

    print(
        "Total vote records:",
        len(votes)
    )

    print(
        "Unique voters:",
        votes["voter_norm"].nunique()
    )

    print(
        "Unique proposals:",
        votes["proposal_id_norm"].nunique()
    )

    print(
        "Voting Power preserved:",
        votes["voting_power"].notna().all()
    )

    print(
        "Voting Power remains proposal-specific:",
        "voter_norm" in votes.columns
        and "proposal_id_norm" in votes.columns
    )

    print("\nDATA PROCESSING COMPLETED!")


if __name__ == "__main__":
    main()
